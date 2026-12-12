"""
Entrenamiento, evaluación y modelo adaptativo (docs/08_arquitectura.md §3).

  Nivel 1 (cada visita): el landmarking de `predict.py` ya usa toda la historia.
  Nivel 2 (hospital):    `recalibrate` ajusta la escala de riesgo a lo observado.
  Nivel 3 (modelo):      `train_candidate` + `passes_quality_gate` + promoción humana.
"""
from __future__ import annotations

import copy
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, events, evaluate as E, features, insights, load, models, semaforo, similar

DPM = config.DAYS_PER_MONTH
LAST_OOF: pd.DataFrame | None = None


# ── Datos base ────────────────────────────────────────────────────────
def landmarks_for_source(source: str | None = None, use_cache: bool = True) -> pd.DataFrame:
    """Dataset de landmarks de una fuente ("synthetic" o "raw"), con caché en data/processed/
    (carpeta que NO se sube a GitHub)."""
    source = source or config.DATA_SOURCE
    suffix = "" if config.R_DEFINITION == "item12" else f"_{config.R_DEFINITION}"
    suffix += "" if config.EVENT_CONFIRM else "_noconfirm"
    cache = config.PROCESSED_DIR / f"landmarks_{source}{suffix}_v2.pkl"   # v2: variables de docs/15
    if use_cache and cache.exists():
        return pd.read_pickle(cache)
    d = load.load_all(config.ROOT / "data" / source)
    ev = events.build_event_table(d["alsfrs"], d["fvc"], d["patients"], d["weight"])
    lm = features.build_landmark_dataset(d["alsfrs"], d["fvc"], d["weight"], d["patients"], ev,
                                         d.get("labs"))
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    lm.to_pickle(cache)
    return lm


# ── Entrenar y evaluar ────────────────────────────────────────────────
def evaluate_model(model, test: pd.DataFrame, train: pd.DataFrame) -> dict:
    """Métricas de N y R de un modelo de supervivencia en el conjunto de prueba."""
    p = model.predict_cumulative_incidence(test)
    return {ev: E.evaluate_event(test, p, ev, train) for ev in ["N", "R"]}


def _oof_fold(train: pd.DataFrame, tr, va, penalizer, spec) -> pd.DataFrame:
    m = models.CauseSpecificCox(penalizer=penalizer, spec=spec).fit(train.iloc[tr])
    return m.predict_cumulative_incidence(train.iloc[va], [6]).assign(_row=va)


def oof_predictions(train: pd.DataFrame, penalizer: float, spec: dict | None, folds: int = 5,
                    n_jobs: int = 1) -> pd.DataFrame:
    """Predicciones FUERA DE PLIEGUE del entrenamiento (validación cruzada por paciente):
    cada visita la predice un modelo que no ha visto a su paciente. Sin recalibrar."""
    from joblib import Parallel, delayed
    parts = Parallel(n_jobs=min(n_jobs, folds))(delayed(_oof_fold)(train, tr, va, penalizer, spec)
                                                for tr, va in models.cv_folds(train, folds))
    p = pd.concat(parts).sort_values("_row")
    p.index = train.index[p["_row"].to_numpy()]
    return p.drop(columns="_row")


def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def fit_recal(df: pd.DataFrame, p: pd.Series, event: str, horizon_months: int = 6) -> dict:
    """Recalibración de P(evento antes de h) con pesos IPCW (M25): pendiente + intercepto y,
    aparte, solo intercepto («nivel»). Más los riesgos medios predicho y observado."""
    from scipy.optimize import brentq
    from sklearn.linear_model import LogisticRegression
    m, y, w, use = E.ipcw_binary(df, event, horizon_months)
    x = _logit(p.loc[m.to_numpy()].to_numpy())
    if use.sum() < 10 or y[use].min() == y[use].max():
        return None                                         # sin eventos (o sin no-eventos): no se puede
    lr = LogisticRegression(C=1e6).fit(x[use].reshape(-1, 1), y[use], sample_weight=w[use])
    target = np.sum(w[use] * y[use]) / np.sum(w[use])
    f = lambda a: np.sum(w[use] / (1 + np.exp(-(a + x[use])))) / np.sum(w[use]) - target
    a0 = brentq(f, -5, 5)
    return {"full": (float(lr.intercept_[0]), float(lr.coef_[0, 0])), "level": (float(a0), 1.0),
            "pred": float(np.mean(1 / (1 + np.exp(-x)))), "obs": float(E.aalen_johansen(*E._ts(df, event)[1:], horizon_months * DPM, 1))}


