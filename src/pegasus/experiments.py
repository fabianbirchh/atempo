"""Experimentos del modelo (docs/15): tareas paralelas y programa. CLI: tools/experiments.py."""
from __future__ import annotations

import argparse
import json
import os
import time
import warnings
from functools import lru_cache
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from . import config, evaluate as E, features as F, models as M, registry, retrain

COMPONENTS = {   # código → (opción del spec, descripción, decisión de docs/15)
    "W": ("weights", "Cada paciente pesa lo mismo (1 / nº de visitas)", "M2"),
    "B": ("bulbar_items", "Habla, salivación y deglución por separado", "M3"),
    "S": ("splines", "Efectos curvos en FVC, ΔFS, edad y meses de evolución", "M4"),
    "D": ("dynamic", "Meses con disfagia y meses con FVC < 80 %", "M13"),
    "L": ("labs", "Analíticas: bicarbonato, cloro, albúmina, creatinina", "M10"),
    "I": ("interactions", "Interacciones FVC × pendiente FVC, inicio bulbar × deglución", "M9"),
}
# Criterio para quedarse (en VC, frente a la referencia)
MIN_GAIN_C, MIN_GAIN_IPA = 0.003, 0.005
MAX_LOSS_C, MAX_LOSS_IPA = 0.005, 0.010

# Signo clínico esperado del coeficiente (+ = más riesgo al subir la variable)
EXPECTED_SIGN = {
    "N": {"q3": "-", "bulbar": "-", "q1": "-", "q2": "-", "bulbar_onset": "+", "dfs": "+",
          "slope_bulbar": "-", "weight_loss_pct": "+", "bmi": "-", "dysphagia_months": "+"},
    "R": {"fvc_last": "-", "fvc_min": "-", "orthopnea": "-", "dyspnea": "-", "dfs": "+",
          "fvc_slope": "-", "slope_resp12": "-", "bicarbonate": "+", "chloride": "-",
          "fvc80_months": "+"},
}


def spec_of(codes: str) -> dict:
    return {COMPONENTS[c][0]: True for c in codes}


def name_of(codes: str) -> str:
    return "E0" if not codes else "E0+" + "".join(sorted(codes))


# ── Datos (cada proceso los lee una vez del disco) ────────────────────
@lru_cache(maxsize=4)
def _landmarks(path: str) -> pd.DataFrame:
    return pd.read_pickle(path)


