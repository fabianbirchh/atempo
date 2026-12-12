"""Ideas nuevas para el modelo (docs/15 · M27-M33), con la MISMA regla que M1-M6 y M24:
validación cruzada por paciente SOLO en el entrenamiento; la prueba no se toca.

  ref        : modelo actual (E0 + analíticas, l1_ratio 0,9, penalización del modelo activo)
  ref+<grupo>: el modelo actual más las variables de un grupo de `pegasus.extras.GROUPS`
  ref+todas  : el modelo actual más TODOS los grupos que pasan el criterio (segunda fase)

Para cada candidato: C-index e IPA a 6 meses fuera de pliegue (N y R), diferencia con la
referencia pliegue a pliegue (media ± error estándar), número de variables, y para cada variable
nueva: cobertura, en cuántos pliegues la elige LASSO y si su efecto va en el sentido clínico esperado.

    python tools/ideas_nuevas.py --data raw --jobs 40      # MareNostrum: ~10-20 min con 40 núcleos
    python tools/ideas_nuevas.py --data synthetic --jobs 2 # prueba rápida

Escribe reports/ideas_nuevas_<proact|synthetic>.md/.json. Solo cifras agregadas.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from joblib import Parallel, delayed  # noqa: E402

from pegasus import config, evaluate as E, extras as X, features as F, models, registry  # noqa: E402
from pegasus.experiments import (MAX_LOSS_C, MAX_LOSS_IPA, MIN_GAIN_C, MIN_GAIN_IPA,  # noqa: E402
                                 build_dataset, spec_of)

FOLDS = 5


def dataset(source: str) -> str:
    """Landmarks + variables nuevas, en caché (data/processed/, que no se sube)."""
    out = config.PROCESSED_DIR / f"landmarks_{source}_ideas_v1.pkl"
    status_path = out.with_suffix(".status.json")
    if not out.exists():
        lm = pd.read_pickle(build_dataset(source, "item12", True))
        lm, status = X.add_extra_features(lm, ROOT / "data" / source)
        lm.to_pickle(out)
        status_path.write_text(json.dumps(status, ensure_ascii=False, indent=1))
    return str(out)


_CACHE: dict = {}


def _train(path: str) -> pd.DataFrame:
    if path not in _CACHE:
        _CACHE[path] = F.patient_split(pd.read_pickle(path))[0]
    return _CACHE[path]


def fold_task(path: str, name: str, feats: list[str], new: list[str], pen: float, k: int) -> dict:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    train = _train(path)
    tr, va = models.cv_folds(train, FOLDS)[k]
    spec = {**F.DEFAULT_SPEC, **spec_of("L")}
    m = models.CauseSpecificCox(features=feats, penalizer=pen, spec=spec).fit(train.iloc[tr])
    p = m.predict_cumulative_incidence(train.iloc[va], [6]).assign(_row=va)
    sub = train.iloc[va]
    scores = {}
    for ev in "NR":
        scores[f"c_{ev}"] = E.c_index(sub, p[f"p_{ev}_6m"], ev)
        scores[f"ipa_{ev}"] = E.scaled_brier(sub, p[f"p_{ev}_6m"], ev, 6)
    chosen = {}
    for ev, s in [("N", m.n_), ("R", m.r_)]:
        params = s.models_[ev].params_
        chosen[ev] = {v: float(params[v]) for v in new if v in s.selected_[ev] and v in params}
    nvars = {ev: len(s.selected_[ev]) for ev, s in [("N", m.n_), ("R", m.r_)]}
    return {"name": name, "k": k, "p": p, "scores": scores, "chosen": chosen, "nvars": nvars}


def run_candidates(path, cands: dict[str, list[str]], new_of: dict[str, list[str]], pen, jobs):
    jobs_list = [(n, f, new_of[n], k) for n, f in cands.items() for k in range(FOLDS)]
    return Parallel(n_jobs=jobs, verbose=0)(delayed(fold_task)(path, n, f, nw, pen, k)
                                           for n, f, nw, k in jobs_list)


def summarize(train: pd.DataFrame, res: list[dict], names: list[str]) -> pd.DataFrame:
    rows = []
    per_fold = {n: pd.DataFrame([r["scores"] for r in sorted(res, key=lambda r: r["k"]) if r["name"] == n])
                for n in names}
    for n in names:
        rs = [r for r in res if r["name"] == n]
        p = pd.concat([r["p"] for r in rs]).sort_values("_row")
        p.index = train.index[p["_row"].to_numpy()]
        row = {"candidato": n}
        for ev in "NR":
            row[f"C_{ev}"] = E.c_index(train, p[f"p_{ev}_6m"], ev)
            row[f"IPA_{ev}"] = E.scaled_brier(train, p[f"p_{ev}_6m"], ev, 6)
            row[f"variables_{ev}"] = float(np.mean([r["nvars"][ev] for r in rs]))
        rows.append(row)
    t = pd.DataFrame(rows)
    ref = t.iloc[0]
    for ev in "NR":
        t[f"dC_{ev}"] = t[f"C_{ev}"] - ref[f"C_{ev}"]
        t[f"dIPA_{ev}"] = t[f"IPA_{ev}"] - ref[f"IPA_{ev}"]
        # error estándar de la diferencia, pliegue a pliegue (diferencias emparejadas)
        se_c, se_i = [], []
        for n in names:
            d = per_fold[n] - per_fold[names[0]]
            se_c.append(float(d[f"c_{ev}"].std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else np.nan)
            se_i.append(float(d[f"ipa_{ev}"].std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else np.nan)
        t[f"EE_dC_{ev}"], t[f"EE_dIPA_{ev}"] = se_c, se_i
    return t


def decide(r) -> str:
    if r["candidato"] == "ref":
        return "referencia"
    gain = any(r[f"dC_{e}"] >= MIN_GAIN_C or r[f"dIPA_{e}"] >= MIN_GAIN_IPA for e in "NR")
    loss = any(r[f"dC_{e}"] <= -MAX_LOSS_C or r[f"dIPA_{e}"] <= -MAX_LOSS_IPA for e in "NR")
    return "✅ se queda" if gain and not loss else ("❌ empeora" if loss else "❌ no mejora lo suficiente")


def variable_table(lm: pd.DataFrame, res: list[dict]) -> pd.DataFrame:
    rows = []
    for code, (vars_, desc, mid) in X.GROUPS.items():
        for v in vars_:
            row = {"grupo": f"{mid} {code}", "variable": X.LABELS.get(v, v),
                   "cobertura_%": round(100 * lm[v].notna().mean(), 1) if v in lm else 0.0}
            rs = [r for r in res if r["name"] == f"ref+{code}"]
            for ev in "NR":
                coefs = [r["chosen"][ev][v] for r in rs if v in r["chosen"][ev]]
                row[f"elegida_{ev}"] = f"{len(coefs)}/{len(rs)}" if rs else "—"
                if coefs:
                    hr = float(np.exp(np.mean(coefs)))
                    exp = X.EXPECTED_SIGN.get(ev, {}).get(v)
                    sign = "+" if np.mean(coefs) > 0 else "-"
                    row[f"HR_por_unidad_{ev}"] = round(hr, 3)
                    row[f"sentido_{ev}"] = "—" if exp is None else ("✅" if sign == exp else "⚠️ contrario")
                else:
                    row[f"HR_por_unidad_{ev}"], row[f"sentido_{ev}"] = np.nan, "—"
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--penalizer", type=float, default=None)
    a = ap.parse_args()
    t0 = time.time()
    tag = "proact" if a.data == "raw" else a.data
    pen = a.penalizer
    if pen is None:
        try:
            pen = float(registry.load_active()[2].get("penalizer") or 0.005)
        except Exception:  # noqa: BLE001
            pen = 0.005
    path = dataset(a.data)
    status = json.loads(Path(path).with_suffix(".status.json").read_text())
    lm = pd.read_pickle(path)
    train = _train(path)
    base = F.feature_set({**F.DEFAULT_SPEC, **spec_of("L")})

    groups = {c: X.available(lm, c) for c in X.GROUPS}
    cands = {"ref": base}
    new_of = {"ref": []}
    for c, vs in groups.items():
        if vs:
            cands[f"ref+{c}"], new_of[f"ref+{c}"] = base + vs, vs
    print(f"▶ {len(cands)} candidatos × {FOLDS} pliegues · penalización {pen} · {a.jobs} procesos", flush=True)
    res = run_candidates(path, cands, new_of, pen, a.jobs)
    t1 = summarize(train, res, list(cands))
    t1["decision"] = [decide(r) for _, r in t1.iterrows()]

    # Fase 2: todas las que se quedan, juntas
    keep = [c.split("+", 1)[1] for c, d in zip(t1["candidato"], t1["decision"]) if d.startswith("✅")]
    t2 = None
    if len(keep) > 1:
        allv = [v for c in keep for v in groups[c]]
        res2 = run_candidates(path, {"ref": base, "ref+todas": base + allv},
                              {"ref": [], "ref+todas": allv}, pen, a.jobs)
        t2 = summarize(train, res2, ["ref", "ref+todas"])
        t2["decision"] = [decide(r) for _, r in t2.iterrows()]

    vt = variable_table(lm, res)
    L = [f"# Ideas nuevas para el modelo (M27-M33) · validación cruzada en el entrenamiento · {tag}", "",
         f"Referencia: el modelo actual (analíticas, l1_ratio 0,9, penalización {pen}). Cada idea se añade "
         f"por separado; {FOLDS} pliegues por paciente, solo con pacientes de entrenamiento (la prueba no se toca).",
         f"Criterio para quedarse (el mismo de M1-M6 y M24): ganar ≥ {MIN_GAIN_C} de C o ≥ {MIN_GAIN_IPA} de IPA "
         f"en algún evento sin perder > {MAX_LOSS_C} de C ni > {MAX_LOSS_IPA} de IPA en ninguno. "
         "EE = error estándar de la diferencia, pliegue a pliegue: una ganancia menor que 2 EE puede ser ruido.", "",
         "## Qué se ha podido construir", "",
         pd.DataFrame([{"grupo": f"{X.GROUPS[c][2]} {c}", "idea": X.GROUPS[c][1], "estado": status.get(c, "—"),
                        "variables_usables": ", ".join(groups[c]) or "ninguna"} for c in X.GROUPS]
                      ).to_markdown(index=False), "",
         "## Resultado por idea", "",
         t1.round(4).to_markdown(index=False), ""]
    if t2 is not None:
        L += ["## Todas las que se quedan, juntas", "", t2.round(4).to_markdown(index=False), ""]
    L += ["## Las variables nuevas: ¿las elige el modelo y en qué sentido?", "",
          "«elegida»: en cuántos pliegues la deja LASSO. HR por unidad de la variable (media de los pliegues "
          "que la eligen). «sentido»: si va en la dirección clínica esperada (— = sin expectativa clara).", "",
          vt.to_markdown(index=False), "",
          "MiToS no se prueba: sus dominios de deglución y respiración usan los mismos ítems que definen "
          "nuestros eventos (3 y 12).", "", f"Tiempo: {time.time() - t0:.0f} s"]
    md = ROOT / "reports" / f"ideas_nuevas_{tag}.md"
    md.write_text("\n".join(L) + "\n")
    md.with_suffix(".json").write_text(json.dumps(
        {"penalizer": pen, "estado": status, "fase1": t1.to_dict(orient="records"),
         "fase2": None if t2 is None else t2.to_dict(orient="records"),
         "variables": vt.to_dict(orient="records")}, ensure_ascii=False, indent=1, default=float))
    print("\n".join(L))
    print(f"▶ {md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