def choose_recal(fit: dict, min_dev: float = 0.10) -> tuple | None:
    """Regla fijada antes de mirar la prueba: si la pendiente se aleja de 1 más de min_dev → se
    corrige pendiente e intercepto; si no, pero el riesgo medio se desvía más de un min_dev
    relativo → solo el nivel; si no, nada."""
    if fit is None:
        return None
    if abs(fit["full"][1] - 1) > min_dev:
        return fit["full"]
    if fit["obs"] > 0 and abs(fit["pred"] - fit["obs"]) / fit["obs"] > min_dev:
        return fit["level"]
    return None


def oof_recalibration(train: pd.DataFrame, penalizer: float, spec: dict | None, folds: int = 5,
                      n_jobs: int = 1, horizon_months: int = 6, min_dev: float = 0.10,
                      oof: pd.DataFrame | None = None) -> tuple[dict, dict]:
    """Recalibración estimada con predicciones fuera de pliegue del ENTRENAMIENTO (nunca la
    prueba): sonda y VNI con IPCW (M25) y «¿cuál antes?» (F, M20). Devuelve solo las que la
    regla de `choose_recal` manda aplicar, y la información de todas."""
    from sklearn.linear_model import LogisticRegression
    p = oof if oof is not None else oof_predictions(train, penalizer, spec, folds, n_jobs)
    recal, info = {}, {}
    for ev in ["N", "R"]:
        fit = fit_recal(train, p[f"p_{ev}_6m"], ev, horizon_months)
        rc = choose_recal(fit, min_dev)
        info[ev] = {"pendiente": round(fit["full"][1], 3), "intercepto": round(fit["full"][0], 3),
                    "nivel": round(fit["level"][0], 3), "predicho": round(fit["pred"], 4),
                    "observado": round(fit["obs"], 4),
                    "aplicado": "no" if rc is None else ("pendiente" if rc is fit["full"] else "nivel")}
        if rc is not None:
            recal[ev] = rc
    # «F»: «si aparece uno de los dos, ¿cuál antes?» (P(R antes que N) entre quienes tienen uno en 12 m)
    f = train["at_risk_first"].to_numpy() & train["status_first"].isin([1, 2]).to_numpy() \
        & (train["time_first"].to_numpy() <= 12 * DPM)
    if f.sum() >= 50:
        y = (train["status_first"].to_numpy()[f] == 2).astype(int)
        lr = LogisticRegression(C=1e6).fit(_logit(p.loc[train.index[f], "p_r_before_n"]).reshape(-1, 1), y)
        rf = (float(lr.intercept_[0]), float(lr.coef_[0, 0]))
        info["F"] = {"intercepto": round(rf[0], 3), "pendiente": round(rf[1], 3),
                     "aplicado": "pendiente" if abs(rf[1] - 1) > min_dev else "no"}
        if abs(rf[1] - 1) > min_dev:
            recal["F"] = rf
    return recal, info


