"""
Paso 2 · Variables por visita (landmarking) y desenlaces desde cada visita.

Cada fila = (paciente, visita de referencia t). Las variables SOLO usan datos con
fecha <= t (si se cuela información futura, el modelo parece perfecto y es falso).

Reglas del mentor (docs/09 §4) que aplicamos aquí:
  - Tiempo cero = la visita t (el momento en que el clínico tiene los datos).
  - Sin la respuesta entre los predictores: no usamos el ítem 12 (define R) ni el
    ítem 5b (define N). Además, una fila solo cuenta para un evento si el paciente
    aún no lo tenía en t, así que el ítem 3 de esas filas es siempre >= 2.
  - Subescalas antes que total: bulbar para N, respiratoria (10-11) para R.

`patient_features` es la MISMA función que usa la app para un paciente nuevo.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from . import config

DPM = config.DAYS_PER_MONTH
SLOPE_WINDOW_DAYS = 183      # pendientes con las visitas de los últimos ~6 meses
FVC_MAX_AGE_DAYS = 120       # una FVC más antigua que esto no se considera "actual"
LAB_MAX_AGE_DAYS = 183       # analíticas: se piden con menos frecuencia que la FVC

# Variables candidatas del modelo (LASSO elige cuáles se quedan).
# Sin combinaciones exactas de otras (harían el Cox singular): no entran el total
# (= suma de subescalas), los ítems 1-2 (bulbar = 1+2+3) ni resp12 (= disnea + ortopnea).
FEATURES = [
    "age", "male", "bulbar_onset", "riluzole", "months_since_onset", "diag_delay_months",
    "dfs", "bulbar", "fine", "gross", "q3", "dyspnea", "orthopnea",
    "slope_total", "slope_bulbar", "slope_resp12",
    "fvc_last", "fvc_slope", "fvc_min", "weight_loss_pct", "weight_slope", "bmi",
    "kings_regions", "old_scale",
]

# ── Variables candidatas adicionales (docs/15) ───────────────────────
# Se calculan siempre en el dataset de landmarks; el `spec` del modelo decide si entran.
BULBAR_ITEMS = ["q1", "q2"]                       # M3: habla y salivación por separado (q3 ya está)
DYNAMIC_FEATURES = ["dysphagia_months", "fvc80_months"]   # M13: "cuánto tiempo lleva así"
LAB_FEATURES = ["bicarbonate", "chloride", "albumin", "creatinine"]   # M10: analíticas
SPLINE_FEATURES = ["fvc_last", "dfs", "age", "months_since_onset"]   # M4: efectos curvos
INTERACTIONS = [("fvc_last", "fvc_slope"), ("bulbar_onset", "q3")]   # M9

DEFAULT_SPEC = {"weights": False, "bulbar_items": False, "splines": False,
                "dynamic": False, "labs": False, "interactions": False,
                "l1_ratio": 0.9}   # mezcla L1/L2 de la selección (M24: 0,9 = casi LASSO)


def feature_set(spec: dict | None = None) -> list[str]:
    """Variables candidatas según las opciones del modelo (`spec`, ver docs/15)."""
    spec = {**DEFAULT_SPEC, **(spec or {})}
    feats = list(FEATURES)
    if spec["bulbar_items"]:
        # Subescala bulbar = q1 + q2 + q3: se sustituye por sus partes (sin colinealidad exacta)
        feats = [f for f in feats if f != "bulbar"]
        feats[feats.index("q3"):feats.index("q3")] = BULBAR_ITEMS
    if spec["dynamic"]:
        feats += DYNAMIC_FEATURES
    if spec["labs"]:
        feats += LAB_FEATURES
    return feats


# Nombres legibles (para la app, el resumen del modelo y el narrador)
FEATURE_LABELS = {
    "age": "Edad",
    "male": "Sexo masculino",
    "bulbar_onset": "Inicio bulbar",
    "riluzole": "Toma riluzol",
    "months_since_onset": "Meses desde el inicio de síntomas",
    "diag_delay_months": "Retraso diagnóstico (meses)",
    "dfs": "Velocidad de progresión (ΔFS, puntos/mes)",
    "total48": "ALSFRS-R total",
    "bulbar": "Subescala bulbar (habla, saliva, deglución)",
    "fine": "Subescala motora fina",
    "gross": "Subescala motora gruesa",
    "q1": "Habla (ítem 1)",
    "q2": "Salivación (ítem 2)",
    "q3": "Deglución (ítem 3)",
    "dyspnea": "Disnea (ítem 10)",
    "orthopnea": "Ortopnea (ítem 11)",
    "resp12": "Disnea + ortopnea (ítems 10-11)",
    "slope_total": "Pendiente del ALSFRS-R (puntos/mes)",
    "slope_bulbar": "Pendiente bulbar (puntos/mes)",
    "slope_resp12": "Pendiente respiratoria (puntos/mes)",
    "fvc_last": "FVC (% del teórico)",
    "fvc_slope": "Pendiente de la FVC (puntos/mes)",
    "fvc_min": "FVC mínima hasta ahora",
    "weight_loss_pct": "Peso perdido (%)",
    "weight_slope": "Pendiente del peso (kg/mes)",
    "bmi": "IMC",
    "kings_regions": "Regiones afectadas (estadio King's)",
    "old_scale": "Escala antigua (sin ítems 10-12 separados)",
    "dysphagia_months": "Meses con dificultad para tragar (ítem 3 < 4)",
    "fvc80_months": "Meses con FVC por debajo del 80 %",
    "bicarbonate": "Bicarbonato en sangre (mmol/L)",
    "chloride": "Cloro en sangre (mmol/L)",
    "albumin": "Albúmina (g/L)",
    "creatinine": "Creatinina (µmol/L, refleja masa muscular)",
    "fvc_missing": "Sin FVC reciente",
    "weight_missing": "Sin peso reciente",
    "lab_missing": "Sin analítica reciente",
}


def feature_label(col: str) -> str:
    """Etiqueta legible también para términos derivados (curvas e interacciones)."""
    if col.endswith("__rcs"):
        return f"{FEATURE_LABELS.get(col[:-5], col[:-5])} (parte curva)"
    if "__x__" in col:
        a, b = col.split("__x__")
        return f"{FEATURE_LABELS.get(a, a)} × {FEATURE_LABELS.get(b, b)}"
    return FEATURE_LABELS.get(col, col)


def base_variable(col: str) -> str:
    """Variable original de un término (la parte curva pertenece a su variable)."""
    return col[:-5] if col.endswith("__rcs") else col


# ── Utilidades ────────────────────────────────────────────────────────
def _slope_per_month(days: np.ndarray, values: np.ndarray) -> float:
    """Pendiente por mínimos cuadrados (unidades/mes). NaN si no hay datos suficientes."""
    ok = ~np.isnan(values)
    d, v = days[ok], values[ok]
    if len(d) < 2 or d.max() - d.min() < 28:
        return np.nan
    return float(np.polyfit(d / DPM, v, 1)[0])


def _last_before(days: np.ndarray, values: np.ndarray, t: float, max_age: float | None = None):
    ok = (days <= t) & ~np.isnan(values)
    if max_age is not None:
        ok &= days >= t - max_age
    return values[ok][-1] if ok.any() else np.nan


def kings_regions(row) -> float:
    """Nº de regiones afectadas según el estadiaje de King's calculado desde la ALSFRS-R
    (Balendra 2014): bulbar (ítems 1-3), miembro superior (4-5), miembro inferior (8)."""
    if pd.isna(row["q1"]):
        return np.nan
    bul = min(row["q1"], row["q2"], row["q3"]) < 4
    upper = min(row["q4"], row["q5"]) < 4
    lower = row["q8"] < 4
    return float(int(bul) + int(upper) + int(lower))   # ojo: sumar np.bool_ hace un OR


# ── Variables de un paciente ──────────────────────────────────────────
def patient_features(visits: pd.DataFrame, fvc: pd.DataFrame, weight: pd.DataFrame,
                     patient: pd.Series | dict, labs: pd.DataFrame | None = None) -> pd.DataFrame:
    """Variables de TODAS las visitas de un paciente (una fila por visita).

    `visits`: filas de `load.load_alsfrs()` de este paciente (ordenadas por día).
    `fvc`, `weight`: filas de este paciente. `patient`: fila de `load.load_patients()`.
    `labs` (opcional): filas de `load.load_labs()` de este paciente.
    Cada fila usa solo datos con día <= su visita.
    """
    p = dict(patient)
    v = visits.sort_values("day").reset_index(drop=True)
    vd = v["day"].to_numpy(float)
    fd, fv = (fvc["day"].to_numpy(float), fvc["fvc_pct"].to_numpy(float)) if len(fvc) else (np.array([]), np.array([]))
    w = weight.dropna(subset=["weight_kg"]) if len(weight) else weight
    wd = w["day"].to_numpy(float) if len(w) else np.array([])
    wv = w["weight_kg"].to_numpy(float) if len(w) else np.array([])
    height = weight["height_cm"].dropna().median() if len(weight) and "height_cm" in weight else np.nan

    onset = p.get("onset_day", np.nan)
    resp12 = (v["r1"] + v["r2"]).to_numpy(float)
    total = v["total48"].to_numpy(float)
    bulbar = v["bulbar"].to_numpy(float)
    q3 = v["q3"].to_numpy(float)
    lab = {}
    if labs is not None and len(labs):
        for name in LAB_FEATURES:
            l = labs[labs["test"] == name].dropna(subset=["value"]).sort_values("day")
            lab[name] = (l["day"].to_numpy(float), l["value"].to_numpy(float))

    def _months_since_first(days, mask, t):
        """Meses desde la primera vez (<= t) que se cumplió `mask`; 0 si nunca."""
        hit = days[(days <= t) & mask]
        return (t - hit.min()) / DPM if len(hit) else 0.0

    rows = []
    for i, t in enumerate(vd):
        win = (vd <= t) & (vd >= t - SLOPE_WINDOW_DAYS)
        months_onset = (t - onset) / DPM if pd.notna(onset) else np.nan
        mo = months_onset if pd.notna(months_onset) and months_onset > 0.5 else np.nan

        # Pendientes: con las visitas recientes; si no hay, desde el inicio de síntomas
        # suponiendo función normal al inicio (la definición clásica de ΔFS).
        s_tot = _slope_per_month(vd[win], total[win])
        s_bul = _slope_per_month(vd[win], bulbar[win])
        s_res = _slope_per_month(vd[win], resp12[win])
        if np.isnan(s_tot) and pd.notna(mo):
            s_tot = -(48 - total[i]) / mo
        if np.isnan(s_bul) and pd.notna(mo):
            s_bul = -(12 - bulbar[i]) / mo
        if np.isnan(s_res) and pd.notna(mo) and not np.isnan(resp12[i]):
            s_res = -(8 - resp12[i]) / mo

        fw = (fd <= t) & (fd >= t - SLOPE_WINDOW_DAYS)
        f_last = _last_before(fd, fv, t, FVC_MAX_AGE_DAYS)
        f_prev = fv[(fd <= t)]
        ww = (wd <= t) & (wd >= t - SLOPE_WINDOW_DAYS)
        w_now = _last_before(wd, wv, t, FVC_MAX_AGE_DAYS)
        w0 = wv[0] if len(wv) and wd[0] <= t else np.nan

        r = v.iloc[i]
        rows.append({
            "subject_id": p.get("subject_id"),
            "day": t,
            "visit_index": i,
            "age": p.get("age", np.nan) + t / 365.25 if pd.notna(p.get("age", np.nan)) else np.nan,
            "male": p.get("male", np.nan),
            "bulbar_onset": p.get("bulbar_onset", np.nan),
            "riluzole": p.get("riluzole", np.nan),
            "months_since_onset": months_onset,
            "diag_delay_months": (p.get("diagnosis_day", np.nan) - onset) / DPM
            if pd.notna(onset) and pd.notna(p.get("diagnosis_day", np.nan)) else np.nan,
            "dfs": (48 - total[i]) / mo if pd.notna(mo) else np.nan,
            "total48": total[i],
            "bulbar": bulbar[i],
            "fine": r["fine"],
            "gross": r["gross"],
            "q1": r["q1"], "q2": r["q2"], "q3": r["q3"],
            "dyspnea": r["dyspnea"],
            "orthopnea": r["r2"],
            "resp12": resp12[i],
            "slope_total": s_tot,
            "slope_bulbar": s_bul,
            "slope_resp12": s_res,
            "fvc_last": f_last,
            "fvc_slope": _slope_per_month(fd[fw], fv[fw]),
            "fvc_min": np.nanmin(f_prev) if len(f_prev) else np.nan,
            "weight_loss_pct": 100 * (w0 - w_now) / w0 if pd.notna(w0) and pd.notna(w_now) else np.nan,
            "weight_slope": _slope_per_month(wd[ww], wv[ww]),
            "bmi": w_now / (height / 100) ** 2 if pd.notna(w_now) and pd.notna(height) else np.nan,
            "kings_regions": kings_regions(r),
            "old_scale": float(not bool(r["revised"])),
            "dysphagia_months": _months_since_first(vd, q3 < 4, t),
            "fvc80_months": _months_since_first(fd, fv < 80, t) if len(fd) else 0.0,
            **{name: _last_before(*lab[name], t, LAB_MAX_AGE_DAYS) if name in lab else np.nan
               for name in LAB_FEATURES},
            # columnas de contexto (no son variables del modelo)
            "has_q5b": bool(r["has_q5b"]),
            "r3": r["r3"],
            "n_visits": i + 1,
            "days_since_prev": t - vd[i - 1] if i > 0 else np.nan,
        })
    return pd.DataFrame(rows)


# ── Desenlaces desde cada visita ──────────────────────────────────────
def _outcome(t, end, e_day, death_comp, death_day):
    """Tiempo (días) y estado desde t para un evento con la muerte como riesgo competitivo.
    estado: 1 = evento, 2 = muerte antes del evento, 0 = censurado."""
    has = e_day.notna() & (e_day > t) & (e_day <= end)
    dc = death_comp & ~has & (death_day > t)
    time = np.where(has, e_day - t, np.where(dc, death_day - t, end - t))
    status = np.where(has, 1, np.where(dc, 2, 0))
    return time, status


def add_outcomes(lm: pd.DataFrame, events: pd.DataFrame,
                 horizon_months: float = config.MAX_FOLLOWUP_MONTHS) -> pd.DataFrame:
    """Añade, para cada visita t, el tiempo y estado de cada evento hasta `horizon_months`.

    - El seguimiento de N y R acaba en la última visita con escala (después no podemos verlos).
    - La muerte cuenta como riesgo competitivo si ocurre dentro de la ventana y hasta 90 días
      después de la última visita (más tarde no sabemos si antes hubo N o R → censura).
    - `time_first` / `status_first`: el PRIMER evento entre N (1), R (2), ambos en la misma
      visita (3) y muerte (4). Sirve para P(R antes que N).
    """
    df = lm.merge(events.drop(columns=[c for c in ["first_day"] if c in events]), on="subject_id", how="left")
    t = df["day"]
    H = horizon_months * DPM
    end = np.minimum(df["last_day"], t + H)
    death = df["death_day"]
    death_comp = death.notna() & (death <= np.minimum(df["last_day"] + 90, t + H))

    df["at_risk_N"] = df["N_day"].isna() | (df["N_day"] > t)
    df["at_risk_R"] = df["R_definable"].astype(bool) & (df["R_day"].isna() | (df["R_day"] > t))
    df["at_risk_first"] = df["at_risk_N"] & df["at_risk_R"]

    df["time_N"], df["status_N"] = _outcome(t, end, df["N_day"], death_comp, death)
    df["time_R"], df["status_R"] = _outcome(t, end, df["R_day"], death_comp, death)

    n = df["N_day"].where(df["N_day"] > t)
    r = df["R_day"].where(df["R_day"] > t)
    f = np.fmin(n, r)
    has = f.notna() & (f <= end)
    dc = death_comp & ~has & (death > t)
    df["time_first"] = np.where(has, f - t, np.where(dc, death - t, end - t))
    df["status_first"] = np.select(
        [has & (n == r), has & (n == f), has & (r == f), dc], [3, 1, 2, 4], default=0)

    for e in ["Nneed", "Rneed"]:
        if f"{e}_day" in df:
            df[f"time_{e}"], df[f"status_{e}"] = _outcome(t, end, df[f"{e}_day"], death_comp, death)
            df[f"at_risk_{e}"] = df[f"{e}_day"].isna() | (df[f"{e}_day"] > t)
    return df


def build_landmark_dataset(alsfrs: pd.DataFrame, fvc: pd.DataFrame, weight: pd.DataFrame,
                           patients: pd.DataFrame, events: pd.DataFrame,
                           labs: pd.DataFrame | None = None) -> pd.DataFrame:
    """Dataset de landmarks: variables de cada visita + desenlaces desde esa visita.

    Los modelos filtran después con `at_risk_*` y `time_* > 0`.
    """
    fvc_g = dict(tuple(fvc.groupby("subject_id")))
    w_g = dict(tuple(weight.groupby("subject_id")))
    pats = patients.set_index("subject_id")
    l_g = dict(tuple(labs.groupby("subject_id"))) if labs is not None and len(labs) else {}
    empty_f, empty_w = fvc.iloc[0:0], weight.iloc[0:0]
    parts = []
    for sid, visits in alsfrs.groupby("subject_id"):
        p = pats.loc[sid].to_dict() if sid in pats.index else {}
        p["subject_id"] = sid
        parts.append(patient_features(visits, fvc_g.get(sid, empty_f), w_g.get(sid, empty_w), p,
                                      l_g.get(sid)))
    lm = pd.concat(parts, ignore_index=True)
    return add_outcomes(lm, events)


def patient_split(df: pd.DataFrame, test_size: float = config.TEST_SIZE,
                  seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide en entrenamiento y prueba POR PACIENTE (nunca por visita)."""
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    tr, te = next(gss.split(df, groups=df["subject_id"]))
    return df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
