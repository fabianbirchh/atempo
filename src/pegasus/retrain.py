"""
Modelo adaptativo: recalibrar y reentrenar con control de calidad
(docs/08_arquitectura.md §3).

Nivel 1 (cada visita) ya lo da el landmarking en `predict.py`.
Aquí están los niveles 2 (recalibración local) y 3 (reentreno).
"""
from __future__ import annotations

from . import config


def collect_training_data(conn) -> "tuple":
    """Une los datos base (PRO-ACT o sintéticos) con las visitas y `outcomes` de la BD.

    ⚠ Solo sirven para reentrenar los pacientes cuyo resultado ya se conoce
    (o que llevan suficiente seguimiento sin evento = censura).
    """
    raise NotImplementedError


def recalibrate(active_model, local_data) -> object:
    """Nivel 2: ajusta la escala de riesgo a lo observado en el hospital
    (p. ej. regresión logística de lo observado sobre el riesgo predicho → pendiente
    e intercepto de calibración). Requiere >= RECALIBRATION_MIN_OUTCOMES resultados."""
    raise NotImplementedError


def train_candidate(train_df) -> tuple[object, dict]:
    """Nivel 3: entrena un modelo nuevo y lo evalúa en datos que no ha visto."""
    raise NotImplementedError


def passes_quality_gate(candidate_metrics: dict, active_metrics: dict) -> tuple[bool, str]:
    """¿Se puede promover? C-index no cae más de PROMOTION_MAX_CINDEX_DROP y Brier no
    sube más de PROMOTION_MAX_BRIER_INCREASE. Devuelve (sí/no, motivo legible)."""
    raise NotImplementedError


def detect_drift(train_df, new_df) -> dict:
    """Compara distribuciones (edad, ΔFS, FVC…) entre entrenamiento y pacientes nuevos
    y avisa si los nuevos se parecen poco."""
    raise NotImplementedError
