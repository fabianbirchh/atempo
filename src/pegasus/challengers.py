"""
#37 · Modelos retadores e incertidumbre por paciente.

1. Retadores de aprendizaje automático (scikit-survival), con las MISMAS variables, partición y
   métricas que el modelo principal:
     - Gradient boosting (HistGradientBoosting, «evento antes de 6 m» con pesos IPCW)  → "boosting"
     - Bosque aleatorio de supervivencia (Ishwaran et al. 2008)            → "bosque"
   Por causa (sonda o VNI). Bosque: el fallecimiento cuenta como censura y el riesgo a 6 meses es
   1 − S(6 m) (sobrestima un poco porque ignora el riesgo competitivo). Boosting: quien fallece antes
   de 6 meses sin el evento cuenta como «no» (incidencia acumulada, como el Cox); quien se pierde
   antes de 6 meses sale y los demás se ponderan por 1/G (censura).
   Hiperparámetros: pequeña rejilla elegida en una validación por paciente DENTRO del entrenamiento.

2. Incertidumbre por paciente: B modelos de Cox ajustados en remuestreos bootstrap POR PACIENTE
   del entrenamiento (con su propia selección LASSO, así entra también la incertidumbre de qué
   variables se eligen). Se guardan compactos (coeficientes + riesgo base en la rejilla): solo
   cifras agregadas, ningún paciente. Para un paciente, la banda es el percentil 10-90 de sus
   curvas de riesgo en los B modelos.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import evaluate as E
from . import features as F
from .models import GRID_DAYS, CauseSpecificCox, CompetingCox, Preprocessor, _horizon_index

DPM = 30.4375
WEEK = 7.0
EVENTS = ("N", "R")

GRIDS = {
    # Boosting: clasificador de «evento antes de 6 meses» con pesos IPCW (Vock et al. 2016),
    # HistGradientBoosting (estilo LightGBM/XGBoost: rápido y con datos que faltan nativos)
    "boosting": [dict(learning_rate=0.05, max_leaf_nodes=15, max_iter=600, l2_regularization=1.0),
                 dict(learning_rate=0.05, max_leaf_nodes=31, max_iter=600, l2_regularization=1.0),
                 dict(learning_rate=0.1, max_leaf_nodes=7, max_iter=400, l2_regularization=0.0)],
    "bosque": [dict(n_estimators=200, min_samples_leaf=15, max_features="sqrt"),
               dict(n_estimators=200, min_samples_leaf=50, max_features=0.33)],
}
HORIZON = 6
NAMES = {"boosting": "Gradient boosting (estilo XGBoost, evento a 6 m)", "bosque": "Bosque aleatorio de supervivencia",
         "cox": "Atempo (Cox por causa + LASSO)"}


# ── Retadores ────────────────────────────────────────────────────────
def _xy(df: pd.DataFrame, prep: Preprocessor, ev: str):
    d = df[df[f"at_risk_{ev}"].astype(bool) & (df[f"time_{ev}"] > 0)]
    X = prep.transform(d).to_numpy(np.float32)
    # Tiempos en semanas: muchos menos tiempos únicos → árboles mucho más ligeros, sin perder nada a 3/6/12 m
    t = np.ceil(d[f"time_{ev}"].to_numpy(float) / WEEK) * WEEK
    y = np.array(list(zip(d[f"status_{ev}"].to_numpy() == 1, t)), dtype=[("e", bool), ("t", float)])
    return d, X, y


def _binary(df: pd.DataFrame, ev: str, horizon: float = HORIZON):
    """Etiqueta «evento antes de h» y pesos IPCW; fuera quien se pierde antes de h sin evento."""
    d = df[df[f"at_risk_{ev}"].astype(bool) & (df[f"time_{ev}"] > 0)]
    t, s = d[f"time_{ev}"].to_numpy(float), d[f"status_{ev}"].to_numpy(int)
    h = horizon * DPM
    known = (t >= h) | (s != 0)
    G = E._censoring_km(t, s)
    w = 1.0 / np.clip(G(np.minimum(t, h)), 0.05, None)
    y = ((s == 1) & (t <= h)).astype(int)
    return d[known], y[known], w[known]


def _make(kind: str, params: dict, n_jobs: int = 1, seed: int = 0):
    if kind == "boosting":
        from sklearn.ensemble import HistGradientBoostingClassifier
        return HistGradientBoostingClassifier(early_stopping=True, validation_fraction=0.15,
                                              n_iter_no_change=30, random_state=seed, **params)
    from sksurv.ensemble import RandomSurvivalForest
    return RandomSurvivalForest(n_jobs=n_jobs, random_state=seed, **params)


def _fit_predict(kind: str, params: dict, tr: pd.DataFrame, te: pd.DataFrame, features: list[str],
                 ev: str, n_jobs: int):
    """Ajusta en `tr` y devuelve (filas evaluables de `te`, riesgo, P a 6 m, modelo, columnas)."""
    if kind == "boosting":
        d, y, w = _binary(tr, ev)
        cols = list(features)
        m = _make(kind, params).fit(d[cols].to_numpy(np.float32), y, sample_weight=w)
        dt = te[te[f"at_risk_{ev}"].astype(bool) & (te[f"time_{ev}"] > 0)]
        p = m.predict_proba(te[cols].to_numpy(np.float32))[:, 1]
        return dt, p, p, m, cols
    prep = Preprocessor(features).fit(tr)
    _, X, y = _xy(tr, prep, ev)
    m = _make(kind, params, n_jobs=n_jobs).fit(X, y)
    Xt = prep.transform(te).to_numpy(np.float32)
    return te, m.predict(Xt), _risk_at(m, Xt, HORIZON), m, prep.columns


def _risk_at(model, X: np.ndarray, months: float) -> np.ndarray:
    fns = model.predict_survival_function(X)
    t = months * DPM
    return np.array([1 - fn(min(max(t, fn.domain[0]), fn.domain[1])) for fn in fns])


def _data(path: str):
    from .experiments import _split   # caché por proceso: cada trabajador lee el pickle una vez
    return _split(path)


def tune_task(path: str, features: list[str], kind: str, i: int, ev: str, seed: int = 0) -> dict:
    """Un punto de la rejilla, validado en el 20 % de los pacientes de entrenamiento."""
    t0 = time.time()
    train, _ = _data(path)
    tr, va = F.patient_split(train, test_size=0.2, seed=seed + 1)
    _, risk, _, _, _ = _fit_predict(kind, GRIDS[kind][i], tr, va, features, ev, n_jobs=4)
    return {"kind": kind, "i": i, "event": ev, "c_val": E.c_index(va, pd.Series(risk, index=va.index), ev),
            "seconds": time.time() - t0}


def fit_eval_task(path: str, features: list[str], kind: str, i: int, ev: str, n_jobs: int = 8) -> dict:
    """Ajusta con todo el entrenamiento y devuelve las predicciones en prueba (riesgo y P a 6 m)."""
    t0 = time.time()
    train, test = _data(path)
    _, risk, p6, m, cols = _fit_predict(kind, GRIDS[kind][i], train, test, features, ev, n_jobs)
    out = {"kind": kind, "i": i, "event": ev, "params": GRIDS[kind][i],
           "risk": risk, "p6": p6, "seconds": time.time() - t0}
    if kind == "boosting":   # importancia por permutación (agregada) en una muestra de prueba
        from sklearn.inspection import permutation_importance
        d, y, w = _binary(test, ev)
        d = d.sample(min(len(d), 4000), random_state=0)
        y = ((d[f"status_{ev}"] == 1) & (d[f"time_{ev}"] <= HORIZON * DPM)).astype(int).to_numpy()
        imp = permutation_importance(m, d[cols].to_numpy(np.float32), y, scoring="roc_auc", n_repeats=3,
                                     random_state=0)
        out["importance"] = dict(zip(cols, np.round(imp.importances_mean, 4)))
    return out


# ── Incertidumbre por paciente: Cox bootstrap compacto ──────────────
class CompactCompetingCox(CompetingCox):
    """CompetingCox reducido a lo necesario para predecir: preprocesador, variables elegidas,
    coeficientes, medias de centrado y riesgo base acumulado en GRID_DAYS. Sin datos de pacientes."""

    @classmethod
    def from_model(cls, m: CompetingCox) -> "CompactCompetingCox":
        c = cls.__new__(cls)
        c.prep_, c.selected_, c.causes = m.prep_, dict(m.selected_), m.causes
        c.compact_ = {}
        from .models import _step_eval
        for cause, cph in m.models_.items():
            bch = cph.baseline_cumulative_hazard_
            cols = m.selected_[cause]
            c.compact_[cause] = (cols, cph.params_[cols].to_numpy(float),
                                 np.asarray(cph._norm_mean[cols], float),
                                 _step_eval(bch.index.to_numpy(float), bch.iloc[:, 0].to_numpy(float), GRID_DAYS))
        return c

    def cumulative_hazards(self, df: pd.DataFrame, grid: np.ndarray = GRID_DAYS) -> dict:
        X = self.prep_.transform(df)
        out = {}
        for cause, (cols, beta, mu, h0) in self.compact_.items():
            ph = np.exp((X[cols].to_numpy(float) - mu) @ beta) if cols else np.ones(len(X))
            out[cause] = ph[:, None] * h0[None, :]
        return out


def cox_full_task(path: str, spec: dict, penalizer: float) -> dict:
    """El Cox principal en todo el entrenamiento, para comparar por pares en la misma prueba."""
    t0 = time.time()
    train, test = _data(path)
    m = CauseSpecificCox(penalizer=penalizer, spec=spec).fit(train)
    p = m.predict_cumulative_incidence(test, [6])
    return {"kind": "cox", "N": p["p_N_6m"].to_numpy(), "R": p["p_R_6m"].to_numpy(), "seconds": time.time() - t0}


def boot_cox_task(path: str, spec: dict, penalizer: float, seed: int) -> dict:
    """Un modelo de Cox en un remuestreo bootstrap por paciente (ids duplicados → clústeres distintos)."""
    train, _ = _data(path)
    rng = np.random.default_rng(seed)
    ids = train["subject_id"].unique()
    pick = rng.choice(ids, size=len(ids), replace=True)
    g = dict(tuple(train.groupby("subject_id")))
    parts = []
    for k, sid in enumerate(pick):
        p = g[sid].copy()
        p["subject_id"] = k
        parts.append(p)
    b = pd.concat(parts, ignore_index=True)
    m = CauseSpecificCox(penalizer=penalizer, spec=spec)
    m.n_ = m._make({"N": [1], "D": [2]}).fit(b[b["at_risk_N"]], "time_N", "status_N")
    m.r_ = m._make({"R": [1], "D": [2]}, exclude={"old_scale"}).fit(b[b["at_risk_R"]], "time_R", "status_R")
    return {"seed": seed, "N": CompactCompetingCox.from_model(m.n_), "R": CompactCompetingCox.from_model(m.r_),
            "selected": {"N": m.n_.selected_["N"], "R": m.r_.selected_["R"]}}


def ensemble_curves(ensemble: list[dict], df: pd.DataFrame) -> dict[str, np.ndarray]:
    """Curvas de incidencia acumulada de cada modelo: {"N": (B, filas, rejilla), "R": …}."""
    return {ev: np.stack([b[ev].cif(df)[ev] for b in ensemble]) for ev in EVENTS}


def uncertainty_band(ensemble: list[dict] | None, row: pd.DataFrame, lo: float = 10, hi: float = 90) -> dict | None:
    """Banda por paciente (percentiles lo-hi de los modelos bootstrap) en la rejilla y a 3/6/12 m."""
    if not ensemble:
        return None
    c = ensemble_curves(ensemble, row.iloc[[0]])
    out = {"months": (GRID_DAYS / DPM).tolist(), "B": len(ensemble)}
    for ev in EVENTS:
        a = c[ev][:, 0, :]
        out[ev] = {"lo": np.percentile(a, lo, axis=0).tolist(), "hi": np.percentile(a, hi, axis=0).tolist()}
        for h in (3, 6, 12):
            j = _horizon_index(h)
            out[ev][f"{h}m"] = (float(np.percentile(a[:, j], lo)), float(np.percentile(a[:, j], hi)))
    return out
