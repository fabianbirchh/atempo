"""
Paso 4 · Evaluación con métricas clínicas (NO accuracy). Ver docs/02_enfoque.md §5.

Lo que pidió el mentor (guía TRIPOD+AI):
  - Discriminación: ¿ordena bien a los pacientes?  → C-index, AUC dependiente del tiempo.
  - Calibración: ¿un 30 % es un 30 %?               → tabla/gráfico por horizonte, pendiente, Brier.
  - Utilidad: ¿cambia alguna decisión?              → curva de decisión (beneficio neto).

Todo tiene en cuenta la censura y la muerte como riesgo competitivo: el riesgo
"observado" de un grupo se estima con Aalen-Johansen, nunca con 1 − Kaplan-Meier.

Convención de columnas (de features.add_outcomes):
  time_<E> (días desde la visita), status_<E> (1 = evento, 2 = muerte antes, 0 = censura).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from lifelines.utils import concordance_index

from . import config

DPM = config.DAYS_PER_MONTH


def _ts(df: pd.DataFrame, event: str):
    m = df[f"at_risk_{event}"].astype(bool) & (df[f"time_{event}"] > 0)
    return m, df.loc[m, f"time_{event}"].to_numpy(float), df.loc[m, f"status_{event}"].to_numpy(int)


# ── Estimadores no paramétricos ───────────────────────────────────────
def aalen_johansen(time: np.ndarray, status: np.ndarray, horizon_days: float, cause: int = 1) -> float:
    """Incidencia acumulada de `cause` hasta `horizon_days` (Aalen-Johansen).
    status: 0 = censura, cualquier otro valor = una causa."""
    order = np.argsort(time, kind="mergesort")
    t, s = time[order], status[order]
    n = len(t)
    surv, cif, i = 1.0, 0.0, 0
    while i < n and t[i] <= horizon_days:
        j = i
        while j < n and t[j] == t[i]:
            j += 1
        at_risk = n - i
        d_cause = np.sum(s[i:j] == cause)
        d_any = np.sum(s[i:j] != 0)
        cif += surv * d_cause / at_risk
        surv *= 1 - d_any / at_risk
        i = j
    return float(cif)


def _censoring_km(time: np.ndarray, status: np.ndarray):
    """Kaplan-Meier de la censura, G(t) = P(no censurado en t), para los pesos IPCW."""
    order = np.argsort(time, kind="mergesort")
    t, c = time[order], (status[order] == 0)
    uniq = np.unique(t)
    surv, vals, n = 1.0, [], len(t)
    for u in uniq:
        at_risk = np.sum(t >= u)
        d = np.sum((t == u) & c)
        surv *= 1 - d / at_risk if at_risk else 1
        vals.append(surv)
    vals = np.array(vals)

    def G(x):
        idx = np.searchsorted(uniq, x, side="left") - 1   # G(x−)
        return np.where(idx >= 0, vals[np.clip(idx, 0, None)], 1.0)
    return G


# ── Discriminación ────────────────────────────────────────────────────
def c_index(df_test: pd.DataFrame, risk: pd.Series, event: str) -> float:
    """C-index de Harrell para la causa `event` (la muerte cuenta como censura).
    Las filas sin predicción (p. ej. Lizio cuando faltan sus variables) no cuentan."""
    m, t, s = _ts(df_test, event)
    r = np.asarray(risk, float)[m.to_numpy()]
    ok = ~np.isnan(r)
    return float(concordance_index(t[ok], -r[ok], s[ok] == 1))


def auc_at_horizon(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                   df_train: pd.DataFrame | None = None) -> float:
    """AUC dependiente del tiempo (casos acumulados / controles dinámicos, con IPCW)."""
    from sksurv.metrics import cumulative_dynamic_auc
    from sksurv.util import Surv
    df_train = df_test if df_train is None else df_train
    mt, tt, st = _ts(df_train, event)
    m, t, s = _ts(df_test, event)
    h = min(horizon_months * DPM, t.max() - 1, tt.max() - 1)   # el seguimiento acaba en ~12 m
    if not np.any((t <= h) & (s == 1)):
        return float("nan")
    auc, _ = cumulative_dynamic_auc(Surv.from_arrays(st == 1, tt), Surv.from_arrays(s == 1, t),
                                    np.asarray(p)[m.to_numpy()], [h])
    return float(auc[0])


# ── Calibración ───────────────────────────────────────────────────────
def calibration_table(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                      bins: int = 10) -> pd.DataFrame:
    """Por grupos de riesgo predicho (deciles): predicho medio vs. observado (Aalen-Johansen)."""
    m, t, s = _ts(df_test, event)
    pp = np.asarray(p)[m.to_numpy()]
    q = pd.qcut(pd.Series(pp).rank(method="first"), bins, labels=False)
    rows = []
    for g in range(bins):
        k = (q == g).to_numpy()
        rows.append({"grupo": g + 1, "n": int(k.sum()), "predicho": float(pp[k].mean()),
                     "observado": aalen_johansen(t[k], s[k], horizon_months * DPM, 1)})
    return pd.DataFrame(rows)


def calibration_slope(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int) -> float:
    """Pendiente de calibración (ideal = 1): regresión logística de "tuvo el evento antes
    de h" sobre el logit del riesgo predicho. < 1 → el modelo es demasiado extremo;
    > 1 → demasiado tímido. Se excluyen las visitas censuradas antes de h (aproximación)."""
    from sklearn.linear_model import LogisticRegression
    m, t, s = _ts(df_test, event)
    pp = np.clip(np.asarray(p)[m.to_numpy()], 1e-4, 1 - 1e-4)
    h = horizon_months * DPM
    known = (t >= h - 1) | (s != 0)
    y = ((t <= h) & (s == 1))[known].astype(int)
    if y.min() == y.max():
        return float("nan")
    x = np.log(pp / (1 - pp))[known].reshape(-1, 1)
    return float(LogisticRegression(C=1e6).fit(x, y).coef_[0, 0])


def brier_at_horizon(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int) -> float:
    """Brier con censura (IPCW) y riesgos competitivos. Menor es mejor; 0 = perfecto."""
    m, t, s = _ts(df_test, event)
    pp = np.asarray(p)[m.to_numpy()]
    h = horizon_months * DPM
    G = _censoring_km(t, s)
    w = np.zeros_like(pp)
    y = np.zeros_like(pp)
    had_event = (t <= h) & (s == 1)
    other = (t <= h) & (s != 0) & (s != 1)
    beyond = t > h
    w[had_event | other] = 1 / np.clip(G(t[had_event | other]), 1e-3, None)
    w[beyond] = 1 / max(float(G(np.array([h]))[0]), 1e-3)
    y[had_event] = 1
    return float(np.sum(w * (y - pp) ** 2) / len(pp))


def ipcw_binary(df: pd.DataFrame, event: str, horizon_months: float):
    """«¿Tuvo el evento antes de h?» con pesos IPCW (como el Brier): las visitas censuradas antes de
    h no cuentan y las demás pesan 1/G para representarlas. Devuelve (máscara, y, pesos, usable)."""
    m, t, s = _ts(df, event)
    h = horizon_months * DPM
    G = _censoring_km(t, s)
    had = (t <= h) & (s == 1)
    other = (t <= h) & (s != 0) & (s != 1)
    beyond = t > h
    w = np.zeros(len(t))
    w[had | other] = 1 / np.clip(G(t[had | other]), 1e-3, None)
    w[beyond] = 1 / max(float(G(np.array([h]))[0]), 1e-3)
    return m, had.astype(int), w, (had | other | beyond)


def scaled_brier(df_test, p, event, horizon_months) -> float:
    """Brier escalado (IPA): 1 − Brier / Brier del modelo nulo (riesgo medio). > 0 = aporta."""
    m, t, s = _ts(df_test, event)
    null = aalen_johansen(t, s, horizon_months * DPM, 1)
    b0 = brier_at_horizon(df_test, pd.Series(np.full(len(df_test), null), index=df_test.index),
                          event, horizon_months)
    return float(1 - brier_at_horizon(df_test, p, event, horizon_months) / b0) if b0 > 0 else float("nan")


# ── Utilidad clínica y umbral del nivel de alerta ────────────────────────────
def _split_risk(t, s, pp, thr, h):
    pos = pp >= thr
    frac = pos.mean()
    r_pos = aalen_johansen(t[pos], s[pos], h, 1) if pos.any() else 0.0
    r_neg = aalen_johansen(t[~pos], s[~pos], h, 1) if (~pos).any() else 0.0
    return frac, r_pos, r_neg


def decision_curve(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                   thresholds=None) -> pd.DataFrame:
    """Beneficio neto del modelo frente a "intervenir a todos" y "a nadie" (=0).

    Beneficio neto(u) = VP/n − FP/n · u/(1−u). Con censura, VP/n y FP/n se estiman
    con la incidencia acumulada observada entre los positivos (Aalen-Johansen)."""
    m, t, s = _ts(df_test, event)
    pp = np.asarray(p)[m.to_numpy()]
    h = horizon_months * DPM
    thresholds = np.arange(0.05, 0.61, 0.05) if thresholds is None else thresholds
    r_all = aalen_johansen(t, s, h, 1)
    rows = []
    for u in thresholds:
        frac, r_pos, _ = _split_risk(t, s, pp, u, h)
        odds = u / (1 - u)
        rows.append({"umbral": float(u),
                     "modelo": frac * r_pos - frac * (1 - r_pos) * odds,
                     "todos": r_all - (1 - r_all) * odds,
                     "ninguno": 0.0})
    return pd.DataFrame(rows)


def threshold_metrics(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                      threshold: float) -> dict:
    """Sensibilidad, especificidad, VPP y VPN en un umbral, con censura (Aalen-Johansen)."""
    m, t, s = _ts(df_test, event)
    pp = np.asarray(p)[m.to_numpy()]
    h = horizon_months * DPM
    frac, r_pos, r_neg = _split_risk(t, s, pp, threshold, h)
    r_all = aalen_johansen(t, s, h, 1)
    return {
        "umbral": float(threshold),
        "sensibilidad": float(frac * r_pos / r_all) if r_all > 0 else float("nan"),
        "especificidad": float((1 - frac) * (1 - r_neg) / (1 - r_all)) if r_all < 1 else float("nan"),
        "VPP": float(r_pos),
        "VPN": float(1 - r_neg),
        "positivos_%": float(100 * frac),
    }


def choose_threshold(df_val: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                     target_sensitivity: float = config.TARGET_SENSITIVITY) -> float:
    """Umbral MÁS ALTO que aún consigue al menos `target_sensitivity`.
    Priorizamos no dejar escapar a quien necesitaba adelantar la PEG.
    Se elige en validación (entrenamiento), no en prueba."""
    best = 0.01
    for u in np.arange(0.01, 0.9, 0.01):
        if threshold_metrics(df_val, p, event, horizon_months, u)["sensibilidad"] >= target_sensitivity:
            best = float(u)
        else:
            break
    return best


# ── Informe completo de un modelo ─────────────────────────────────────
def evaluate_event(df_test: pd.DataFrame, preds: pd.DataFrame, event: str,
                   df_train: pd.DataFrame | None = None) -> dict:
    """Todas las métricas de un evento a 3, 6 y 12 meses (preds: columnas p_<E>_<h>m)."""
    out = {"c_index": c_index(df_test, preds[f"p_{event}_6m"], event)}
    for h in config.HORIZONS_MONTHS:
        col = f"p_{event}_{h}m"
        if col not in preds:
            continue
        out[f"auc_{h}m"] = auc_at_horizon(df_test, preds[col], event, h, df_train)
        out[f"brier_{h}m"] = brier_at_horizon(df_test, preds[col], event, h)
        out[f"ipa_{h}m"] = scaled_brier(df_test, preds[col], event, h)
        out[f"calib_slope_{h}m"] = calibration_slope(df_test, preds[col], event, h)
    return out


def compare_models(results: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Tabla final para la diapositiva: una fila por modelo."""
    return pd.DataFrame(results).T