def train_and_evaluate(lm: pd.DataFrame, data_source: str, penalizer: float | None = None,
                       tune: bool = False, extra_train: pd.DataFrame | None = None,
                       split: tuple[pd.DataFrame, pd.DataFrame] | None = None,
                       verbose: bool = True, spec: dict | None = None, one_se: bool = False,
                       n_jobs: int = 1, oof_recal: bool = False,
                       recal_min_dev: float = 0.10) -> tuple[models.CauseSpecificCox, dict]:
    """Entrena el modelo principal y lo compara con la línea base y con Lizio 2026.

    Devuelve (modelo, métricas). Las métricas solo contienen valores AGREGADOS
    (se pueden compartir aunque el modelo se entrene con PRO-ACT).
    """
    t0 = time.time()
    log = print if verbose else (lambda *a, **k: None)
    train, test = split or features.patient_split(lm)
    if extra_train is not None and len(extra_train):
        train = pd.concat([train, extra_train], ignore_index=True)
    log(f"Entrenamiento: {train['subject_id'].nunique()} pacientes · prueba: {test['subject_id'].nunique()}")

    tuning = None
    if tune:
        log("Eligiendo la fuerza de LASSO (validación cruzada por paciente)…")
        penalizer, tuning = models.choose_penalizer(train, spec=spec, one_se=one_se, n_jobs=n_jobs)
    penalizer = penalizer or 0.02

    main = models.CauseSpecificCox(penalizer=penalizer, spec=spec).fit(train)
    if oof_recal:   # M18: recalibración con predicciones fuera de pliegue del ENTRENAMIENTO
        global LAST_OOF   # predicciones por visita: se quedan en memoria, NUNCA en el modelo guardado
        LAST_OOF = oof_predictions(train, penalizer, spec, n_jobs=n_jobs)
        main.recal_, recal_info = oof_recalibration(train, penalizer, spec, min_dev=recal_min_dev,
                                                    oof=LAST_OOF)
        main.recal_info_ = recal_info
        log(f"Recalibración fuera de pliegue: {recal_info}")
    # Explicabilidad guardada con el modelo (solo cifras agregadas, ningún paciente):
    main.reference_ = insights.build_reference(train)        # #22 «lo típico» por meses de evolución
    main.similar_ = similar.build(train)                     # #28 «pacientes como este»
    base = models.BaselineModel().fit(train)
    lizio = models.LizioAFPM().fit(train)
    log(f"Modelos ajustados en {time.time() - t0:.0f} s")

    p_main = main.predict_cumulative_incidence(test)
    p_base = base.predict_cumulative_incidence(test)
    p_liz = pd.DataFrame({"p_N_6m": lizio.predict_p6(test)}, index=test.index)

    res = {"main": evaluate_model(main, test, train), "baseline": evaluate_model(base, test, train)}
    # Lizio no predice si le faltan sus variables: se mide donde sí predice, y Atempo en esas
    # MISMAS visitas para que la comparación sea justa
    ok = p_liz["p_N_6m"].notna().to_numpy()
    tl, pl = test[ok], p_liz.loc[ok, "p_N_6m"]
    res["lizio"] = {"N": {"c_index": E.c_index(tl, pl, "N"),
                          "auc_6m": E.auc_at_horizon(tl, pl, "N", 6, train),
                          "brier_6m": E.brier_at_horizon(tl, pl, "N", 6),
                          "ipa_6m": E.scaled_brier(tl, pl, "N", 6),
                          "calib_slope_6m": E.calibration_slope(tl, pl, "N", 6),
                          "visitas_con_prediccion_%": float(100 * ok.mean()),
                          "atempo_c_index_mismas_visitas": E.c_index(tl, p_main.loc[ok, "p_N_6m"], "N")}}

    # Solo la PRIMERA visita de cada paciente: comparación justa con un modelo "de una vez"
    first = test[test["visit_index"] == 0]
    pf_main = main.predict_cumulative_incidence(first)
    res["first_visit"] = {
        "main_N_c": E.c_index(first, pf_main["p_N_6m"], "N"),
        "lizio_N_c": E.c_index(first, lizio.predict_p6(first), "N"),
        "baseline_N_c": E.c_index(first, base.predict_cumulative_incidence(first)["p_N_6m"], "N"),
    }

    # Umbral del nivel de alerta: elegido en ENTRENAMIENTO priorizando sensibilidad; medido en prueba
    # Dos reglas, medidas en prueba: (1) relación de daños (la que usa la app por defecto);
    # (2) sensibilidad ≥ objetivo elegida en ENTRENAMIENTO (comprobación).
    p_tr = main.predict_cumulative_incidence(train)
    thresholds, at_threshold, at_threshold_sens = {}, {}, {}
    thr_harm = config.threshold_from_harm(config.HARM_RATIO)
    for ev in ["N", "R"]:
        thr_sens = E.choose_threshold(train, p_tr[f"p_{ev}_6m"], ev, 6, config.TARGET_SENSITIVITY)
        thr = thr_harm if config.THRESHOLD_RULE == "harm" else thr_sens
        thresholds[f"{ev}_6m"] = thr
        thresholds[f"{ev}_6m_sensitivity_rule"] = thr_sens
        at_threshold[ev] = {**E.threshold_metrics(test, p_main[f"p_{ev}_6m"], ev, 6, thr),
                            "beneficio_neto": float(E.decision_curve(test, p_main[f"p_{ev}_6m"], ev, 6,
                                                                     [thr])["modelo"].iloc[0])}
        at_threshold_sens[ev] = E.threshold_metrics(test, p_main[f"p_{ev}_6m"], ev, 6, thr_sens)
    harm_table = {ev: [E.threshold_metrics(test, p_main[f"p_{ev}_6m"], ev, 6, config.threshold_from_harm(r))
                       | {"relacion_danos": r} for r in (2, 3, 4, 6, 9)] for ev in ["N", "R"]}

    # Nivel de alerta con dos umbrales: el amarillo se elige en entrenamiento (≥ 90 % con rojo + amarillo)
    thr_red = config.threshold_from_harm(config.HARM_RATIO)
    c_train, c_test = semaforo.components(main, train), semaforo.components(main, test)
    thresholds["N_6m_yellow"] = semaforo.choose_yellow(train, c_train, thr_red)
    thresholds["N_6m_yellow_target"] = semaforo.TARGET_SENSITIVITY_YELLOW
    sem = {"test": semaforo.evaluate(test, c_test, thr_red, thresholds["N_6m_yellow"])}

    metrics = {
        "data_source": data_source,
        "r_definition": config.R_DEFINITION,
        "event_confirm": config.EVENT_CONFIRM,
        "spec": main.spec,
        "penalizer": penalizer,
        "tuning": None if tuning is None else tuning.to_dict("records"),
        "n_train_patients": int(train["subject_id"].nunique()),
        "n_test_patients": int(test["subject_id"].nunique()),
        "n_train_rows": int(len(train)),
        "events_test": {ev: int(((test[f"status_{ev}"] == 1) & test[f"at_risk_{ev}"]).sum())
                        for ev in ["N", "R"]},
        "models": res,
        "threshold_rule": config.THRESHOLD_RULE,
        "harm_ratio": config.HARM_RATIO,
        "thresholds": thresholds,
        "at_threshold": at_threshold,
        "at_threshold_sensitivity_rule": at_threshold_sens,
        "harm_ratio_table": harm_table,
        "calibration": {f"{ev}_{h}m": E.calibration_table(test, p_main[f"p_{ev}_{h}m"], ev, h).to_dict("records")
                        for ev in ["N", "R"] for h in config.HORIZONS_MONTHS},
        "decision_curve": {f"{ev}_6m": E.decision_curve(test, p_main[f"p_{ev}_6m"], ev, 6).to_dict("records")
                           for ev in ["N", "R"]},
        "subgroups": E.subgroup_metrics(test, p_main),         # #30 equidad
        "semaforo": sem,
        "summary": main.summary().to_dict("records"),
        "train_feature_stats": train[[f for f in main.features if f in train]].describe().loc[["mean", "std"]].to_dict(),
        "seconds": round(time.time() - t0, 1),
    }
    if data_source == "synthetic":   # solo para datos sintéticos: la demo usa pacientes no vistos
        metrics["test_subjects"] = sorted(int(s) for s in test["subject_id"].unique())
    return main, metrics


