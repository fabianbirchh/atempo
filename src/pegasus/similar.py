"""
#28 · «Pacientes como este»: explicación por casos, sin el modelo.

«De cada 100 pacientes parecidos (deglución 3, FVC 60-80 %, progresión rápida), 34 necesitaron
sonda en 6 meses.» Es la explicación más intuitiva para el médico: ejemplos, no coeficientes.

Privacidad: NO se guarda ningún paciente. Se agrupan las visitas de entrenamiento en celdas por
4 rasgos clínicos y de cada celda solo se guardan cifras agregadas (nº de pacientes e incidencias
acumuladas). Una celda con menos de MIN_PATIENTS pacientes no se guarda: se usa una más amplia.
Así la tabla se puede guardar con el modelo y enseñar en la app aunque venga de PRO-ACT.

Las incidencias son de Aalen-Johansen (tienen en cuenta la censura y que el fallecimiento compite).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .evaluate import aalen_johansen

DPM = config.DAYS_PER_MONTH
MIN_PATIENTS = 30
HORIZONS = (3, 6, 12)


def _q3(v) -> str | None:
    if pd.isna(v):
        return None
    return "deglución normal (4)" if v >= 4 else "deglución 3" if v >= 3 else "deglución 2"


def _fvc(v) -> str:
    if pd.isna(v):
        return "sin FVC reciente"
    return "FVC < 60 %" if v < 60 else "FVC 60-80 %" if v < 80 else "FVC ≥ 80 %"


def _dfs(v) -> str | None:
    if pd.isna(v):
        return None
    return "progresión lenta" if v < 0.5 else "progresión media" if v < 1.0 else "progresión rápida"


def _onset(v) -> str | None:
    if pd.isna(v):
        return None
    return "inicio bulbar" if v >= 0.5 else "inicio espinal"


# De más a menos importante: al ampliar la celda se quitan por el final
TRAITS = [("q3", _q3), ("fvc_last", _fvc), ("dfs", _dfs), ("bulbar_onset", _onset)]


def _keys(row) -> list[tuple]:
    """Claves de la celda del paciente, de la más concreta a la más amplia."""
    vals = [f(row.get(col)) for col, f in TRAITS]
    out = []
    for k in range(len(TRAITS), 0, -1):
        key = tuple(vals[:k])
        if None not in key:
            out.append(key)
    return out


def build(train: pd.DataFrame) -> dict:
    """Tabla agregada de celdas a partir de los landmarks de entrenamiento."""
    df = train.copy()
    df["_keys"] = [_keys(r) for r in df.to_dict("records")]
    cells: dict[str, dict] = {}
    for depth in range(len(TRAITS), 0, -1):
        df["_k"] = [next((k for k in ks if len(k) == depth), None) for ks in df["_keys"]]
        for key, g in df.dropna(subset=["_k"]).groupby("_k"):
            out = {"key": list(key)}
            ok = True
            for ev in ("N", "R"):
                # Un paciente cuenta una vez por celda: su primera visita en ella
                gg = g[g[f"at_risk_{ev}"].astype(bool) & (g[f"time_{ev}"] > 0)]
                gg = gg.sort_values("visit_index").drop_duplicates("subject_id")
                if len(gg) < MIN_PATIENTS:
                    ok = False
                    break
                t, s = gg[f"time_{ev}"].to_numpy(float), gg[f"status_{ev}"].to_numpy(int)
                out[f"n_{ev}"] = int(len(gg))
                for h in HORIZONS:
                    out[f"p_{ev}_{h}m"] = aalen_johansen(t, s, h * DPM, cause=1)
            if ok:
                cells[" | ".join(key)] = out
    return {"min_patients": MIN_PATIENTS, "traits": [c for c, _ in TRAITS], "cells": cells}


def lookup(table: dict | None, row: pd.DataFrame | dict, horizon: int = 6) -> dict | None:
    """La celda más concreta con datos suficientes para este paciente, con su texto."""
    if not table:
        return None
    r = row.iloc[0].to_dict() if isinstance(row, pd.DataFrame) else dict(row)
    for key in _keys(r):
        cell = table["cells"].get(" | ".join(key))
        if cell:
            n = min(cell["n_N"], cell["n_R"])
            pn, pr = cell[f"p_N_{horizon}m"], cell[f"p_R_{horizon}m"]
            desc = ", ".join(key)
            return {"n": n, "description": desc, "traits_used": len(key),
                    **{k: v for k, v in cell.items() if k.startswith("p_")},
                    "text": (f"De cada 100 pacientes parecidos ({desc}; {n} pacientes en los datos de "
                             f"entrenamiento), {int(round(100 * pn))} necesitaron sonda y "
                             f"{int(round(100 * pr))} cumplieron criterios de VNI en {horizon} meses.")}
    return None
