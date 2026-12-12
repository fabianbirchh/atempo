"""
#37 · Modelos retadores (boosting y bosque de supervivencia) e incertidumbre por paciente.

    python tools/challengers.py --data raw --jobs 108 --spec L --pen 0.005 --boot 50
    python tools/challengers.py --data synthetic --quick         # prueba rápida

Todo en paralelo en UN nodo: rejilla de los retadores (validación por paciente dentro del
entrenamiento) + Cox completo + B Cox bootstrap; después los retadores elegidos con todo el
entrenamiento. Compara en la MISMA prueba (C-index, IPA y calibración a 6 m, con IC bootstrap
por paciente de las diferencias frente a Cox).

Salidas: reports/retadores_<etiqueta>.md/.json (agregados) y models/incertidumbre_<datos>.joblib
(modelos bootstrap compactos: coeficientes y riesgo base, sin pacientes).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402

warnings.filterwarnings("ignore")
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from joblib import Parallel, delayed  # noqa: E402

from pegasus import challengers as C, config, evaluate as E, features as F  # noqa: E402
from pegasus.experiments import _split, build_dataset, spec_of  # noqa: E402


def boot_diff(test, preds: dict, B: int = 500, seed: int = 0) -> pd.DataFrame:
    """IC 95 % por paciente de C-index e IPA de cada modelo y de su diferencia con Cox."""
    rng = np.random.default_rng(seed)
    ids = test["subject_id"].unique()
    pos = test.groupby("subject_id").indices
    rows = []
    for _ in range(B):
        pick = rng.choice(ids, len(ids), replace=True)
        idx = np.concatenate([pos[s] for s in pick])
        t = test.iloc[idx].reset_index(drop=True)
        r = {}
        for (name, ev), p in preds.items():
            pp = pd.Series(np.asarray(p)[idx])
            r[f"{name}_c_{ev}"] = E.c_index(t, pp, ev)
            r[f"{name}_ipa_{ev}"] = E.scaled_brier(t, pp, ev, 6)
        rows.append(r)
    b = pd.DataFrame(rows)
    for col in list(b):
        name, metric, ev = col.split("_")
        if name != "cox":
            b[f"dif_{name}_{metric}_{ev}"] = b[col] - b[f"cox_{metric}_{ev}"]
    return b.quantile([0.025, 0.975]).T.rename(columns={0.025: "IC_inf", 0.975: "IC_sup"})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--spec", default="L", help="códigos del modelo final (experiments.py)")
    ap.add_argument("--pen", type=float, default=0.005)
    ap.add_argument("--boot", type=int, default=50, help="modelos de Cox bootstrap para la incertidumbre")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    T0 = time.time()
    log = lambda *a: print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
    if args.quick:
        C.GRIDS["bosque"] = [{**g, "n_estimators": 30} for g in C.GRIDS["bosque"]]
        C.GRIDS["boosting"] = [{**g, "max_iter": 60} for g in C.GRIDS["boosting"][:2]]
        args.boot = min(args.boot, 4)
    spec = {**F.DEFAULT_SPEC, **spec_of(args.spec)}
    feats = F.feature_set(spec)
    path = build_dataset(args.data, "item12", True)
    train, test = _split(path)
    log(f"Entrenamiento {train['subject_id'].nunique()} pacientes · prueba {test['subject_id'].nunique()} · "
        f"{len(feats)} variables · spec {args.spec or 'E0'}")

    # Fase A: rejilla de retadores + Cox completo + Cox bootstrap, todo a la vez
    tasks = [delayed(C.cox_full_task)(path, spec, args.pen)]
    tasks += [delayed(C.boot_cox_task)(path, spec, args.pen, s) for s in range(args.boot)]
    tasks += [delayed(C.tune_task)(path, feats, k, i, ev) for k in C.GRIDS for i in range(len(C.GRIDS[k]))
              for ev in C.EVENTS]
    log(f"Fase A · {len(tasks)} tareas en {args.jobs} procesos…")
    res = Parallel(n_jobs=args.jobs, verbose=5)(tasks)
    cox = res[0]
    boots = res[1:1 + args.boot]
    tune = pd.DataFrame(res[1 + args.boot:])
    log("Rejilla:\n" + tune.round(4).to_string(index=False))
    ens = [{"seed": b["seed"], "N": b["N"], "R": b["R"]} for b in boots]
    out_models = ROOT / "models"
    out_models.mkdir(exist_ok=True)
    joblib.dump({"ensemble": ens, "spec": args.spec, "penalizer": args.pen, "data": args.data},
                out_models / f"incertidumbre_{args.data}.joblib", compress=3)
    sel = {ev: pd.Series([v for b in boots for v in b["selected"][ev]]).value_counts() / max(1, len(boots))
           for ev in C.EVENTS}

    # Fase B: cada retador con su mejor punto de la rejilla, con todo el entrenamiento
    best = tune.loc[tune.groupby(["kind", "event"])["c_val"].idxmax()]
    log("Fase B · retadores con todo el entrenamiento…")
    nj = max(1, args.jobs // len(best))
    fits = Parallel(n_jobs=len(best))(delayed(C.fit_eval_task)(path, feats, r.kind, int(r.i), r.event, nj)
                                     for r in best.itertuples())
    preds = {("cox", ev): cox[ev] for ev in C.EVENTS}
    for f in fits:
        preds[(f["kind"], f["event"])] = f["p6"]

    # Métricas en prueba
    rows = []
    for name in ["cox", "boosting", "bosque"]:
        r = {"modelo": C.NAMES[name]}
        for ev in C.EVENTS:
            p = pd.Series(np.asarray(preds[(name, ev)]), index=test.index)
            r[f"C_{ev}"] = E.c_index(test, p, ev)
            r[f"IPA_{ev}_6m"] = E.scaled_brier(test, p, ev, 6)
            r[f"pendiente_calib_{ev}"] = E.calibration_slope(test, p, ev, 6)
        r["explicable"] = "sí (HR por variable)" if name == "cox" else "no (cientos de árboles)"
        rows.append(r)
    tab = pd.DataFrame(rows)
    log("Prueba:\n" + tab.round(3).to_string(index=False))
    ci = boot_diff(test, preds, B=100 if args.quick else 500)

    # Coste de la incertidumbre: ancho medio de la banda a 6 m en una muestra de prueba
    samp = test[test["at_risk_N"]].sample(min(400, int(test["at_risk_N"].sum())), random_state=0)
    cur = C.ensemble_curves(ens, samp)
    j = C._horizon_index(6)
    width = {ev: float(np.mean(np.percentile(cur[ev][:, :, j], 90, axis=0)
                               - np.percentile(cur[ev][:, :, j], 10, axis=0))) for ev in C.EVENTS}
    log(f"Banda 10-90 a 6 m (media): N {width['N']:.3f} · R {width['R']:.3f}")

    tag = "proact" if args.data == "raw" else args.data
    result = {"data": args.data, "spec": args.spec, "pen": args.pen, "boot_models": len(ens),
              "grid": C.GRIDS, "tuning": tune.to_dict("records"),
              "chosen": [{k: f[k] for k in ("kind", "event", "params", "seconds")} for f in fits],
              "test": tab.to_dict("records"), "ci": ci.reset_index().rename(columns={"index": "metrica"}).to_dict("records"),
              "band_width_6m": width,
              "selection_frequency": {ev: sel[ev].round(3).to_dict() for ev in C.EVENTS},
              "boosting_importance": {f["event"]: dict(sorted(f["importance"].items(), key=lambda x: -x[1])[:12])
                                      for f in fits if "importance" in f},
              "seconds": round(time.time() - T0)}
    rep = ROOT / "reports"
    rep.mkdir(exist_ok=True)
    (rep / f"retadores_{tag}.json").write_text(json.dumps(result, indent=1, default=lambda o: o.item()
                                                          if hasattr(o, "item") else str(o)))
    L = [f"# Modelos retadores e incertidumbre · datos: {'PRO-ACT' if tag == 'proact' else tag}", "",
         f"Misma partición por paciente, mismas {len(feats)} variables (spec {args.spec or 'E0'}) y mismas métricas "
         "que el modelo principal. Bosque aleatorio de supervivencia por causa (fallecimiento como censura; riesgo a 6 m "
         "= 1 − S(6 m)). Boosting: HistGradientBoosting para «evento antes de 6 meses» con pesos IPCW. "
         "Hiperparámetros elegidos en validación por paciente dentro del entrenamiento.", "",
         "## Resultado en prueba", "", tab.round(3).to_markdown(index=False), "",
         "## IC 95 % (bootstrap por paciente) · `dif_*` = retador − Cox", "",
         ci.round(3).reset_index().rename(columns={"index": "métrica"}).to_markdown(index=False), "",
         "## Hiperparámetros elegidos", "",
         pd.DataFrame(result["chosen"]).to_markdown(index=False), "",
         f"## Incertidumbre por paciente ({len(ens)} modelos de Cox bootstrap)", "",
         f"Ancho medio de la banda 10-90 del riesgo a 6 meses: sonda **{width['N']:.1%}**, VNI **{width['R']:.1%}**.", "",
         "Frecuencia con la que cada variable entra en el modelo (estabilidad de la selección LASSO):", "",
         pd.DataFrame(sel).fillna(0).round(2).rename_axis("variable").reset_index()
         .sort_values("N", ascending=False).to_markdown(index=False), ""]
    (rep / f"retadores_{tag}.md").write_text("\n".join(L) + "\n")
    log(f"Listo · reports/retadores_{tag}.md · models/incertidumbre_{args.data}.joblib")


if __name__ == "__main__":
    main()