def results_table(metrics: dict) -> pd.DataFrame:
    """Tabla resumen (para la diapositiva y para compartir resultados de datos reales)."""
    m = metrics["models"]
    rows = []
    for name, label in [("baseline", "Línea base ΔFS + inicio bulbar"),
                        ("lizio", "Lizio 2026 AF-PM (publicado)"),
                        ("main", "Atempo (Cox por causa + LASSO, dinámico)")]:
        for ev in ["N", "R"]:
            r = m.get(name, {}).get(ev)
            if not r:
                continue
            rows.append({"modelo": label, "evento": ev, "C-index": r.get("c_index"),
                         "AUC 6m": r.get("auc_6m"), "Brier 6m": r.get("brier_6m"),
                         "IPA 6m": r.get("ipa_6m"), "Pendiente calib. 6m": r.get("calib_slope_6m")})
    return pd.DataFrame(rows)


# ── Modelo adaptativo ─────────────────────────────────────────────────
LOCAL_ID_OFFSET = 10_000_000   # los pacientes de la app nunca comparten id con los de la base


def app_landmarks(conn, only_with_outcome: bool = False, for_training: bool = False):
    """Landmarks de los pacientes de la app (tabla `visits`).

    - Para MOSTRAR (por defecto): los eventos de la escala más las fechas que registra el médico
      (gastrostomía, VNI, fallecimiento).
    - Para APRENDER (`for_training`, M27): la sonda y la VNI se definen SOLO por criterios clínicos
      (escala, FVC), que no dependen de nuestra decisión. Si la gastrostomía o la VNI se hicieron
      ANTES de cumplir criterios (quizá porque Atempo avisó), el paciente se censura en esa fecha: no
      sabemos cuándo la habría necesitado. Así el modelo no aprende de sus propios avisos
      («profecía autocumplida»). El fallecimiento sí se usa tal cual.
    Con `only_with_outcome`, solo pacientes con algún evento conocido.
    """
    from . import db
    frames = db.all_frames(conn)
    if frames["alsfrs"].empty:
        return pd.DataFrame()
    ev = events.build_event_table(frames["alsfrs"], frames["fvc"], frames["patients"], frames["weight"])
    out = frames["outcomes"]
    first = lambda et: out[out["event_type"] == et].groupby("subject_id")["day"].min()  # noqa: E731
    ev["death_day"] = np.fmin(ev["death_day"], ev["subject_id"].map(first("death")))
    if not for_training:
        for etype, col in [("PEG", "N_day"), ("NIV", "R_day")]:
            ev[col] = np.fmin(ev[col], ev["subject_id"].map(first(etype)))
    lm = features.build_landmark_dataset(frames["alsfrs"], frames["fvc"], frames["weight"],
                                         frames["patients"], ev)
    if for_training and len(lm):
        lm = censor_at_decisions(lm, ev, out)
    if only_with_outcome and len(lm):
        with_outcome = set(out["subject_id"]) | set(ev.loc[ev["N_day"].notna() | ev["R_day"].notna(), "subject_id"])
        lm = lm[lm["subject_id"].isin(with_outcome)].reset_index(drop=True)
    return lm


