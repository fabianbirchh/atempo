"""
Ideas nuevas para el modelo (docs/15 · M29-M35): variables candidatas que aún no se habían probado.

Se AÑADEN al dataset de landmarks ya construido (no cambian `features.py` ni la app). Cada fila
(paciente, visita t) usa solo datos con día <= t, como el resto de variables (landmarking).
Si una tabla o columna no existe en los datos, ese grupo se marca como «no disponible» y se salta.

  M29 · VIT  constantes vitales: frecuencia respiratoria y pulso (última en 120 días)
  M30 · SVC  capacidad vital lenta en % del teórico (última en 120 días)
  M31 · ACC  aceleración: pendiente de los últimos ~3 meses menos la pendiente media desde el
             inicio (negativa = está empeorando más rápido que hasta ahora), total y bulbar
  M32 · MAN  manos: escritura (ítem 4) y cortar la comida (ítem 5a). Si no puede comer solo,
             la decisión nutricional puede adelantarse
  M33 · PES  pérdida de peso en los últimos ~3 meses (criterio ESPEN: > 5 % en 3 meses)
  M34 · ESC  El Escorial (certeza diagnóstica: 0 sospechosa … 3 definitiva)
  M35 · AE   antecedente, antes de la visita, de aspiración, atragantamiento o neumonía en la
             tabla de acontecimientos adversos (un solo indicador: por separado son tan raros que
             el recorte de extremos del preprocesado los dejaría a 0)

MiToS no se prueba: sus dominios de deglución y respiración se definen con los mismos ítems que
nuestros eventos (3 y 12), así que metería la respuesta entre los predictores.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, load

DPM = config.DAYS_PER_MONTH
MAX_AGE_DAYS = 120
RECENT_DAYS = 92          # «últimos ~3 meses»

GROUPS = {   # código → (variables, descripción, decisión)
    "VIT": (["resp_rate", "pulse"], "Frecuencia respiratoria y pulso", "M29"),
    "SVC": (["svc_pct"], "Capacidad vital lenta (% del teórico)", "M30"),
    "ACC": (["accel_total", "accel_bulbar"], "Aceleración (pendiente reciente − pendiente media)", "M31"),
    "MAN": (["q4", "q5a"], "Escritura (ítem 4) y cortar la comida (ítem 5a)", "M32"),
    "PES": (["weight_loss_3m_pct"], "Peso perdido en los últimos 3 meses (%)", "M33"),
    "ESC": (["el_escorial"], "El Escorial (0 sospechosa … 3 definitiva)", "M34"),
    "AE": (["ae_aspiration"], "Antecedente de aspiración, atragantamiento o neumonía", "M35"),
}

LABELS = {
    "resp_rate": "Frecuencia respiratoria (rpm)",
    "pulse": "Pulso (lpm)",
    "svc_pct": "Capacidad vital lenta (% del teórico)",
    "accel_total": "Aceleración del ALSFRS-R (puntos/mes)",
    "accel_bulbar": "Aceleración bulbar (puntos/mes)",
    "q4": "Escritura (ítem 4)",
    "q5a": "Cortar la comida (ítem 5a)",
    "weight_loss_3m_pct": "Peso perdido en 3 meses (%)",
    "el_escorial": "El Escorial (certeza diagnóstica)",
    "ae_aspiration": "Antecedente de aspiración, atragantamiento o neumonía",
}

# Signo clínico esperado (+ = más riesgo al subir la variable), para la tabla de coherencia
EXPECTED_SIGN = {
    "N": {"q5a": "-", "weight_loss_3m_pct": "+", "accel_bulbar": "-", "ae_aspiration": "+"},
    "R": {"resp_rate": "+", "svc_pct": "-", "accel_total": "-", "ae_aspiration": "+"},
}

ASPIRATION = re.compile(r"aspirat|chok|pneumon")


def _files(data_dir: Path) -> list[Path]:
    return sorted(p for p in Path(data_dir).rglob("*") if p.suffix.lower() in {".csv", ".txt"})


def _find(data_dir: Path, *keywords: str) -> Path | None:
    for kw in keywords:
        for p in _files(data_dir):
            if kw in re.sub(r"[^a-z]", "", p.stem.lower()):
                return p
    return None


def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    return df.rename(columns={load._col(df, *load.ID_ALIASES): "subject_id"})


def _asof(lm: pd.DataFrame, obs: pd.DataFrame, col: str, max_age: float = MAX_AGE_DAYS) -> pd.Series:
    """Último valor de `col` con día ∈ [t − max_age, t] para cada fila (subject_id, day) de `lm`."""
    obs = obs.dropna(subset=["day", col])[["subject_id", "day", col]].rename(columns={"day": "_obs_day"})
    if obs.empty:
        return pd.Series(np.nan, index=lm.index)
    obs["_obs_day"] = obs["_obs_day"].astype(float)
    left = lm[["subject_id", "day"]].reset_index().sort_values("day")
    left["day"] = left["day"].astype(float)
    m = pd.merge_asof(left, obs.sort_values("_obs_day"), left_on="day", right_on="_obs_day",
                      by="subject_id", direction="backward", tolerance=max_age)
    return m.set_index("index")[col].reindex(lm.index)


# ── Cada grupo ────────────────────────────────────────────────────────
def _vitals(lm, data_dir, out, status):
    p = _find(data_dir, "vital")
    if p is None:
        status["VIT"] = "sin tabla de constantes vitales"
        return
    v = _read(p)
    v["day"] = load._num(v[load._col(v, "Vital_Signs_Delta", "Delta")])
    found = []
    for name, cands, (lo, hi) in [("resp_rate", ("Respiratory_Rate", "Respiration_Rate"), (6, 60)),
                                  ("pulse", ("Pulse", "Heart_Rate"), (30, 200))]:
        c = load._col(v, *cands)
        if c is None:
            continue
        v[name] = load._num(v[c]).where(lambda s: s.between(lo, hi))
        out[name] = _asof(lm, v.groupby(["subject_id", "day"], as_index=False)[name].mean(), name)
        found.append(name)
    status["VIT"] = "ok: " + ", ".join(found) if found else "sin columnas de frecuencia respiratoria ni pulso"


def _svc(lm, data_dir, out, status):
    p = _find(data_dir, "svc", "slowvital")
    if p is None:
        status["SVC"] = "sin tabla de SVC"
        return
    s = _read(p)
    s["day"] = load._num(s[load._col(s, "Slow_vital_Capacity_Delta", "SVC_Delta", "Delta")])
    s["svc_pct"] = load._best(s, r"pct.*normal|percent").where(lambda x: x.between(5, 200))
    out["svc_pct"] = _asof(lm, s.groupby(["subject_id", "day"], as_index=False)["svc_pct"].max(), "svc_pct")
    status["SVC"] = "ok"


def _slope(days: np.ndarray, vals: np.ndarray) -> float:
    ok = ~np.isnan(vals)
    d, y = days[ok], vals[ok]
    if len(d) < 2 or np.ptp(d) < 30:
        return np.nan
    return float(np.polyfit(d / DPM, y, 1)[0])


def _acceleration(lm, out, status):
    acc_t = pd.Series(np.nan, index=lm.index)
    acc_b = pd.Series(np.nan, index=lm.index)
    mo = lm["months_since_onset"].where(lm["months_since_onset"] > 0.5)
    mean_t = -(48 - lm["total48"]) / mo
    mean_b = -(12 - lm["bulbar"]) / mo
    for _, g in lm.groupby("subject_id"):
        d = g["day"].to_numpy(float)
        tt, bb = g["total48"].to_numpy(float), g["bulbar"].to_numpy(float)
        for i, idx in enumerate(g.index):
            w = (d <= d[i]) & (d >= d[i] - RECENT_DAYS)
            acc_t[idx] = _slope(d[w], tt[w])
            acc_b[idx] = _slope(d[w], bb[w])
    out["accel_total"] = acc_t - mean_t
    out["accel_bulbar"] = acc_b - mean_b
    status["ACC"] = "ok"


def _hands(lm, data_dir, out, status):
    a = load.load_alsfrs(data_dir)
    cols = [c for c in ("q4", "q5a") if c in a]
    if not cols:
        status["MAN"] = "sin ítems 4/5a"
        return
    a = a.groupby(["subject_id", "day"], as_index=False)[cols].mean()
    m = lm[["subject_id", "day"]].merge(a, on=["subject_id", "day"], how="left")
    for c in cols:
        out[c] = m[c].to_numpy()
    status["MAN"] = "ok: " + ", ".join(cols)


def _weight3m(lm, data_dir, out, status):
    w = load.load_weight(data_dir).dropna(subset=["weight_kg"])
    if w.empty:
        status["PES"] = "sin peso"
        return
    now = _asof(lm, w, "weight_kg", 45)
    shifted = lm[["subject_id", "day"]].assign(day=lm["day"] - RECENT_DAYS)
    before = _asof(shifted, w, "weight_kg", 60)
    out["weight_loss_3m_pct"] = 100 * (before - now) / before
    status["PES"] = "ok"


ESCORIAL_MAP = [("definite", 3), ("probable", 2), ("possible", 1), ("suspected", 0)]


def _escorial(lm, data_dir, out, status):
    p = _find(data_dir, "escorial")
    if p is None:
        status["ESC"] = "sin tabla de El Escorial"
        return
    e = _read(p)
    c = next((c for c in e.columns if "escorial" in c.lower()), None)
    if c is None:
        status["ESC"] = "tabla sin columna de El Escorial"
        return
    txt = e[c].astype(str).str.lower()
    val = pd.Series(np.nan, index=e.index)
    for word, v in ESCORIAL_MAP:
        val = val.where(val.notna() | ~txt.str.contains(word), v)
    val = val.fillna(load._num(e[c]).where(lambda s: s.between(0, 3)))
    dc = load._col(e, "delta_days", "Delta", "El_Escorial_Delta")
    obs = pd.DataFrame({"subject_id": e["subject_id"], "el_escorial": val,
                        "day": load._num(e[dc]).fillna(0) if dc else 0.0}).dropna(subset=["el_escorial"])
    # solo lo registrado hasta la visita (sin fecha = criterio diagnóstico de entrada, día 0)
    obs = obs.groupby(["subject_id", "day"], as_index=False)["el_escorial"].max()
    obs["el_escorial"] = obs.groupby("subject_id")["el_escorial"].cummax()
    out["el_escorial"] = _asof(lm, obs, "el_escorial", max_age=np.inf)
    status["ESC"] = "ok"


def _adverse(lm, data_dir, out, status):
    p = _find(data_dir, "adverse")
    if p is None:
        status["AE"] = "sin tabla de acontecimientos adversos"
        return
    ae = _read(p)
    terms = (ae.get("Lowest_Level_Term", pd.Series("", index=ae.index)).astype(str) + " | "
             + ae.get("Preferred_Term", pd.Series("", index=ae.index)).astype(str)).str.lower()
    dc = load._col(ae, "Start_Date_Delta", "AE_Start_Delta", "Delta")
    ae["day"] = load._num(ae[dc]) if dc else np.nan
    first = ae.loc[terms.str.contains(ASPIRATION), ["subject_id", "day"]].dropna().groupby("subject_id")["day"].min()
    fd = lm["subject_id"].map(first)
    out["ae_aspiration"] = (fd.notna() & (fd <= lm["day"])).astype(float)
    status["AE"] = "ok"


def add_extra_features(lm: pd.DataFrame, data_dir: Path | str) -> tuple[pd.DataFrame, dict]:
    """Devuelve (lm con las columnas nuevas, estado de cada grupo). Nunca falla por falta de datos."""
    data_dir = Path(data_dir)
    out, status = pd.DataFrame(index=lm.index), {}
    for code, fn in [("VIT", lambda: _vitals(lm, data_dir, out, status)),
                     ("SVC", lambda: _svc(lm, data_dir, out, status)),
                     ("ACC", lambda: _acceleration(lm, out, status)),
                     ("MAN", lambda: _hands(lm, data_dir, out, status)),
                     ("PES", lambda: _weight3m(lm, data_dir, out, status)),
                     ("ESC", lambda: _escorial(lm, data_dir, out, status)),
                     ("AE", lambda: _adverse(lm, data_dir, out, status))]:
        try:
            fn()
        except Exception as e:  # noqa: BLE001 — una tabla rara no debe tumbar el resto
            status[code] = f"error: {type(e).__name__}: {e}"
    lm = lm.drop(columns=[c for c in out.columns if c in lm.columns]).join(out)
    return lm, status


def available(lm: pd.DataFrame, code: str, min_coverage: float = 0.05) -> list[str]:
    """Variables del grupo presentes en al menos `min_coverage` de las visitas."""
    ok = []
    for c in GROUPS[code][0]:
        if c not in lm or lm[c].notna().mean() < min_coverage:
            continue
        x = lm[c].dropna()
        if x.quantile(0.01) < x.quantile(0.99):   # si no, el recorte 1-99 % la deja constante
            ok.append(c)
    return ok
