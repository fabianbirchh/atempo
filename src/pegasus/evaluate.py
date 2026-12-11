"""
Paso 4 · Evaluación con métricas clínicas (NO accuracy). Ver docs/02_enfoque.md §5
y docs/08_arquitectura.md §4: discriminación, calibración, utilidad clínica y umbral.
"""
from __future__ import annotations

import pandas as pd


def c_index(df_test: pd.DataFrame, risk: pd.Series, event: str) -> float:
    """C-index (lifelines.utils.concordance_index). Ojo: lifelines espera que un valor
    mayor signifique MÁS supervivencia → pasad -risk."""
    raise NotImplementedError


def auc_at_horizon(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int) -> float:
    """AUC dependiente del tiempo (sksurv.metrics.cumulative_dynamic_auc)."""
    raise NotImplementedError


def calibration_table(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                      bins: int = 10) -> pd.DataFrame:
    """Por deciles de riesgo predicho: riesgo medio predicho vs. observado (Kaplan-Meier o
    Aalen-Johansen en cada grupo). Para el gráfico de calibración."""
    raise NotImplementedError


def calibration_slope(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int) -> float:
    """Pendiente de calibración (ideal = 1). < 1: el modelo es demasiado extremo."""
    raise NotImplementedError


def brier_at_horizon(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int) -> float:
    """Brier con censura (sksurv.metrics.brier_score). Menor es mejor."""
    raise NotImplementedError


def decision_curve(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                   thresholds=None) -> pd.DataFrame:
    """Curva de decisión: beneficio neto del modelo vs. "tratar a todos" y "a nadie"
    para cada umbral. Es lo que convence a un clínico de que el modelo es útil."""
    raise NotImplementedError


def threshold_metrics(df_test: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                      threshold: float) -> dict:
    """Sensibilidad, especificidad, VPP y VPN en un umbral (para el semáforo)."""
    raise NotImplementedError


def choose_threshold(df_val: pd.DataFrame, p: pd.Series, event: str, horizon_months: int,
                     target_sensitivity: float) -> float:
    """Umbral más alto que consigue al menos `target_sensitivity` (priorizamos no dejar
    escapar a quien necesitaba adelantar la PEG). Elegirlo en validación, no en test."""
    raise NotImplementedError


def compare_models(results: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Tabla final para la diapositiva: línea base vs. estático vs. dinámico."""
    raise NotImplementedError