def early_decisions(ev: pd.DataFrame, outcomes: pd.DataFrame) -> dict[str, pd.Series]:
    """Día de la gastrostomía / VNI de los pacientes en que se hizo ANTES de cumplir criterios."""
    res = {}
    for etype, col, e in [("PEG", "N_day", "N"), ("NIV", "R_day", "R")]:
        dec = outcomes[outcomes["event_type"] == etype].groupby("subject_id")["day"].min()
        crit = ev.set_index("subject_id")[col].reindex(dec.index)
        res[e] = dec[crit.isna() | (dec < crit)]
    return res


def censor_at_decisions(lm: pd.DataFrame, ev: pd.DataFrame, outcomes: pd.DataFrame) -> pd.DataFrame:
    """M27 · Censura en la fecha de una decisión tomada antes de cumplir criterios (ver app_landmarks)."""
    lm = lm.copy()
    early = early_decisions(ev, outcomes)
    t = lm["day"]
    cuts = []
    for e in ["N", "R"]:
        d = lm["subject_id"].map(early[e])
        cuts.append(d)
        lm.loc[d.notna() & (t >= d), f"at_risk_{e}"] = False
        late = d.notna() & (t < d) & (lm[f"time_{e}"] > d - t)
        lm.loc[late, f"time_{e}"] = (d - t)[late]
        lm.loc[late, f"status_{e}"] = 0
    d = np.fmin(cuts[0], cuts[1])
    lm.loc[d.notna() & (t >= d), "at_risk_first"] = False
    late = d.notna() & (t < d) & (lm["time_first"] > d - t)
    lm.loc[late, "time_first"] = (d - t)[late]
    lm.loc[late, "status_first"] = 0
    lm.attrs["decisiones_tempranas"] = {e: int(len(early[e])) for e in early}
    return lm


def collect_training_data(conn, real_only: bool = False) -> pd.DataFrame:
    """Lo que aporta al reentreno: TODOS los pacientes de la app con seguimiento (también los que
    aún no han tenido eventos: si solo se usaran los que los tienen, el riesgo se inflaría), con
    las etiquetas sin profecía autocumplida (M27) y un id que no choca con los de la base.
    `real_only`: sin los pacientes SINTÉTICOS de la demo (para un modelo entrenado con datos reales,
    aprender de pacientes inventados lo estropearía)."""
    lm = app_landmarks(conn, for_training=True)
    if len(lm) and real_only:
        fake = {f"app-{r[0]}" for r in conn.execute(
            "SELECT patient_id FROM patients WHERE demo=1 AND COALESCE(origen, 'app')='app'")}
        info = lm.attrs.get("decisiones_tempranas", {})
        lm = lm[~lm["subject_id"].astype(str).isin(fake)].reset_index(drop=True)
        lm.attrs["decisiones_tempranas"] = info
    if len(lm):
        info = lm.attrs.get("decisiones_tempranas", {})
        num = lm["subject_id"].astype(str).str.replace("app-", "", regex=False).astype(int)
        lm = lm.assign(subject_id=num + LOCAL_ID_OFFSET)   # "app-12" → 10000012 (numérico, sin choques)
        lm.attrs["decisiones_tempranas"] = info
    return lm


