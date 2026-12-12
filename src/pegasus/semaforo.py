"""
Nivel de alerta con DOS umbrales, cada uno con su misión.

  🔴 Rojo     «actuar»: riesgo de sonda a 6 m ≥ umbral por relación de daños (4:1 → 20 %),
              o la ventana segura se cierra en ≤ 3 meses.
  🟡 Amarillo «que no se escape nadie»: riesgo de sonda a 6 m ≥ umbral amarillo, elegido en
              ENTRENAMIENTO para que rojo + amarillo detecte al menos al 90 % de quienes
              necesitarán sonda en 6 meses; o la ventana segura se cierra en ≤ 6 meses.
  🟢 Verde    lo demás.

«¿Cuál llega antes?» ya no cambia el color: en PRO-ACT la respiración llega antes en la mayoría,
y esa regla ponía en amarillo el 41 % de las visitas por sí sola. Se sigue diciendo en la ficha (#21)
y ya cuenta en el color a través de la ventana segura (que se cierra con el riesgo de VNI).

Mismas reglas que `predict._traffic_light` (la ficha); aquí se aplican a miles de visitas a la vez
para elegir el umbral amarillo (en entrenamiento) y medirlo (en prueba).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, evaluate as E
from .models import GRID_DAYS, _apply_recal as _recal

MONTHS = GRID_DAYS / config.DAYS_PER_MONTH
TARGET_SENSITIVITY_YELLOW = 0.90
LIGHTS = ("rojo", "amarillo", "verde")


def _at(curves: np.ndarray, months: float) -> np.ndarray:
    j = int(np.searchsorted(GRID_DAYS, months * config.DAYS_PER_MONTH + 1e-6, side="right") - 1)
    return curves[:, j]


def components(model, df: pd.DataFrame, safe_risk: float | None = None) -> pd.DataFrame:
    """Lo que necesita el nivel de alerta, por visita: riesgo de sonda a 6 y 12 m, ventana segura,
    P(respiración antes) y si ya usa VNI. Igual que en la ficha (con la recalibración del modelo)."""
    safe_risk = config.SAFE_WINDOW_R_RISK if safe_risk is None else safe_risk
    recal = getattr(model, "recal_", {}) or {}
    c = model.curves(df)
    cn, cr = _recal(c["N"], recal.get("N")), _recal(c["R"], recal.get("R"))
    reach = cr >= safe_risk
    first = np.where(reach.any(axis=1), reach.argmax(axis=1), -1)
    window = np.where(first >= 0, MONTHS[np.clip(first, 0, None)], np.nan)
    has_r = (df["r3"] <= config.R_RESP_INSUF_MAX).fillna(False).to_numpy() if "r3" in df else np.zeros(len(df), bool)
    return pd.DataFrame({"p_n6": _at(cn, 6), "p_n12": _at(cn, 12), "window": window,
                         "p_r_first": model.p_r_before_n(df).to_numpy(), "has_r": has_r}, index=df.index)


def lights(comp: pd.DataFrame, thr_red: float, thr_yellow: float) -> pd.Series:
    """Color por visita (vectorizado; mismas reglas que predict._traffic_light)."""
    w = comp["window"].where(~comp["has_r"]).fillna(99).to_numpy()
    p6 = comp["p_n6"].to_numpy()
    red = (p6 >= thr_red) | (w <= config.RED_WINDOW_MONTHS)
    yellow = (p6 >= thr_yellow) | (w <= config.YELLOW_WINDOW_MONTHS)
    return pd.Series(np.where(red, "rojo", np.where(yellow, "amarillo", "verde")), index=comp.index)


def lights_v1(comp: pd.DataFrame, thr_red: float) -> pd.Series:
    """El nivel de alerta anterior (solo para comparar): amarillo = mitad del rojo, o riesgo a 12 m ≥ rojo,
    o ventana ≤ 6 m, o «la respiración antes» con ventana ≤ 12 m."""
    w = comp["window"].where(~comp["has_r"]).fillna(99).to_numpy()
    p6, p12 = comp["p_n6"].to_numpy(), comp["p_n12"].to_numpy()
    red = (p6 >= thr_red) | (w <= config.RED_WINDOW_MONTHS)
    yellow = ((p6 >= thr_red / 2) | (p12 >= thr_red) | (w <= config.YELLOW_WINDOW_MONTHS)
              | ((comp["p_r_first"].to_numpy() >= config.R_FIRST_ALERT) & (w <= 12)))
    return pd.Series(np.where(red, "rojo", np.where(yellow, "amarillo", "verde")), index=comp.index)


def _sens(df: pd.DataFrame, alert: pd.Series) -> dict:
    return E.threshold_metrics(df, alert.astype(float), "N", 6, 0.5)


def choose_yellow(train: pd.DataFrame, comp: pd.DataFrame, thr_red: float,
                  target: float = TARGET_SENSITIVITY_YELLOW) -> float:
    """El umbral amarillo MÁS ALTO con el que rojo + amarillo detecta ≥ `target` de quienes
    necesitarán sonda en 6 meses. Se elige en ENTRENAMIENTO (nunca en prueba)."""
    best = 0.005
    for u in np.arange(thr_red, 0.004, -0.005):
        alert = lights(comp, thr_red, float(u)) != "verde"
        if _sens(train, alert)["sensibilidad"] >= target:
            best = float(u)
            break
    return round(best, 3)


SUBGROUPS = {"Todos": lambda d: pd.Series(True, index=d.index),
             "Inicio bulbar": lambda d: d["bulbar_onset"] == 1,
             "Inicio espinal": lambda d: d["bulbar_onset"] == 0}


def evaluate(df: pd.DataFrame, comp: pd.DataFrame, thr_red: float, thr_yellow: float,
             col: pd.Series | None = None) -> dict:
    """Cómo se comporta el nivel de alerta en `df` (prueba): sensibilidad del rojo solo y de
    rojo + amarillo, valor predictivo y % de visitas de cada color, en total y por inicio.
    Las sensibilidades se estiman con Aalen-Johansen y se recortan a 1."""
    col = lights(comp, thr_red, thr_yellow) if col is None else col
    out = {"umbral_rojo": thr_red, "umbral_amarillo": thr_yellow, "grupos": {}}
    for name, fn in SUBGROUPS.items():
        m = fn(df).fillna(False).to_numpy(bool)
        d, c = df[m], col[m]
        at = d["at_risk_N"].astype(bool) & (d["time_N"] > 0)
        cc = c[at]
        red = _sens(d, c == "rojo")
        both = _sens(d, c != "verde")
        out["grupos"][name] = {
            "visitas": int(at.sum()),
            "sens_rojo": min(red["sensibilidad"], 1.0), "vpp_rojo": red["VPP"],
            "sens_rojo_amarillo": min(both["sensibilidad"], 1.0), "vpp_rojo_amarillo": both["VPP"],
            "vpn_verde": both["VPN"],
            **{f"%_{k}": float(100 * (cc == k).mean()) for k in LIGHTS},
        }
    return out


def table(ev: dict) -> pd.DataFrame:
    rows = []
    for name, g in ev["grupos"].items():
        rows.append({"grupo": name, "visitas": g["visitas"],
                     "% rojo": g["%_rojo"], "% amarillo": g["%_amarillo"], "% verde": g["%_verde"],
                     "detecta (rojo)": g["sens_rojo"], "detecta (rojo + amarillo)": g["sens_rojo_amarillo"],
                     "aciertan los rojos": g["vpp_rojo"], "verde sin sonda a 6 m": g["vpn_verde"]})
    return pd.DataFrame(rows)
