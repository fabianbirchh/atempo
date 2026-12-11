"""
Paso 3 · Modelos. Ver docs/02_enfoque.md §4.

  BaselineModel     → "a ojo de clínico": solo ΔFS + inicio bulbar.
  LizioAFPM         → ecuación publicada de Lizio et al. 2026 (gastrostomía a 6 meses).
  CauseSpecificCox  → modelo principal: Cox por causa con selección LASSO y riesgos competitivos.

Idea central (riesgos competitivos, lo que pidió el mentor):
  Para cada causa k (N, R, muerte) ajustamos un Cox "por causa": hazard_k(t | x).
  La probabilidad de que ocurra k antes de t (incidencia acumulada) NO es 1 - S_k(t):

      CIF_k(t) = Σ_{u <= t}  S(u-) · ΔH_k(u)      con  S(u) = exp(-Σ_j H_j(u))

  Así, si la muerte llega antes, ya no se cuenta la gastrostomía (1 - Kaplan-Meier
  sobreestimaría el riesgo).
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.utils import concordance_index
from sklearn.model_selection import GroupKFold

from . import config
from .features import FEATURE_LABELS, FEATURES

DPM = config.DAYS_PER_MONTH
GRID_DAYS = np.unique(np.concatenate([np.arange(0, 366, 7.0),
                                      [h * DPM for h in config.HORIZONS_MONTHS]]))

warnings.filterwarnings("ignore", category=RuntimeWarning)
try:  # lifelines avisa mucho con datos casi colineales; no es un error
    from lifelines.exceptions import ApproximationWarning, ConvergenceWarning
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    warnings.filterwarnings("ignore", category=ApproximationWarning)
except ImportError:  # pragma: no cover
    pass


# ── Preprocesado: imputación + recorte de extremos ────────────────────
class Preprocessor:
    """Imputa con la mediana de entrenamiento, añade indicadores de "falta" para
    FVC y peso, y recorta extremos (percentiles 1-99) para estabilizar el Cox."""

    MISSING_FLAGS = {"fvc_missing": "fvc_last", "weight_missing": "weight_loss_pct"}

    def __init__(self, features: list[str]):
        self.features = list(features)

    def fit(self, df: pd.DataFrame) -> "Preprocessor":
        X = df[self.features].astype(float)
        self.lo_, self.hi_ = X.quantile(0.01), X.quantile(0.99)
        self.median_ = X.clip(self.lo_, self.hi_, axis=1).median().fillna(0)
        self.flags_ = [f for f, src in self.MISSING_FLAGS.items()
                       if src in self.features and df[src].isna().mean() > 0.01]
        return self

    @property
    def columns(self) -> list[str]:
        return self.features + self.flags_

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        X = df[self.features].astype(float).clip(self.lo_, self.hi_, axis=1)
        X = X.fillna(self.median_)
        for f in self.flags_:
            X[f] = df[self.MISSING_FLAGS[f]].isna().astype(float).values
        return X


# ── Cox por causa genérico ────────────────────────────────────────────
def _step_eval(times: np.ndarray, values: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Evalúa una función escalonada (continua por la derecha) en `grid`."""
    idx = np.searchsorted(times, grid, side="right") - 1
    out = np.where(idx >= 0, values[np.clip(idx, 0, None)], 0.0)
    return out