def local_summary(local_lm: pd.DataFrame) -> dict:
    """Cuántos datos del hospital hay para aprender (para la página Modelo)."""
    if local_lm is None or not len(local_lm):
        return {"pacientes": 0, "visitas": 0, "eventos_N": 0, "eventos_R": 0, "decisiones_tempranas": {}}
    out = {"pacientes": int(local_lm["subject_id"].nunique()), "visitas": int(len(local_lm)),
           "decisiones_tempranas": local_lm.attrs.get("decisiones_tempranas", {})}
    for e in ["N", "R"]:
        m = local_lm[f"at_risk_{e}"].astype(bool) & (local_lm[f"time_{e}"] > 0)
        out[f"eventos_{e}"] = int(local_lm.loc[m & (local_lm[f"status_{e}"] == 1), "subject_id"].nunique())
    return out


def _compose(old: tuple | None, new: tuple) -> tuple:
    """Recalibrar algo ya recalibrado: a2 + b2·(a1 + b1·x) = (a2 + b2·a1) + (b2·b1)·x."""
    if not old:
        return new
    return (new[0] + new[1] * old[0], new[1] * old[1])


def _cal_summary(df, p, ev):
    m, t, s = E._ts(df, ev)
    return {"predicho_6m": float(np.mean(np.asarray(p)[m.to_numpy()])),
            "observado_6m": float(E.aalen_johansen(t, s, 6 * DPM, 1)),
            "pendiente": E.calibration_slope(df, p, ev, 6), "IPA": E.scaled_brier(df, p, ev, 6),
            "C": E.c_index(df, p, ev)}


def recalibrate(active_model, local_lm: pd.DataFrame, horizon_months: int = 6,
                min_events: int = 10, folds: int = 5):
    """Nivel 2 · Recalibración con los resultados del hospital (M28). No cambia el orden de los
    pacientes (ni las explicaciones): solo ajusta los números para que «20 %» sea 20 de cada 100
    AQUÍ. IPCW y la misma regla que el modelo (pendiente si se aleja > 10 %; si no, solo el nivel).
    El «después» se mide con validación cruzada por paciente (cada uno, recalibrado sin él).
    Devuelve (copia del modelo con la recalibración compuesta | None, informe)."""
    from sklearn.model_selection import GroupKFold
    n_pat = 0 if local_lm is None or not len(local_lm) else local_lm["subject_id"].nunique()
    if n_pat < config.RECALIBRATION_MIN_OUTCOMES:
        return None, {"motivo": f"Hacen falta al menos {config.RECALIBRATION_MIN_OUTCOMES} pacientes con "
                                f"seguimiento (hay {n_pat})."}
    p = active_model.predict_cumulative_incidence(local_lm, [horizon_months])
    new_recal = dict(getattr(active_model, "recal_", {}) or {})
    report, changed = {}, False
    for ev in ["N", "R"]:
        col = f"p_{ev}_{horizon_months}m"
        n_ev = local_summary(local_lm)[f"eventos_{ev}"]
        if n_ev < min_events:
            report[ev] = {"aplicado": "no", "motivo": f"solo {n_ev} pacientes con el evento (mínimo {min_events})"}
            continue
        rc = choose_recal(fit_recal(local_lm, p[col], ev, horizon_months))
        if rc is None:
            report[ev] = {"aplicado": "no", "motivo": "ya está bien calibrado aquí", "antes": _cal_summary(local_lm, p[col], ev)}
            continue
        after = p[col].copy()
        idx = np.arange(len(local_lm))
        for tr, va in GroupKFold(n_splits=min(folds, n_pat)).split(idx, groups=local_lm["subject_id"]):
            r = choose_recal(fit_recal(local_lm.iloc[tr], p[col].iloc[tr], ev, horizon_months))
            if r is not None:
                after.iloc[va] = models._apply_recal(p[col].iloc[va].to_numpy(), r)
        before_s, after_s = _cal_summary(local_lm, p[col], ev), _cal_summary(local_lm, after, ev)
        if after_s["IPA"] < before_s["IPA"]:   # medido sin hacer trampa, empeora: no se toca
            report[ev] = {"aplicado": "no", "antes": before_s, "después (validación cruzada)": after_s,
                          "motivo": f"empeoraría (IPA {before_s['IPA']:.2f} → {after_s['IPA']:.2f})".replace(".", ",")}
            continue
        report[ev] = {"aplicado": "pendiente" if rc[1] != 1.0 else "nivel", "corrección": rc,
                      "antes": before_s, "después (validación cruzada)": after_s}
        new_recal[ev] = _compose(new_recal.get(ev), rc)
        changed = True
    if not changed:
        return None, report
    new = copy.deepcopy(active_model)
    new.recal_ = new_recal
    return new, report


