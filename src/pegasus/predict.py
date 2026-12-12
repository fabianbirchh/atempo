"""
Pronóstico de un paciente de la BD con el modelo vigente.

Nivel 1 del modelo adaptativo: el pronóstico se recalcula con cada visita nueva,
usando TODA la historia acumulada hasta esa visita (y nada posterior).
"""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from . import config, db, features, fvc_cone, insights, registry, similar
from .models import GRID_DAYS

DPM = config.DAYS_PER_MONTH
MONTHS = GRID_DAYS / DPM


def _apply_recal(p: np.ndarray, recal: tuple | None) -> np.ndarray:
    if not recal:
        return p
    a, b = recal
    pp = np.clip(p, 1e-6, 1 - 1e-6)
    return 1 / (1 + np.exp(-(a + b * np.log(pp / (1 - pp)))))


def _at(curve: np.ndarray, months: float) -> float:
    j = int(np.searchsorted(GRID_DAYS, months * DPM + 1e-6, side="right") - 1)
    return float(curve[j])


def _traffic_light(p_n6: float, p_n12: float, window: float | None, thr: float,
                   has_n: bool, has_r: bool, p_r_first: float = 0.0,
                   thr_yellow: float | None = None) -> str:
    """Rojo = actuar (relación de daños). Amarillo = que no se escape nadie (umbral elegido en
    entrenamiento para que rojo + amarillo detecte ≥ 90 %; ver src/pegasus/semaforo.py).
    Las mismas reglas, vectorizadas, están en semaforo.lights."""
    thr_yellow = thr / 2 if thr_yellow is None else min(thr_yellow, thr)
    if has_n:
        return "gris"   # ya lleva sonda: la pregunta de la PEG ya está respondida
    # Si ya usa VNI la "ventana" ya se ha cerrado: el nivel de alerta depende solo del riesgo nutricional
    w = 99 if (window is None or has_r) else window
    if p_n6 >= thr or w <= config.RED_WINDOW_MONTHS:
        return "rojo"
    if p_n6 >= thr_yellow or w <= config.YELLOW_WINDOW_MONTHS:
        return "amarillo"
    # «¿Cuál llega antes?» no cambia el color (ponía en amarillo al 41 % de las visitas):
    # se explica en la ficha (#21) y ya cuenta a través de la ventana segura.
    return "verde"


def _message_key(light: str, p_r_first: float, has_r: bool) -> str:
    """Clave del mensaje clínico (los textos, en castellano y catalán, están en explain.MESSAGES)."""
    if light == "gris":
        return "tube"
    if has_r:
        return "niv_act" if light in ("rojo", "amarillo") else "niv_ok"
    if light == "rojo":
        return "red_resp_first" if p_r_first >= config.R_FIRST_ALERT else "red"
    if light == "amarillo" and p_r_first >= config.R_FIRST_ALERT:
        return "yellow_resp_first"
    return {"amarillo": "yellow", "verde": "green"}[light]


def semaphore_threshold(metrics: dict, harm_ratio: float | None = None) -> float:
    """Umbral del nivel de alerta para P(N a 6 m). Con la regla de daños: 1 / (1 + relación)."""
    if harm_ratio is not None:
        return config.threshold_from_harm(harm_ratio)
    if metrics.get("threshold_rule", config.THRESHOLD_RULE) == "harm":
        return config.threshold_from_harm(metrics.get("harm_ratio", config.HARM_RATIO))
    return metrics.get("thresholds", {}).get("N_6m", config.DEFAULT_THRESHOLD_N6)


def yellow_threshold(metrics: dict, thr_red: float) -> float:
    """Umbral amarillo: el del modelo si lo trae; si no, la relación de daños 9:1 (10 %, M26)."""
    y = metrics.get("thresholds", {}).get("N_6m_yellow")
    if y is None:
        y = config.threshold_from_harm(config.HARM_RATIO_YELLOW)
    return min(float(y), thr_red)


