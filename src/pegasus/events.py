"""
Paso 1b · Detección de eventos.

Para cada paciente, el PRIMER día en que la escala muestra cada evento (o NaN),
y si ya lo tenía en la primera visita. Definiciones confirmadas por el IDIBELL:

  N (nutrición, la "decisión"): ítem 3 <= 1 (se alimenta por sonda) o ítem 5b puntuado.
  R (respiración, la "decisión"): ítem 12 (R_3) <= 3 (usa BiPAP / VNI).

Y, como análisis secundario de "necesidad" (docs/09 §4):
  N_need: pérdida de peso >= 10 % respecto a la primera medición.
  R_need: FVC < 50 % del teórico.

Ojo: el evento real ocurrió en algún momento ENTRE la visita anterior y esta
(censura por intervalo). Usamos la fecha de la visita en que se observa.

Comprobación:  pytest tests/test_events.py  (compara con data/synthetic/_GROUND_TRUTH.csv)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def _first_day(df: pd.DataFrame, mask: pd.Series, index: pd.Index,
               evaluable: pd.Series | None = None) -> pd.Series:
    """Primer día en que se cumple `mask`, por paciente.

    Con `config.EVENT_CONFIRM`, el criterio tiene que cumplirse también en la siguiente
    medición *evaluable* del mismo paciente (o ser la última). Así un valor aislado
    (un «5b» que desaparece, una FVC anómala) no crea un evento falso.
    """
    if not config.EVENT_CONFIRM:
        return df[mask].groupby("subject_id")["day"].min().reindex(index)
    ev_mask = mask.notna() if evaluable is None else evaluable
    sub = df.loc[ev_mask, ["subject_id", "day"]].assign(hit=mask[ev_mask].fillna(False).astype(bool).values)
    sub = sub.sort_values(["subject_id", "day"])
    nxt = sub.groupby("subject_id")["hit"].shift(-1, fill_value=True)
    confirmed = sub["hit"] & nxt.astype(bool)
    return sub[confirmed].groupby("subject_id")["day"].min().reindex(index)


def detect_nutrition_event(alsfrs: pd.DataFrame) -> pd.DataFrame:
    """Evento N. Salida: [subject_id, N_day, N_at_baseline]."""
    first = alsfrs.groupby("subject_id")["day"].min()
    mask = alsfrs["q3"] <= config.N_SWALLOW_MAX
    evaluable = alsfrs["q3"].notna()
    if config.N_USE_Q5B:
        mask |= alsfrs["has_q5b"]
        evaluable |= alsfrs["has_q5b"] | alsfrs["q5a"].notna()
    n_day = _first_day(alsfrs, mask, first.index, evaluable)
    return pd.DataFrame({
        "subject_id": first.index,
        "N_day": n_day.values,
        "N_at_baseline": (n_day == first).values,
    })


def detect_respiratory_event(alsfrs: pd.DataFrame, fvc: pd.DataFrame | None = None,
                             use_fvc: bool = False, definition: str | None = None) -> pd.DataFrame:
    """Evento R. Salida: [subject_id, R_day, R_at_baseline, R_definable].

    `definition` (por defecto `config.R_DEFINITION`):
      "item12"         ítem 12 ≤ 3 (ya usa VNI). Solo definible con la escala revisada.  ← principal
      "item12_or_fvc"  lo primero de: ítem 12 ≤ 3 o FVC < 50 %. Definible con escala
                       revisada o con FVC → incluye pacientes con escala antigua.  ← sensibilidad
      "fvc"            solo FVC < 50 % (equivale a `use_fvc=True`).
    """
    definition = "fvc" if use_fvc else (definition or config.R_DEFINITION)
    first = alsfrs.groupby("subject_id")["day"].min()
    by_item = _first_day(alsfrs, alsfrs["r3"] <= config.R_RESP_INSUF_MAX, first.index,
                         alsfrs["r3"].notna())
    def_item = alsfrs.groupby("subject_id")["revised"].any().reindex(first.index).fillna(False)
    if definition in ("fvc", "item12_or_fvc"):
        if fvc is None:
            raise ValueError(f"La definición '{definition}' necesita la tabla de FVC")
        by_fvc = _first_day(fvc, fvc["fvc_pct"] < config.R_FVC_PCT_MAX, first.index, fvc["fvc_pct"].notna())
        def_fvc = fvc.groupby("subject_id").size().reindex(first.index).fillna(0) > 0
    if definition == "item12":
        r_day, definable = by_item, def_item
    elif definition == "fvc":
        r_day, definable = by_fvc, def_fvc
    elif definition == "item12_or_fvc":
        r_day = np.fmin(by_item.where(def_item), by_fvc.where(def_fvc))
        definable = def_item | def_fvc
    else:
        raise ValueError(f"Definición de R desconocida: {definition}")
    r_day = r_day.where(definable)
    return pd.DataFrame({
        "subject_id": first.index,
        "R_day": r_day.values,
        "R_at_baseline": (r_day <= first).values,
        "R_definable": definable.values.astype(bool),
    })


def detect_need_events(alsfrs: pd.DataFrame, fvc: pd.DataFrame,
                       weight: pd.DataFrame) -> pd.DataFrame:
    """Eventos de "necesidad" (análisis secundario): [subject_id, Nneed_day, Rneed_day]."""
    idx = alsfrs.groupby("subject_id")["day"].min().index
    w = weight.dropna(subset=["weight_kg"]).copy()
    w["w0"] = w.groupby("subject_id")["weight_kg"].transform("first")
    w["loss_pct"] = 100 * (w["w0"] - w["weight_kg"]) / w["w0"]
    n_need = _first_day(w, w["loss_pct"] >= config.WEIGHT_LOSS_PCT, idx, w["loss_pct"].notna())
    r_need = _first_day(fvc, fvc["fvc_pct"] < config.R_FVC_PCT_MAX, idx, fvc["fvc_pct"].notna())
    return pd.DataFrame({"subject_id": idx, "Nneed_day": n_need.values, "Rneed_day": r_need.values})


def build_event_table(alsfrs: pd.DataFrame, fvc: pd.DataFrame,
                      patients: pd.DataFrame, weight: pd.DataFrame | None = None) -> pd.DataFrame:
    """Tabla final, una fila por paciente:

    subject_id, first_day, last_day (última visita con escala), N_day, R_day, death_day,
    N_at_baseline, R_at_baseline, R_definable, first_event, first_event_day
    (+ Nneed_day, Rneed_day si se pasa `weight`).

    first_event ∈ {"N", "R", "both", "D", "none"}.
      - "both": N y R se observan en la misma visita (no sabemos cuál fue antes).
      - "D": muere sin haber tenido ni N ni R observados.
    """
    days = alsfrs.groupby("subject_id")["day"].agg(first_day="min", last_day="max")
    ev = days.reset_index()
    ev = ev.merge(detect_nutrition_event(alsfrs), on="subject_id", how="left")
    ev = ev.merge(detect_respiratory_event(alsfrs, fvc), on="subject_id", how="left")
    ev = ev.merge(patients[["subject_id", "death_day"]], on="subject_id", how="left")
    if weight is not None:
        ev = ev.merge(detect_need_events(alsfrs, fvc, weight), on="subject_id", how="left")

    n, r, d = ev["N_day"], ev["R_day"], ev["death_day"]
    inf = np.inf
    nn, rr, dd = n.fillna(inf), r.fillna(inf), d.fillna(inf)
    first_day = np.minimum(np.minimum(nn, rr), dd)
    first = np.select(
        [np.isinf(first_day), (nn == rr) & (nn == first_day), nn == first_day, rr == first_day],
        ["none", "both", "N", "R"],
        default="D",
    )
    ev["first_event"] = first
    ev["first_event_day"] = np.where(np.isinf(first_day), np.nan, first_day)
    return ev