class CompetingCox:
    """Un Cox por causa para cada causa de `causes` ({nombre: códigos de estado}).

    `select=True`: LASSO (l1_ratio=1) para elegir variables y después reajuste
    con una penalización L2 pequeña sobre las elegidas (coeficientes estables
    y hazard ratios con IC 95 %). Los errores estándar son robustos por paciente
    (`cluster_col`), porque cada paciente aporta varias visitas.
    """

    def __init__(self, causes: dict[str, list[int]], features: list[str] | None = None,
                 select: bool = True, penalizer: float = 0.02, select_tol: float = 0.02,
                 refit_penalizer: float = 0.01):
        self.causes = causes
        self.features = list(features or FEATURES)
        self.select = select
        self.penalizer = penalizer
        self.select_tol = select_tol
        self.refit_penalizer = refit_penalizer

    def fit(self, df: pd.DataFrame, time_col: str, status_col: str) -> "CompetingCox":
        df = df[df[time_col] > 0].reset_index(drop=True)
        self.prep_ = Preprocessor(self.features).fit(df)
        X = self.prep_.transform(df)
        X = X.loc[:, X.std() > 1e-8]                     # fuera columnas constantes
        self.mean_, self.sd_ = X.mean(), X.std()
        self.models_, self.selected_ = {}, {}
        for cause, codes in self.causes.items():
            data = X.copy()
            data["T"] = df[time_col].values
            data["E"] = df[status_col].isin(codes).astype(int).values
            data["cluster"] = df["subject_id"].values
            cols = list(X.columns)
            if self.select and data["E"].sum() >= 20:
                cols = self._lasso_select(data, cols)
            cph = self._fit_robust(data, cols)
            self.models_[cause], self.selected_[cause] = cph, cols
        return self

    def _lasso_select(self, data: pd.DataFrame, cols: list[str]) -> list[str]:
        # Elastic net casi puro LASSO: el 10 % de L2 evita problemas con variables correlacionadas
        lasso = CoxPHFitter(penalizer=self.penalizer, l1_ratio=0.9)
        lasso.fit(data[cols + ["T", "E"]], "T", "E")
        std_coef = lasso.params_ * data[cols].std()
        keep = [c for c in cols if abs(std_coef[c]) > self.select_tol]
        return keep or [std_coef.abs().idxmax()]

    def _fit_robust(self, data: pd.DataFrame, cols: list[str]) -> CoxPHFitter:
        """Reajuste con errores estándar robustos por paciente. Si no converge (variables
        muy correlacionadas), sube un poco la penalización L2 y lo reintenta."""
        from lifelines.exceptions import ConvergenceError
        pen = self.refit_penalizer if self.select else 0.001
        for _ in range(4):
            try:
                cph = CoxPHFitter(penalizer=pen)
                return cph.fit(data[cols + ["T", "E", "cluster"]], "T", "E",
                               cluster_col="cluster", robust=True)
            except ConvergenceError:
                pen *= 5
        raise RuntimeError(f"El Cox no converge ni con penalización {pen}")

    def cumulative_hazards(self, df: pd.DataFrame, grid: np.ndarray = GRID_DAYS) -> dict:
        X = self.prep_.transform(df)
        out = {}
        for cause, cph in self.models_.items():
            bch = cph.baseline_cumulative_hazard_
            h0 = _step_eval(bch.index.to_numpy(float), bch.iloc[:, 0].to_numpy(float), grid)
            ph = cph.predict_partial_hazard(X[self.selected_[cause]]).to_numpy(float)
            out[cause] = ph[:, None] * h0[None, :]
        return out

    def cif(self, df: pd.DataFrame, grid: np.ndarray = GRID_DAYS) -> dict:
        """Incidencia acumulada de cada causa en `grid` (filas = pacientes)."""
        H = self.cumulative_hazards(df, grid)
        zero = np.zeros((next(iter(H.values())).shape[0], 1))
        dH = {c: np.diff(np.concatenate([zero, h], axis=1), axis=1) for c, h in H.items()}
        d_total = sum(dH.values())
        total = np.cumsum(d_total, axis=1)
        S_prev = np.exp(-np.concatenate([zero, total[:, :-1]], axis=1))
        # En cada paso: P(algún evento) = 1 − exp(−ΔH_total), repartida según ΔH_k / ΔH_total.
        # Así la incidencia acumulada nunca pasa de 1 aunque el riesgo sea muy alto.
        p_any = 1 - np.exp(-d_total)
        share = {c: np.divide(d, d_total, out=np.zeros_like(d), where=d_total > 0) for c, d in dH.items()}
        return {c: np.cumsum(S_prev * p_any * share[c], axis=1) for c in H}

    def contributions(self, row: pd.DataFrame, cause: str) -> pd.Series:
        """β·(x − media): cuánto empuja cada variable el riesgo de ESTE paciente."""
        X = self.prep_.transform(row)
        cols = self.selected_[cause]
        beta = self.models_[cause].params_[cols]
        return (X[cols].iloc[0] - self.mean_[cols]) * beta

    def summary(self) -> pd.DataFrame:
        rows = []
        for cause, cph in self.models_.items():
            s = cph.summary
            for var in self.selected_[cause]:
                rows.append({
                    "evento": cause, "variable": var,
                    "descripcion": FEATURE_LABELS.get(var, var),
                    "coef": s.loc[var, "coef"],
                    "HR": s.loc[var, "exp(coef)"],
                    "HR_IC95_inf": s.loc[var, "exp(coef) lower 95%"],
                    "HR_IC95_sup": s.loc[var, "exp(coef) upper 95%"],
                    "p": s.loc[var, "p"],
                    # HR por 1 desviación estándar: compara variables con unidades distintas
                    "HR_por_DE": float(np.exp(s.loc[var, "coef"] * self.sd_.get(var, np.nan))),
                })
        return pd.DataFrame(rows)