def threshold_r(metrics: dict) -> float:
    """Umbral de aviso respiratorio (P(VNI a 6 m)): relación de daños 6:1 → 14 % (M26)."""
    return float(metrics.get("thresholds", {}).get("R_6m", config.threshold_from_harm(config.HARM_RATIO_R)))


def _uncertainty(model, row):
    """Banda 10-90 % del riesgo con los Cox bootstrap (si el modelo los lleva)."""
    ens = getattr(model, "ensemble_", None)
    if not ens:
        return None
    from .challengers import uncertainty_band
    try:
        band = uncertainty_band(ens, row)
    except Exception:   # nunca romper la ficha por la banda
        return None
    recal = getattr(model, "recal_", {}) or {}
    for ev, rc in recal.items():   # misma recalibración que la curva principal
        if ev in band:
            band[ev]["lo"] = _apply_recal(np.array(band[ev]["lo"]), rc).tolist()
            band[ev]["hi"] = _apply_recal(np.array(band[ev]["hi"]), rc).tolist()
            for h in (3, 6, 12):
                lo, hi = band[ev][f"{h}m"]
                band[ev][f"{h}m"] = (float(_apply_recal(np.array([lo]), rc)[0]), float(_apply_recal(np.array([hi]), rc)[0]))
    return band


def predict_from_frames(model, metrics: dict, frames: dict, upto: int | None = None,
                        safe_risk: float | None = None, harm_ratio: float | None = None) -> dict:
    """Pronóstico en la visita `upto` (índice; por defecto la última) usando solo visitas <= upto.

    `safe_risk`: riesgo de VNI que cierra la ventana segura (por defecto config.SAFE_WINDOW_R_RISK).
    Es un supuesto clínico ajustable, no un resultado del modelo.
    `harm_ratio`: cuántas veces peor es llegar tarde que adelantarse (umbral del nivel de alerta).
    """
    a = frames["alsfrs"]
    if a.empty:
        raise ValueError("El paciente no tiene visitas")
    upto = len(a) - 1 if upto is None else upto
    t = a["day"].iloc[upto]
    feats = features.patient_features(a[a["day"] <= t], frames["fvc"][frames["fvc"]["day"] <= t],
                                      frames["weight"][frames["weight"]["day"] <= t], frames["patient"])
    row = feats.iloc[[-1]].reset_index(drop=True)
    prev = feats.iloc[[-2]].reset_index(drop=True) if len(feats) > 1 else None

    recal = getattr(model, "recal_", {}) or {}
    curves = model.curves(row)
    cif_n = _apply_recal(curves["N"][0], recal.get("N"))
    cif_r = _apply_recal(curves["R"][0], recal.get("R"))
    p_rf = float(model.p_r_before_n(row).iloc[0])

    has_n = bool(row["q3"].iloc[0] <= config.N_SWALLOW_MAX or row["has_q5b"].iloc[0])
    r3 = row["r3"].iloc[0]
    has_r = bool(pd.notna(r3) and r3 <= config.R_RESP_INSUF_MAX)

    safe_risk = config.SAFE_WINDOW_R_RISK if safe_risk is None else safe_risk
    reach = np.where(cif_r >= safe_risk)[0]
    window = None if has_r else (float(MONTHS[reach[0]]) if len(reach) else None)
    if has_r:
        window = 0.0
    thr = semaphore_threshold(metrics, harm_ratio)
    p = {f"p_n_{h}m": _at(cif_n, h) for h in config.HORIZONS_MONTHS}
    p.update({f"p_r_{h}m": _at(cif_r, h) for h in config.HORIZONS_MONTHS})
    thr_y = yellow_threshold(metrics, thr)
    light = _traffic_light(p["p_n_6m"], p["p_n_12m"], window, thr, has_n, has_r, p_rf, thr_y)
    p.update({"p_r_before_n": p_rf, "safe_window_months": window, "traffic_light": light,
              "threshold_n6": thr, "threshold_n6_yellow": thr_y, "has_n": has_n, "has_r": has_r,
              "threshold_r6": threshold_r(metrics),
              # Aviso respiratorio: «valorar adelantar la evaluación respiratoria» (no cambia el color)
              "alert_r": bool(not has_r and p["p_r_6m"] >= threshold_r(metrics)),
              "message_key": _message_key(light, p_rf, has_r)})
    from .explain import MESSAGES
    p["message"] = MESSAGES["es"][p["message_key"]]
    p.update(insights.r_first_info(model, row, p))                       # #21
    return {
        "prediction": p,
        "curves": {"months": MONTHS, "N": cif_n, "R": cif_r},
        "top_factors": {ev: insights.clinical_factors(model, row, ev, 3) for ev in ("N", "R")},  # #22
        "changes": insights.what_changed(model, prev, row),                # #23
        "data_quality": insights.data_quality(model, row, metrics),        # #24
        "similar": similar.lookup(getattr(model, "similar_", None), row),  # #28
        "fvc_cone": fvc_cone.project(getattr(model, "fvc_prior_", None), frames["fvc"], t,   # #34
                                     row["dfs"].iloc[0], row["bulbar_onset"].iloc[0]),
        "uncertainty": _uncertainty(model, row),                            # banda por paciente
        "features": row.iloc[0].to_dict(),
        "visit_index": upto,
    }