def _local_split(local_lm: pd.DataFrame, frac: float = 0.3, seed: int = 0):
    ids = local_lm["subject_id"].unique()
    rng = np.random.default_rng(seed)
    test_ids = set(rng.choice(ids, size=int(round(frac * len(ids))), replace=False))
    m = local_lm["subject_id"].isin(test_ids)
    return local_lm[~m].reset_index(drop=True), local_lm[m].reset_index(drop=True)


def _local_eval(model, df):
    p = model.predict_cumulative_incidence(df, [6])
    return {ev: {"C": E.c_index(df, p[f"p_{ev}_6m"], ev), "IPA": E.scaled_brier(df, p[f"p_{ev}_6m"], ev, 6)}
            for ev in ["N", "R"]}


def train_candidate(base_lm: pd.DataFrame, local_lm: pd.DataFrame, data_source: str,
                    penalizer: float | None = None, active_model=None, active_metrics: dict | None = None,
                    active_meta: dict | None = None, n_jobs: int = 1, min_local_test: int = 30):
    """Nivel 3 · Reentreno con la MISMA receta que el modelo vigente (variables, penalización,
    recalibración fuera de pliegue con IPCW, umbrales y cono de la FVC; M28) con los datos base +
    el 70 % de los pacientes del hospital. Se evalúa en los MISMOS pacientes de prueba de la base
    y, si hay al menos `min_local_test`, en el 30 % de pacientes del hospital apartados."""
    meta = active_meta or {}
    spec = {**features.DEFAULT_SPEC, **(meta.get("spec") or getattr(active_model, "spec", None) or {})}
    penalizer = penalizer or meta.get("penalizer") or getattr(active_model, "penalizer", None)
    local_train, local_test = (local_lm, local_lm.iloc[:0])
    if local_lm is not None and len(local_lm) and local_lm["subject_id"].nunique() >= 2 * min_local_test:
        local_train, local_test = _local_split(local_lm)
    cand, cm = train_and_evaluate(base_lm, data_source, penalizer=penalizer, extra_train=local_train,
                                  split=features.patient_split(base_lm), verbose=False, spec=spec,
                                  oof_recal=True, n_jobs=n_jobs)
    if active_model is not None and getattr(active_model, "fvc_prior_", None) is not None:
        cand.fvc_prior_ = active_model.fvc_prior_          # el cono de la FVC se conserva
    if active_metrics:
        th = {k: v for k, v in (active_metrics.get("thresholds") or {}).items() if k in ("N_6m_yellow", "R_6m")}
        cm.setdefault("thresholds", {}).update(th)         # mismos umbrales (M26)
    cm["local"] = {"pacientes_entrena": int(local_train["subject_id"].nunique()) if len(local_train) else 0,
                   "pacientes_prueba": int(local_test["subject_id"].nunique()) if len(local_test) else 0}
    if len(local_test) and active_model is not None:
        cm["local"]["candidato"] = _local_eval(cand, local_test)
        cm["local"]["vigente"] = _local_eval(active_model, local_test)
    return cand, cm


def passes_quality_gate(candidate_metrics: dict, active_metrics: dict) -> tuple[bool, str]:
    """¿Se puede promover? Puerta doble (M28). En la prueba de la base y, si la hay, en los pacientes
    del hospital apartados: el C-index no cae más de PROMOTION_MAX_CINDEX_DROP y la calibración
    (Brier en la base, IPA en el hospital) no empeora más de PROMOTION_MAX_BRIER_INCREASE."""
    reasons = []
    for ev in ["N", "R"]:
        c = candidate_metrics["models"]["main"][ev]
        a = active_metrics["models"]["main"][ev]
        if c["c_index"] < a["c_index"] - config.PROMOTION_MAX_CINDEX_DROP:
            reasons.append(f"{ev} (base): el C-index baja de {a['c_index']:.3f} a {c['c_index']:.3f}")
        if c["brier_6m"] > a["brier_6m"] + config.PROMOTION_MAX_BRIER_INCREASE:
            reasons.append(f"{ev} (base): el Brier a 6 m sube de {a['brier_6m']:.3f} a {c['brier_6m']:.3f}")
    loc = candidate_metrics.get("local", {})
    if "candidato" in loc:
        for ev in ["N", "R"]:
            c, a = loc["candidato"][ev], loc["vigente"][ev]
            if np.isfinite(c["C"]) and np.isfinite(a["C"]) and c["C"] < a["C"] - config.PROMOTION_MAX_CINDEX_DROP:
                reasons.append(f"{ev} (hospital): el C-index baja de {a['C']:.3f} a {c['C']:.3f}")
            if np.isfinite(c["IPA"]) and np.isfinite(a["IPA"]) and c["IPA"] < a["IPA"] - 2 * config.PROMOTION_MAX_BRIER_INCREASE:
                reasons.append(f"{ev} (hospital): el IPA baja de {a['IPA']:.3f} a {c['IPA']:.3f}")
    where = "en la base y en los pacientes del hospital" if "candidato" in loc else \
        "en la base (aún no hay bastantes pacientes del hospital para apartar)"
    if reasons:
        return False, "No pasa la puerta de calidad: " + "; ".join(reasons)
    return True, f"Pasa la puerta de calidad {where}: no empeora la discriminación ni la calibración."


