"""
Paso 2 · Variables por visita (landmarking)

Cada fila = (paciente, visita de referencia t). Solo puede usar información con
fecha <= t. ⚠ Si se cuela información futura, el modelo parece perfecto y es falso.
"""
from __future__ import annotations

import pandas as pd

from . import config


def build_landmark_dataset(alsfrs: pd.DataFrame, fvc: pd.DataFrame, weight: pd.DataFrame,
                           patients: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Construye el dataset de landmarks.

    Por cada visita t de cada paciente (excluyendo las visitas en las que ya tiene el evento):

    Variables (X), ver docs/02_enfoque.md §3:
      - total y subtotales por dominio (bulbar 1-3, fino 4-6, grueso 7-9, resp 10-12)
      - ítems 1, 2, 3, 10, 11, 12
      - ΔFS = (48 - total) / meses desde el inicio
      - pendientes del total, bulbar y respiratorio en las últimas visitas (p. ej. últimos 6 meses)
      - FVC % más reciente (<= t), su pendiente, el mínimo hasta t
      - % de peso perdido desde la primera medición, kg/mes, IMC
      - edad, sexo, inicio bulbar, meses desde el inicio, retraso diagnóstico, riluzol
      - nº de visitas hasta t, días desde la visita anterior

    Objetivo (y), medido desde t y truncado a MAX_FOLLOWUP_MONTHS:
      - time_N, event_N (1 si N ocurre antes de fin de seguimiento, 0 censura)
      - time_R, event_R
      - first_event_within_h para cada h en HORIZONS_MONTHS (para el modelo discreto)
    """
    raise NotImplementedError


def patient_split(df: pd.DataFrame, test_size: float = config.TEST_SIZE,
                  seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide en entrenamiento y prueba POR PACIENTE (nunca por visita).

    TODO: GroupShuffleSplit de scikit-learn con groups = subject_id.
    """
    raise NotImplementedError