def predict_patient(conn, patient_id: int, at_visit_id: int | None = None, save: bool = True,
                    model_bundle=None, safe_risk: float | None = None,
                    harm_ratio: float | None = None) -> dict:
    """Pronóstico en la última visita (o en `at_visit_id`: máquina del tiempo).
    Guarda la predicción en la BD con la versión del modelo (trazabilidad)."""
    model, metrics, meta = model_bundle or registry.load_active()
    h = db.get_patient_history(conn, patient_id)
    frames = db.history_to_frames(h)
    upto = frames["visit_ids"].index(at_visit_id) if at_visit_id is not None else None
    out = predict_from_frames(model, metrics, frames, upto, safe_risk, harm_ratio)
    visit_id = frames["visit_ids"][out["visit_index"]]
    out["visit_id"] = visit_id
    out["visit_date"] = frames["dates"][out["visit_index"]]
    out["model"] = {"version": meta["version"], "c_index_N": metrics["models"]["main"]["N"]["c_index"],
                    "c_index_R": metrics["models"]["main"]["R"]["c_index"],
                    "data_source": metrics.get("data_source")}
    if save:
        db.save_prediction(conn, visit_id, meta["version"], out)
    return out


def predict_all(conn, model_bundle=None) -> int:
    """Recalcula la última visita de todos los pacientes (p. ej. tras promover un modelo)."""
    bundle = model_bundle or registry.load_active()
    n = 0
    for pid in db.list_patients(conn)["patient_id"]:
        try:
            predict_patient(conn, int(pid), model_bundle=bundle)
            n += 1
        except ValueError:
            pass
    return n


def what_if(conn, patient_id: int, changes: dict, months_ahead: float = 3, model_bundle=None) -> dict:
    """Simulador "¿y si…?": añade una visita HIPOTÉTICA dentro de `months_ahead` meses,
    copia de la última con los cambios indicados (p. ej. {"q3": 2, "fvc_pct": 60,
    "weight_kg": 70}), y predice. No se guarda nada en la BD."""
    model, metrics, meta = model_bundle or registry.load_active()
    h = db.get_patient_history(conn, patient_id)
    v = h["visits"]
    new = v.iloc[[-1]].copy()
    new["visit_date"] = (pd.to_datetime(new["visit_date"]) + timedelta(days=round(months_ahead * DPM))).dt.strftime("%Y-%m-%d")
    new["visit_id"] = -1
    for k, val in changes.items():
        new[k] = val
    h = {**h, "visits": pd.concat([v, new], ignore_index=True)}
    return predict_from_frames(model, metrics, db.history_to_frames(h))