def detect_drift(train_stats: dict, new_lm: pd.DataFrame,
                 cols=("age", "dfs", "bulbar", "fvc_last", "months_since_onset")) -> pd.DataFrame:
    """Diferencia de medias estandarizada entre entrenamiento y pacientes de la app.
    |d| > 0.5 → los pacientes nuevos se parecen poco a los de entrenamiento."""
    rows = []
    for c in cols:
        if c not in train_stats or new_lm.empty:
            continue
        mu, sd = train_stats[c]["mean"], train_stats[c]["std"] or 1.0
        new_mu = new_lm[c].mean()
        d = (new_mu - mu) / sd
        rows.append({"variable": features.FEATURE_LABELS.get(c, c), "entrenamiento": mu,
                     "app": new_mu, "diferencia_estandarizada": d, "aviso": abs(d) > 0.5})
    return pd.DataFrame(rows)


def write_report(metrics: dict, path: Path) -> None:
    """Informe Markdown con resultados AGREGADOS (sin datos individuales)."""
    tab = results_table(metrics).round(3)
    fv = metrics["models"]["first_visit"]
    lines = [
        f"# Resultados Atempo · datos: {metrics['data_source']}",
        "",
        f"Pacientes de entrenamiento: {metrics['n_train_patients']} · de prueba: {metrics['n_test_patients']} "
        f"(partición por paciente). Eventos en prueba: N = {metrics['events_test']['N']}, "
        f"R = {metrics['events_test']['R']}.",
        "",
        "## Comparativa (todas las visitas de los pacientes de prueba)",
        "",
        tab.to_markdown(index=False),
        "",
        "## Solo la primera visita (comparación justa con un modelo \"de una vez\")",
        "",
        f"- C-index N · Atempo: {fv['main_N_c']:.3f} · Lizio: {fv['lizio_N_c']:.3f} · línea base: {fv['baseline_N_c']:.3f}",
        "",
        f"## Nivel de alerta: umbral por relación de daños ({metrics.get('harm_ratio', config.HARM_RATIO):g} : 1 "
        f"→ umbral {config.threshold_from_harm(metrics.get('harm_ratio', config.HARM_RATIO)):.0%}), medido en prueba",
        "",
        "\"Llegar tarde a la gastrostomía es N veces peor que plantearla antes de tiempo\" → "
        "umbral = 1 / (1 + N). Más abajo, el mismo modelo con otras relaciones y con la regla de "
        f"sensibilidad ≥ {config.TARGET_SENSITIVITY:.0%} (umbral elegido en entrenamiento).",
        "",
        pd.DataFrame(metrics["at_threshold"]).T.round(3).to_markdown(),
        "",
        "### Sonda (N) a 6 meses según la relación de daños",
        "",
        pd.DataFrame(metrics.get("harm_ratio_table", {}).get("N", [])).round(3).to_markdown(index=False),
        "",
        "### Regla alternativa: sensibilidad ≥ objetivo",
        "",
        pd.DataFrame(metrics.get("at_threshold_sensitivity_rule", {})).T.round(3).to_markdown(),
        "",
        "## Rendimiento por subgrupos (prueba)",
        "",
        f"Sin cifra si el subgrupo tiene menos de {E.MIN_SUBGROUP_EVENTS} eventos.",
        "",
        E.subgroup_table(metrics.get("subgroups", {})).round(3).to_markdown(index=False)
        if metrics.get("subgroups") else "(no calculado en esta versión)",
        "",
        "## Variables elegidas por LASSO (hazard ratio e IC 95 %)",
        "",
        pd.DataFrame(metrics["summary"])[["evento", "descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "HR_por_DE"]]
        .round(3).to_markdown(index=False),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
