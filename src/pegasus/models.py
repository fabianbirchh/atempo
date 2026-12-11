"""
Paso 3 · Modelos (de menos a más). Ver docs/02_enfoque.md §4.
"""
from __future__ import annotations

import pandas as pd


class BaselineModel:
    """Línea base "a ojo de clínico": solo ΔFS + inicio bulbar.

    TODO: un Cox (lifelines.CoxPHFitter) por evento con esas 2 variables.
    Es la vara de medir: el modelo principal tiene que superarla.
    """

    def fit(self, df: pd.DataFrame) -> "BaselineModel":
        raise NotImplementedError

    def predict_risk(self, df: pd.DataFrame, horizons_months: list[int]) -> pd.DataFrame:
        """Devuelve P(N <= h) y P(R <= h) por fila."""
        raise NotImplementedError


class CauseSpecificCox:
    """Modelo principal: un Cox por causa (N y R), tratando el otro evento y la muerte como censura.

    TODO:
      - fit: CoxPHFitter para N y otro para R con **LASSO** (penalizer=λ, l1_ratio=1.0) para
        quedarse con pocas variables (8-10). Elegir λ por validación cruzada POR PACIENTE.
      - summary: hazard ratio + IC 95 % de las variables que sobreviven (para la pantalla 🧠 Modelo).
      - predict_cumulative_incidence: a partir de los dos riesgos por causa, la incidencia
        acumulada de cada evento hasta h meses (con eventos que compiten, NO es 1 - S(t) de un
        solo modelo; ver Aalen-Johansen / fórmula de la incidencia acumulada).
      - p_r_before_n: probabilidad de que R llegue antes que N.
      - top_factors: las variables que más empujan el riesgo de ESTE paciente
        (coeficiente × (valor − media)).
    """

    def fit(self, df: pd.DataFrame) -> "CauseSpecificCox":
        raise NotImplementedError

    def predict_cumulative_incidence(self, df: pd.DataFrame, horizons_months: list[int]) -> pd.DataFrame:
        raise NotImplementedError

    def p_r_before_n(self, df: pd.DataFrame) -> pd.Series:
        raise NotImplementedError

    def top_factors(self, row: pd.Series, k: int = 3) -> list[tuple[str, float]]:
        raise NotImplementedError

    def summary(self) -> pd.DataFrame:
        """Variables seleccionadas con hazard ratio, IC 95 % y p-valor, por evento."""
        raise NotImplementedError


# Extra (si da tiempo): modelo de tiempo discreto con gradient boosting.
# Sin instalar nada: sklearn.ensemble.HistGradientBoostingClassifier (multiclase
# {N primero, R primero, D primero, nada} por horizonte). LightGBM necesita `brew install libomp`.