@lru_cache(maxsize=4)
def _split(path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    return F.patient_split(_landmarks(path))


def build_dataset(source: str, r_def: str, confirm: bool) -> str:
    """Construye (o lee de la caché) un dataset de landmarks con una definición de eventos."""
    config.R_DEFINITION, config.EVENT_CONFIRM = r_def, confirm
    retrain.landmarks_for_source(source)
    suffix = ("" if r_def == "item12" else f"_{r_def}") + ("" if confirm else "_noconfirm")
    return str(config.PROCESSED_DIR / f"landmarks_{source}{suffix}_v2.pkl")


def cv_task(path: str, codes: str, pen: float, fold: int, folds: int) -> dict:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    train, _ = _split(path)
    tr, va = M.cv_folds(train, folds)[fold]
    t0 = time.time()
    m = M.CauseSpecificCox(penalizer=pen, spec=spec_of(codes)).fit(train.iloc[tr])
    return {"spec": codes, "penalizer": pen, "fold": fold, **M.cv_fold_scores(m, train.iloc[va]),
            "seconds": time.time() - t0}


def run_cv(path, spec_codes, grid, folds, jobs) -> pd.DataFrame:
    tasks = [(c, p, f) for c in spec_codes for p in grid for f in range(folds)]
    rows = Parallel(n_jobs=jobs, verbose=5)(delayed(cv_task)(path, c, p, f, folds) for c, p, f in tasks)
    return pd.DataFrame(rows)


def cv_table(rows: pd.DataFrame) -> pd.DataFrame:
    """Por spec: resultado VC con la mejor penalización (argmax) y la de 1 EE."""
    out = []
    for codes, g in rows.groupby("spec", sort=False):
        res = M.summarize_cv(g)
        best = res.loc[res["c_mean"].idxmax()]
        pen_1se = M.pick_penalizer(res, one_se=True)
        out.append({"spec": codes, "nombre": name_of(codes), "pen_best": best["penalizer"],
                    "pen_1se": pen_1se, "c_N": best["c_N"], "c_R": best["c_R"],
                    "ipa_N": best["ipa_N"], "ipa_R": best["ipa_R"], "c_mean": best["c_mean"],
                    "c_mean_se": best["c_mean_se"], "n_vars": best["n_vars"],
                    "n_vars_1se": float(res.loc[res["penalizer"] == pen_1se, "n_vars"].iloc[0]),
                    "fit_seconds": float(g["seconds"].mean())})
    return pd.DataFrame(out)


def improves(row, ref) -> tuple[bool, str]:
    """Criterio de docs/15: mejora la VC sin empeorar ningún evento."""
    d = {k: row[k] - ref[k] for k in ["c_N", "c_R", "ipa_N", "ipa_R", "c_mean"]}
    worse = [k for k in ["c_N", "c_R"] if d[k] < -MAX_LOSS_C] + \
            [k for k in ["ipa_N", "ipa_R"] if d[k] < -MAX_LOSS_IPA]
    gain_c = d["c_mean"] >= MIN_GAIN_C
    gain_ipa = (d["ipa_N"] + d["ipa_R"]) / 2 >= MIN_GAIN_IPA
    txt = (f"ΔC N {d['c_N']:+.3f} · ΔC R {d['c_R']:+.3f} · "
           f"ΔIPA N {d['ipa_N']:+.3f} · ΔIPA R {d['ipa_R']:+.3f}")
    if worse:
        return False, f"empeora {', '.join(worse)} ({txt})"
    if gain_c or gain_ipa:
        return True, f"mejora ({txt})"
    return False, f"no mejora lo suficiente ({txt})"


# ── Evaluación en prueba ──────────────────────────────────────────────
def test_task(path: str, codes: str, pen: float) -> dict:
    train, test = _split(path)
    m = M.CauseSpecificCox(penalizer=pen, spec=spec_of(codes)).fit(train)
    p = m.predict_cumulative_incidence(test, [6])
    r = {"spec": codes, "nombre": name_of(codes), "penalizer": pen}
    for ev in ["N", "R"]:
        r[f"c_{ev}"] = E.c_index(test, p[f"p_{ev}_6m"], ev)
        r[f"ipa_{ev}"] = E.scaled_brier(test, p[f"p_{ev}_6m"], ev, 6)
        r[f"calib_{ev}"] = E.calibration_slope(test, p[f"p_{ev}_6m"], ev, 6)
    r["n_vars"] = len(m.n_.selected_["N"]) + len(m.r_.selected_["R"])
    return r


def sensitivity_task(path: str, main_path: str, codes: str, pen: float, label: str) -> dict:
    """Mismo modelo con otra definición de eventos; mismos pacientes de prueba que el principal."""
    lm = _landmarks(path)
    test_ids = set(_split(main_path)[1]["subject_id"])
    is_test = lm["subject_id"].isin(test_ids)
    train, test = lm[~is_test].reset_index(drop=True), lm[is_test].reset_index(drop=True)
    m = M.CauseSpecificCox(penalizer=pen, spec=spec_of(codes)).fit(train)
    base = M.BaselineModel().fit(train)
    p, pb = m.predict_cumulative_incidence(test, [6]), base.predict_cumulative_incidence(test, [6])
    r = {"analisis": label}
    for ev in ["N", "R"]:
        r[f"eventos_{ev}"] = int(((test[f"status_{ev}"] == 1) & test[f"at_risk_{ev}"]).sum())
        r[f"c_{ev}"] = E.c_index(test, p[f"p_{ev}_6m"], ev)
        r[f"c_{ev}_base"] = E.c_index(test, pb[f"p_{ev}_6m"], ev)
        r[f"ipa_{ev}"] = E.scaled_brier(test, p[f"p_{ev}_6m"], ev, 6)
    return r


def boot_task(test: pd.DataFrame, preds: dict, seed: int) -> dict:
    """Un remuestreo bootstrap POR PACIENTE del conjunto de prueba."""
    rng = np.random.default_rng(seed)
    ids = test["subject_id"].unique()
    pick = rng.choice(ids, size=len(ids), replace=True)
    rows = _boot_rows(test, pick)
    t = test.loc[rows].reset_index(drop=True)
    out = {}
    for name, p in preds.items():
        pp = p.loc[rows].reset_index(drop=True)
        for ev in ["N", "R"]:
            col = f"p_{ev}_6m"
            if col not in pp:
                continue
            out[f"{name}_c_{ev}"] = E.c_index(t, pp[col], ev)
            if name == "main":
                out[f"main_ipa_{ev}"] = E.scaled_brier(t, pp[col], ev, 6)
                out[f"main_calib_{ev}"] = E.calibration_slope(t, pp[col], ev, 6)
    for ev in ["N", "R"]:
        out[f"diff_base_c_{ev}"] = out["main_c_" + ev] - out["baseline_c_" + ev]
    out["diff_lizio_c_N"] = out["mainliz_c_N"] - out["lizio_c_N"]   # mismas visitas
    return out


def _boot_rows(test: pd.DataFrame, pick: np.ndarray) -> np.ndarray:
    groups = test.groupby("subject_id").indices
    return np.concatenate([groups[i] for i in pick])


def ci_table(boot: pd.DataFrame, point: dict) -> pd.DataFrame:
    rows = []
    for k in boot.columns:
        lo, hi = np.nanpercentile(boot[k], [2.5, 97.5])
        rows.append({"metrica": k, "valor": point.get(k, np.nan), "IC95_inf": lo, "IC95_sup": hi})
    return pd.DataFrame(rows)


def sign_check(summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in summary.iterrows():
        exp = EXPECTED_SIGN.get(r["evento"], {}).get(r["variable"])
        if exp is None:
            continue
        got = "+" if r["coef"] > 0 else "-"
        rows.append({"evento": r["evento"], "variable": r["descripcion"], "esperado": exp,
                     "obtenido": got, "HR": r["HR"], "ok": "✅" if got == exp else "⚠️ revisar"})
    return pd.DataFrame(rows)


# ── Programa ──────────────────────────────────────────────────────────
def main() -> None:
    ap = argparse.ArgumentParser(description="Experimentos del modelo (docs/15)")
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--quick", action="store_true", help="rejilla y bootstrap reducidos (prueba)")
    ap.add_argument("--resume", default=None,
                    help="experimentos_<data>_parcial.json de un trabajo cortado: no repite las fases 1 y 2")
    args = ap.parse_args()
    grid = (0.005, 0.05) if args.quick else M.PENALIZER_GRID
    folds = 3 if args.quick else args.folds
    boot_n = 20 if args.quick else args.boot
    T0 = time.time()
    log = lambda *a: print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
    out_dir = ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    result = {"data": args.data, "grid": list(grid), "folds": folds, "boot": boot_n,
              "criterio": {"min_gain_c": MIN_GAIN_C, "min_gain_ipa": MIN_GAIN_IPA,
                           "max_loss_c": MAX_LOSS_C, "max_loss_ipa": MAX_LOSS_IPA}}

    # 0 · Datasets (principal + sensibilidades) en paralelo
    log("Construyendo datasets de landmarks…")
    defs = [("item12", True), ("item12_or_fvc", True), ("item12", False)]
    paths = Parallel(n_jobs=3)(delayed(build_dataset)(args.data, r, c) for r, c in defs)
    main_path, alt_r_path, noconf_path = paths
    train, test = _split(main_path)
    log(f"Entrenamiento: {train['subject_id'].nunique()} pacientes ({len(train)} visitas) · "
        f"prueba: {test['subject_id'].nunique()} pacientes")
    result["n"] = {"train_patients": int(train["subject_id"].nunique()),
                   "test_patients": int(test["subject_id"].nunique()),
                   "train_rows": int(len(train)), "test_rows": int(len(test))}

    prev = json.loads(Path(args.resume).read_text()) if args.resume else None
    if prev:
        log(f"Retomando las fases 1 y 2 de {args.resume}")

    # 1 · Fase 1: cada cambio por separado
    stage1 = [""] + list(COMPONENTS)
    if prev:
        cv1 = pd.DataFrame(prev["stage1"])
        decisions = prev["stage1_decisions"]
        kept = [d["cambio"] for d in decisions if d["se_queda"]]
        result.update(stage1=prev["stage1"], stage1_decisions=decisions)
    else:
        cv1, kept, decisions = None, None, None
    if cv1 is None:
        log(f"Fase 1 · {len(stage1)} variantes × {len(grid)} penalizaciones × {folds} pliegues…")
        cv1 = cv_table(run_cv(main_path, stage1, grid, folds, args.jobs))
        ref = cv1[cv1["spec"] == ""].iloc[0]
        kept, decisions = [], []
        for _, r in cv1[cv1["spec"] != ""].iterrows():
            ok, why = improves(r, ref)
            decisions.append({"cambio": r["spec"], "decision_docs15": COMPONENTS[r["spec"]][2],
                              "descripcion": COMPONENTS[r["spec"]][1], "se_queda": ok, "motivo": why})
            if ok:
                kept.append(r["spec"])
        log("Fase 1 · se quedan:", kept or "ninguno")
        result["stage1"] = cv1.to_dict("records")
        result["stage1_decisions"] = decisions
        _dump(result, out_dir / f"experimentos_{args.data}_parcial.json")   # por si se corta el trabajo
        log("\n" + cv1[["nombre", "c_N", "c_R", "ipa_N", "ipa_R", "n_vars", "pen_best", "fit_seconds"]]
            .round(3).to_string(index=False))

    # 2 · Fase 2: combinar lo que se queda y comprobar que cada pieza sigue sumando
    final_codes = "".join(kept)
    cv2 = pd.DataFrame()
    if prev and prev.get("stage2"):
        cv2 = pd.DataFrame(prev["stage2"])
        result["stage2"] = prev["stage2"]
        cmb = cv2.iloc[0]
        simpler = cv2[(cv2["spec"] != cmb["spec"]) & (cv2["c_mean"] >= cmb["c_mean"] - 0.001)
                      & ((cv2["ipa_N"] + cv2["ipa_R"]) / 2 >= (cmb["ipa_N"] + cmb["ipa_R"]) / 2 - 0.002)]
        final_codes = (simpler.loc[simpler["c_mean"].idxmax(), "spec"] if len(simpler)
                       else cv2.loc[cv2["c_mean"].idxmax(), "spec"])
    elif len(kept) >= 2:
        combo = "".join(kept)
        loo = ["".join(k for k in kept if k != drop) for drop in kept]
        log(f"Fase 2 · combinación {name_of(combo)} y {len(loo)} variantes quitando una pieza…")
        cv2 = cv_table(run_cv(main_path, [combo] + loo, grid, folds, args.jobs))
        best = cv2.loc[cv2["c_mean"].idxmax()]
        cmb = cv2[cv2["spec"] == combo].iloc[0]
        # Si quitar una pieza no empeora (≤ 0,001), gana lo más sencillo
        simpler = cv2[(cv2["spec"] != combo) & (cv2["c_mean"] >= cmb["c_mean"] - 0.001)
                      & ((cv2["ipa_N"] + cv2["ipa_R"]) / 2 >= (cmb["ipa_N"] + cmb["ipa_R"]) / 2 - 0.002)]
        final_codes = (simpler.loc[simpler["c_mean"].idxmax(), "spec"] if len(simpler)
                       else best["spec"])
        result["stage2"] = cv2.to_dict("records")
        _dump(result, out_dir / f"experimentos_{args.data}_parcial.json")
    log("Modelo final:", name_of(final_codes))
    result["final_spec_codes"] = final_codes
    result["final_spec"] = {**F.DEFAULT_SPEC, **spec_of(final_codes)}

    # 3 · Todas las variantes en prueba (solo para el registro; no se decide con esto)
    allcv = pd.concat([cv1, cv2], ignore_index=True).drop_duplicates("spec")
    if prev and prev.get("test_all"):
        log("Registro en prueba: retomado del parcial")
        tests = prev["test_all"]
    else:
        log("Evaluando todas las variantes en prueba (registro)…")
        tests = Parallel(n_jobs=min(args.jobs, len(allcv)))(
            delayed(test_task)(main_path, r["spec"], r["pen_best"]) for _, r in allcv.iterrows())
    result["test_all"] = tests
    _dump(result, out_dir / f"experimentos_{args.data}_parcial.json")

    # 4 · Modelo final: penalización 1 EE, todo el entrenamiento, prueba una vez
    fin = allcv[allcv["spec"] == final_codes].iloc[0]
    pen = float(fin["pen_1se"])
    log(f"Ajustando el modelo final (penalización 1 EE = {pen})…")
    model, metrics = retrain.train_and_evaluate(_landmarks(main_path), args.data, penalizer=pen,
                                                split=(train, test), spec=spec_of(final_codes),
                                                verbose=False)
    metrics["experiments"] = {"final_spec_codes": final_codes, "penalizer_rule": "1-SE",
                              "penalizer_best": float(fin["pen_best"])}
    summ = model.summary()
    result["final_summary"] = summ.to_dict("records")
    result["sign_check"] = sign_check(summ).to_dict("records")
    result["final_test"] = retrain.results_table(metrics).to_dict("records")
    result["final_first_visit"] = metrics["models"]["first_visit"]
    result["final_at_threshold"] = metrics["at_threshold"]

    # 5 · Intervalos bootstrap por paciente (M6)
    log(f"Bootstrap ({boot_n} remuestreos)…")
    base = M.BaselineModel().fit(train)
    liz = M.LizioAFPM().fit(train)
    preds = {"main": model.predict_cumulative_incidence(test, [6]),
             "baseline": base.predict_cumulative_incidence(test, [6]),
             "lizio": pd.DataFrame({"p_N_6m": liz.predict_p6(test)}, index=test.index)}
    # Atempo en las mismas visitas en las que Lizio puede predecir (comparación justa)
    preds["mainliz"] = pd.DataFrame({"p_N_6m": preds["main"]["p_N_6m"].where(preds["lizio"]["p_N_6m"].notna())},
                                    index=test.index)
    full = {}
    for name, p in preds.items():
        for ev in ["N", "R"]:
            if f"p_{ev}_6m" in p:
                full[f"{name}_c_{ev}"] = E.c_index(test, p[f"p_{ev}_6m"], ev)
    for ev in ["N", "R"]:
        full[f"main_ipa_{ev}"] = E.scaled_brier(test, preds["main"][f"p_{ev}_6m"], ev, 6)
        full[f"main_calib_{ev}"] = E.calibration_slope(test, preds["main"][f"p_{ev}_6m"], ev, 6)
        full[f"diff_base_c_{ev}"] = full[f"main_c_{ev}"] - full[f"baseline_c_{ev}"]
    full["diff_lizio_c_N"] = full["mainliz_c_N"] - full["lizio_c_N"]
    boot = pd.DataFrame(Parallel(n_jobs=args.jobs)(delayed(boot_task)(test, preds, s)
                                                   for s in range(boot_n)))
    ci = ci_table(boot, full)
    result["final_ci"] = ci.to_dict("records")

    # 6 · Sensibilidades con el modelo final
    log("Sensibilidades…")
    sens = Parallel(n_jobs=3)(delayed(sensitivity_task)(p, main_path, final_codes, pen, lab) for p, lab in [
        (main_path, "Principal: R = ítem 12 ≤ 3, con confirmación"),
        (alt_r_path, "R = ítem 12 ≤ 3 o FVC < 50 % (incluye escala antigua)"),
        (noconf_path, "Sin regla de confirmación de eventos")])
    result["sensitivity"] = sens

    # 7 · Guardar modelo y resultados
    meta = {"data_source": args.data, "trained_with": "tools/experiments.py",
            "spec": result["final_spec"], "penalizer": pen}
    version = registry.save_version(model, metrics, meta)
    result["model_version"] = version
    result["seconds"] = round(time.time() - T0)
    _dump(result, out_dir / f"experimentos_{args.data}.json")
    write_report(result, out_dir / f"experimentos_{args.data}.md")
    log(f"Listo · modelo {version} · informe reports/experimentos_{args.data}.md")


def _dump(result: dict, path: Path) -> None:
    path.write_text(json.dumps(result, indent=1,
                               default=lambda o: o.item() if hasattr(o, "item") else str(o)))


def write_report(r: dict, path: Path) -> None:
    md = lambda rows, cols=None: pd.DataFrame(rows)[cols or slice(None)].round(3).to_markdown(index=False)
    L = [f"# Experimentos del modelo · datos: {r['data']}", "",
         f"Entrenamiento: {r['n']['train_patients']} pacientes · prueba: {r['n']['test_patients']} "
         f"(partición por paciente). VC de {r['folds']} pliegues por paciente dentro del entrenamiento; "
         f"rejilla de penalización {r['grid']}. Las decisiones se toman con la VC; la prueba se usa al final.", "",
         "## Fase 1 · cada cambio frente a E0 (validación cruzada)", "",
         md(r["stage1"], ["nombre", "c_N", "c_R", "ipa_N", "ipa_R", "c_mean", "c_mean_se", "n_vars", "pen_best"]), "",
         md(r["stage1_decisions"]), ""]
    if r.get("stage2"):
        L += ["## Fase 2 · combinación y quitar una pieza (validación cruzada)", "",
              md(r["stage2"], ["nombre", "c_N", "c_R", "ipa_N", "ipa_R", "c_mean", "n_vars"]), ""]
    L += [f"## Modelo final: {name_of(r['final_spec_codes'])}", "",
          "Opciones: " + ", ".join(k for k, v in r["final_spec"].items() if v) or "ninguna (E0)", "",
          "### Prueba (una sola vez)", "", md(r["final_test"]), "",
          "### Intervalos de confianza 95 % (bootstrap por paciente)", "", md(r["final_ci"]), "",
          "### Primera visita de cada paciente", "", json.dumps(r["final_first_visit"]), "",
          "### Nivel de alerta en el umbral (elegido en entrenamiento)", "",
          pd.DataFrame(r["final_at_threshold"]).T.round(3).to_markdown(), "",
          "### Comprobación de signos clínicos", "", md(r["sign_check"]) if r["sign_check"] else "—", "",
          "### Variables del modelo final", "",
          md(r["final_summary"], ["evento", "descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "HR_por_DE"]), "",
          "## Sensibilidades (mismo modelo, otras definiciones de eventos)", "", md(r["sensitivity"]), "",
          "## Registro: todas las variantes en prueba (no se usó para decidir)", "",
          md(r["test_all"], ["nombre", "c_N", "c_R", "ipa_N", "ipa_R", "calib_N", "calib_R", "n_vars"]), "",
          f"Tiempo total: {r['seconds']} s · modelo guardado como {r['model_version']} (local, no se sube)."]
    path.write_text("\n".join(L) + "\n")