def _horizon_index(months: float) -> int:
    return int(np.searchsorted(GRID_DAYS, months * DPM + 1e-6, side="right") - 1)


# ── Modelo principal ──────────────────────────────────────────────────
class CauseSpecificCox:
    """Modelo principal de PEGasus.

    Tres modelos de riesgos competitivos, todos desde la visita t:
      - nutrición:   causas {N, muerte}           → P(N antes de h)
      - respiración: causas {R, muerte}           → P(R antes de h)
      - primero:     causas {N primero, R primero, muerte} → P(R antes que N)
    """

    name = "Cox por causa + LASSO (dinámico)"

    def __init__(self, features: list[str] | None = None, select: bool = True,
                 penalizer: float = 0.02):
        self.features = list(features or FEATURES)
        self.select = select
        self.penalizer = penalizer

    def _make(self, causes, exclude=()):
        feats = [f for f in self.features if f not in exclude]
        return CompetingCox(causes, feats, select=self.select, penalizer=self.penalizer)

    def fit(self, df: pd.DataFrame) -> "CauseSpecificCox":
        nN = df[df["at_risk_N"]]
        nR = df[df["at_risk_R"]]
        nF = df[df["at_risk_first"]]
        self.n_ = self._make({"N": [1], "D": [2]}).fit(nN, "time_N", "status_N")
        # En el modelo de R no tiene sentido "escala antigua": solo hay R con escala revisada
        self.r_ = self._make({"R": [1], "D": [2]}, exclude={"old_scale"}).fit(nR, "time_R", "status_R")
        self.f_ = self._make({"N": [1, 3], "R": [2, 3], "D": [4]},
                             exclude={"old_scale"}).fit(nF, "time_first", "status_first")
        self.n_train_ = {"rows": len(df), "patients": int(df["subject_id"].nunique())}
        return self

    # Predicción
    def curves(self, df: pd.DataFrame) -> dict[str, np.ndarray]:
        """Curvas de incidencia acumulada (filas = visitas, columnas = GRID_DAYS)."""
        return {"N": self.n_.cif(df)["N"], "R": self.r_.cif(df)["R"]}

    def predict_cumulative_incidence(self, df: pd.DataFrame,
                                     horizons_months=tuple(config.HORIZONS_MONTHS)) -> pd.DataFrame:
        c = self.curves(df)
        out = {}
        for h in horizons_months:
            j = _horizon_index(h)
            out[f"p_N_{h}m"] = c["N"][:, j]
            out[f"p_R_{h}m"] = c["R"][:, j]
        out["p_r_before_n"] = self.p_r_before_n(df).to_numpy()
        return pd.DataFrame(out, index=df.index)

    def p_r_before_n(self, df: pd.DataFrame, horizon_months: float = 12) -> pd.Series:
        """Entre quienes tengan N o R en `horizon_months`, probabilidad de que R llegue primero."""
        c = self.f_.cif(df)
        j = _horizon_index(horizon_months)
        n, r = c["N"][:, j], c["R"][:, j]
        return pd.Series(r / np.clip(n + r, 1e-9, None), index=df.index)

    def top_factors(self, row: pd.DataFrame, k: int = 3, event: str = "N") -> list[dict]:
        """Variables que más empujan el riesgo de ESTE paciente (contribución β·(x − media))."""
        model = self.n_ if event == "N" else self.r_
        contrib = model.contributions(row, event)
        top = contrib.reindex(contrib.abs().sort_values(ascending=False).index)[:k]
        X = row.iloc[0]
        return [{"variable": v, "label": FEATURE_LABELS.get(v, v),
                 "value": None if v not in X or pd.isna(X[v]) else float(X[v]),
                 "effect": float(c), "direction": "+" if c > 0 else "-"}
                for v, c in top.items()]

    def summary(self) -> pd.DataFrame:
        """Variables seleccionadas con HR e IC 95 %, por evento (N y R)."""
        s = pd.concat([self.n_.summary(), self.r_.summary()])
        return s[s["evento"].isin(["N", "R"])].reset_index(drop=True)


