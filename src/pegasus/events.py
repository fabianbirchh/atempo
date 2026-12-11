"""
Paso 1b · Detección de eventos  ← PRIMERA TAREA DEL EQUIPO

Para cada paciente, el PRIMER día en que ocurre cada evento (o NaN), y si ya lo
tenía en la primera visita.

Comprobad vuestro resultado con:  pytest tests/test_events.py
(compara con data/synthetic/_GROUND_TRUTH.csv)
"""
from __future__ import annotations

import pandas as pd

from . import config


def detect_nutrition_event(alsfrs: pd.DataFrame) -> pd.DataFrame:
    """Evento N (soporte nutricional).

    Entrada: salida de `load.load_alsfrs()`.
    Salida: DataFrame con columnas [subject_id, N_day, N_at_baseline].

    Regla (config): primera visita con ítem 3 <= N_SWALLOW_MAX
                    o (si N_USE_Q5B) con el ítem 5b puntuado.
    N_at_baseline = True si ya ocurre en la primera visita del paciente.
    Pacientes sin evento: N_day = NaN.
    """
    raise NotImplementedError


def detect_respiratory_event(alsfrs: pd.DataFrame, fvc: pd.DataFrame | None = None,
                             use_fvc: bool = False) -> pd.DataFrame:
    """Evento R (ventilación no invasiva).

    Salida: [subject_id, R_day, R_at_baseline, R_definable].

    Regla principal: primera visita con R_3_Respiratory_Insufficiency <= R_RESP_INSUF_MAX.
    Solo es definible en pacientes con escala revisada (R_definable).
    Alternativa (use_fvc=True): primera FVC < R_FVC_PCT_MAX.
    """
    raise NotImplementedError


def build_event_table(alsfrs: pd.DataFrame, fvc: pd.DataFrame,
                      patients: pd.DataFrame) -> pd.DataFrame:
    """Tabla final, una fila por paciente:

    subject_id, last_day (última observación), N_day, R_day, death_day,
    N_at_baseline, R_at_baseline, R_definable,
    first_event ∈ {"N", "R", "D", "none"}, first_event_day.

    Ojo con los empates N y R en la misma visita: decidid una regla y documentadla.
    """
    raise NotImplementedError