# ── #30 · Rendimiento por subgrupos (equidad) ─────────────────────────
SUBGROUPS = {
    "sexo_hombre": ("Hombres", lambda d: d["male"] == 1),
    "sexo_mujer": ("Mujeres", lambda d: d["male"] == 0),
    "edad_<55": ("Edad < 55", lambda d: d["age"] < 55),
    "edad_55-65": ("Edad 55-65", lambda d: (d["age"] >= 55) & (d["age"] < 65)),
    "edad_>=65": ("Edad ≥ 65", lambda d: d["age"] >= 65),
    "inicio_bulbar": ("Inicio bulbar", lambda d: d["bulbar_onset"] == 1),
    "inicio_espinal": ("Inicio espinal", lambda d: d["bulbar_onset"] == 0),
}
MIN_SUBGROUP_EVENTS = 10   # con menos eventos el C-index no es fiable: no se informa


def subgroup_metrics(df_test: pd.DataFrame, preds: pd.DataFrame, horizon_months: int = 6) -> dict:
    """C-index y calibración de N y R en cada subgrupo del conjunto de PRUEBA.

    Devuelve {clave: {"label", "n_patients", "events_N", "c_index_N", "calib_slope_N", …}}.
    Solo cifras agregadas; un subgrupo con < MIN_SUBGROUP_EVENTS eventos da None en sus métricas.
    La app lo usa en el nivel de confianza (insights.data_quality)."""
    out = {}
    for key, (label, mask_fn) in SUBGROUPS.items():
        try:
            mask = mask_fn(df_test).fillna(False).to_numpy(bool)
        except KeyError:
            continue
        d, p = df_test[mask], preds[mask]
        row = {"label": label, "n_patients": int(d["subject_id"].nunique())}
        for ev in ("N", "R"):
            m, _, s = _ts(d, ev)
            n_ev = int((s == 1).sum())
            row[f"events_{ev}"] = n_ev
            ok = n_ev >= MIN_SUBGROUP_EVENTS
            col = f"p_{ev}_{horizon_months}m"
            row[f"c_index_{ev}"] = c_index(d, p[col], ev) if ok else None
            row[f"calib_slope_{ev}"] = calibration_slope(d, p[col], ev, horizon_months) if ok else None
        out[key] = row
    return out


def subgroup_table(sub: dict) -> pd.DataFrame:
    rows = [{"Subgrupo": v["label"], "Pacientes": v["n_patients"],
             "Eventos N": v["events_N"], "C-index N": v["c_index_N"], "Pendiente calib. N": v["calib_slope_N"],
             "Eventos R": v["events_R"], "C-index R": v["c_index_R"], "Pendiente calib. R": v["calib_slope_R"]}
            for v in sub.values()]
    return pd.DataFrame(rows)