class BaselineModel(CauseSpecificCox):
    """Línea base "a ojo de clínico": solo ΔFS + inicio bulbar, sin selección."""

    name = "Línea base (ΔFS + inicio bulbar)"

    def __init__(self):
        super().__init__(features=["dfs", "bulbar_onset"], select=False)

    def p_r_before_n(self, df, horizon_months=12):
        return super().p_r_before_n(df, horizon_months)


class LizioAFPM:
    """Modelo AF-PM de Lizio et al. 2026 (BMJ Neurol Open), tal cual se publicó:

        logit P(gastrostomía en 6 meses) = 3,324 + 0,073·edad − 0,694·bulbar − 0,032·FVC%

    No se reentrena: aplicarlo a PRO-ACT es una validación externa del modelo publicado.
    Solo da P(N a 6 meses).
    """

    name = "Lizio 2026 AF-PM (publicado)"
    INTERCEPT, B_AGE, B_BULBAR, B_FVC = 3.324, 0.073, -0.694, -0.032

    def fit(self, df: pd.DataFrame) -> "LizioAFPM":
        self.fvc_median_ = float(df["fvc_last"].median())
        return self

    def predict_p6(self, df: pd.DataFrame) -> pd.Series:
        fvc = df["fvc_last"].fillna(getattr(self, "fvc_median_", 80.0))
        z = self.INTERCEPT + self.B_AGE * df["age"] + self.B_BULBAR * df["bulbar"] + self.B_FVC * fvc
        return 1 / (1 + np.exp(-z))


# ── Elegir la fuerza de LASSO por validación cruzada POR PACIENTE ─────
def choose_penalizer(df: pd.DataFrame, grid=(0.005, 0.02, 0.05, 0.1), folds: int = 3,
                     seed: int = config.RANDOM_STATE) -> tuple[float, pd.DataFrame]:
    """Prueba varias penalizaciones y se queda con la de mejor C-index medio (N y R a 6 m).
    Devuelve (mejor penalización, tabla de resultados)."""
    rows = []
    gkf = GroupKFold(n_splits=folds)
    for pen in grid:
        scores = []
        for tr, va in gkf.split(df, groups=df["subject_id"]):
            m = CauseSpecificCox(penalizer=pen).fit(df.iloc[tr])
            te = df.iloc[va]
            p = m.predict_cumulative_incidence(te, [6])
            for ev in ["N", "R"]:
                mask = te[f"at_risk_{ev}"] & (te[f"time_{ev}"] > 0)
                scores.append(concordance_index(te.loc[mask, f"time_{ev}"],
                                                -p.loc[mask, f"p_{ev}_6m"],
                                                te.loc[mask, f"status_{ev}"] == 1))
        rows.append({"penalizer": pen, "c_index": float(np.mean(scores)),
                     "n_variables": sum(len(v) for v in m.n_.selected_.values())})
    res = pd.DataFrame(rows)
    return float(res.loc[res["c_index"].idxmax(), "penalizer"]), res
