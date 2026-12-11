"""
Paso 4 · Evaluación. Ver docs/02_enfoque.md §5.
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


def compare_models(results: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Tabla final para la diapositiva: línea base vs. estático vs. dinámico."""
    raise NotImplementedError
