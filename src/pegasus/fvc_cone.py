"""
#34 · Cono de la FVC: hacia dónde va la FVC de ESTE paciente y cuándo cruzará el 50 %.

Modelo lineal por paciente con Bayes empírico (modelo de crecimiento con efectos aleatorios,
la forma clásica de describir el declive de la FVC en ELA):

    FVC_ij = a_i + b_i · (meses desde hoy) + ε,   ε ~ N(0, σ²)
    b_i ~ N(β0 + β1·ΔFS_i + β2·inicio_bulbar_i, τ²)        (lo que hacen pacientes como él)
    a_i ~ N(última FVC, 20²)                                  (prior débil)

Con pocas medidas, el paciente se parece a la población; con muchas, manda su propia pendiente.
La posterior es normal y cerrada (2 parámetros), así que el cono sale al instante:
  - cono 10-90 % de la FVC "real" (sin el ruido de la medida) a 0-12 meses;
  - P(FVC < 50 %) a 3, 6 y 12 meses y el mes en que la mediana cruza el 50 %.

Solo se guardan cifras de la población (β, τ, σ): ningún paciente. Se valida en prueba
(cobertura del intervalo, error frente a "última FVC" y frente a la pendiente propia).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import config

DPM = config.DAYS_PER_MONTH
FVC_SAFE = 50.0
Z80 = norm.ppf(0.9)
PRIOR_SD_A = 20.0
MONTHS = np.arange(0, 12.5, 0.5)


def _ols(t: np.ndarray, y: np.ndarray):
    X = np.column_stack([np.ones_like(t), t])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    dof = len(y) - 2
    s2 = float(res @ res / dof) if dof > 0 else np.nan
    cov = s2 * np.linalg.inv(X.T @ X) if dof > 0 else None
    return beta, s2, cov


def fit_prior(fvc: pd.DataFrame, patients: pd.DataFrame | None = None, lm: pd.DataFrame | None = None) -> dict:
    """Prior de la población con los pacientes de ENTRENAMIENTO.
    fvc: subject_id, day, fvc_pct · lm: landmarks (para ΔFS e inicio bulbar en la primera visita)."""
    rows = []
    for sid, g in fvc.dropna(subset=["fvc_pct"]).groupby("subject_id"):
        g = g.sort_values("day")
        t = (g["day"].to_numpy(float) - g["day"].iloc[0]) / DPM
        if len(g) < 3 or t[-1] < 3:
            continue
        beta, s2, cov = _ols(t, g["fvc_pct"].to_numpy(float))
        rows.append({"subject_id": sid, "b": beta[1], "var_b": cov[1, 1], "s2": s2, "n": len(g)})
    d = pd.DataFrame(rows)
    if lm is not None:
        base = lm.sort_values("day").groupby("subject_id")[["dfs", "bulbar_onset"]].first()
        d = d.join(base, on="subject_id")
    else:
        d["dfs"], d["bulbar_onset"] = np.nan, 0.0
    d["dfs"] = d["dfs"].fillna(d["dfs"].median() if d["dfs"].notna().any() else 0.8)
    d["bulbar_onset"] = d["bulbar_onset"].fillna(0.0)
    d = d.dropna(subset=["b"])
    # Pendiente de la población según ΔFS e inicio (mínimos cuadrados ponderados por precisión)
    X = np.column_stack([np.ones(len(d)), d["dfs"].clip(0, 3), d["bulbar_onset"]])
    w = 1 / (d["var_b"].to_numpy() + d["b"].var() * 0.1)
    W = np.sqrt(w)[:, None]
    coef, *_ = np.linalg.lstsq(X * W, d["b"].to_numpy() * W[:, 0], rcond=None)
    resid = d["b"].to_numpy() - X @ coef
    tau2 = max(float(np.var(resid) - np.median(d["var_b"])), 0.05)   # método de momentos
    sigma2 = float(np.average(d["s2"], weights=d["n"] - 2))
    return {"coef": coef.tolist(), "tau": float(np.sqrt(tau2)), "sigma": float(np.sqrt(sigma2)),
            "n_patients": int(len(d)), "dfs_median": float(d["dfs"].median())}


def posterior(prior: dict, days: np.ndarray, values: np.ndarray, t_now: float, dfs: float | None,
              bulbar_onset: float | None):
    """Posterior normal de (a = FVC real hoy, b = pendiente en puntos/mes)."""
    ok = ~np.isnan(values)
    t = (days[ok] - t_now) / DPM
    y = values[ok]
    if len(y) == 0:
        return None
    dfs = prior["dfs_median"] if dfs is None or pd.isna(dfs) else float(np.clip(dfs, 0, 3))
    bo = 0.0 if bulbar_onset is None or pd.isna(bulbar_onset) else float(bulbar_onset)
    c = prior["coef"]
    m0 = np.array([y[-1], c[0] + c[1] * dfs + c[2] * bo])
    P0 = np.diag([1 / PRIOR_SD_A ** 2, 1 / prior["tau"] ** 2])
    X = np.column_stack([np.ones_like(t), t])
    s2 = prior["sigma"] ** 2
    Pn = P0 + X.T @ X / s2
    Sn = np.linalg.inv(Pn)
    mn = Sn @ (P0 @ m0 + X.T @ y / s2)
    return mn, Sn


def project(prior: dict | None, fvc: pd.DataFrame, t_now: float, dfs=None, bulbar_onset=None,
            months: np.ndarray = MONTHS) -> dict | None:
    """Cono de la FVC desde `t_now` (día) con las medidas hasta ese día."""
    if not prior or fvc is None or len(fvc) == 0:
        return None
    f = fvc[fvc["day"] <= t_now].dropna(subset=["fvc_pct"])
    if len(f) == 0:
        return None
    post = posterior(prior, f["day"].to_numpy(float), f["fvc_pct"].to_numpy(float), t_now, dfs, bulbar_onset)
    if post is None:
        return None
    (a, b), S = post
    mean = a + b * months
    sd = np.sqrt(S[0, 0] + months ** 2 * S[1, 1] + 2 * months * S[0, 1])
    p_below = norm.cdf((FVC_SAFE - mean) / sd)
    cross = None
    if a > FVC_SAFE and b < 0:
        cross = float((FVC_SAFE - a) / b)
    elif a <= FVC_SAFE:
        cross = 0.0
    j = {h: int(np.argmin(np.abs(months - h))) for h in (3, 6, 12)}
    days_since = (t_now - f["day"].iloc[-1])
    return {"months": months.tolist(), "mean": mean.tolist(),
            "lo": (mean - Z80 * sd).tolist(), "hi": (mean + Z80 * sd).tolist(),
            "fvc_now": float(a), "slope": float(b), "slope_sd": float(np.sqrt(S[1, 1])),
            "p_below_50": {h: float(p_below[k]) for h, k in j.items()},
            "cross_50_months": cross, "n_measures": int(len(f)), "days_since_last": float(days_since),
            "text": _text(a, b, cross, p_below[j[6]], len(f))}


def _text(a, b, cross, p6, n) -> str:
    base = (f"FVC estimada hoy {a:.0f} %, bajando {abs(b):.1f} puntos al mes" if b < 0
            else f"FVC estimada hoy {a:.0f} %, estable")
    if cross == 0.0:
        tail = "; ya está por debajo del 50 %."
    elif cross is not None and cross <= 24:
        tail = (f"; al ritmo actual cruzaría el 50 % en unos {cross:.0f} meses "
                f"(probabilidad de estar por debajo a 6 meses: {p6:.0%}).")
    else:
        tail = "; no se espera que cruce el 50 % en los próximos 2 años."
    extra = " Con pocas medidas, el cono se apoya en lo que hacen pacientes parecidos." if n < 3 else ""
    return base + tail + extra


# ── Validación en prueba ─────────────────────────────────────────────
def validate(prior: dict, fvc_test: pd.DataFrame, lm_test: pd.DataFrame, horizon: float = 6,
             tol_days: float = 45, max_rows: int = 4000, seed: int = 0) -> dict:
    """En visitas de prueba con una FVC medida ~`horizon` meses después: cobertura del intervalo
    80 % (de la medida: incluye σ), error absoluto frente a la última FVC y a la pendiente propia,
    y capacidad de anticipar FVC < 50 % (AUC)."""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(seed)
    g = dict(tuple(fvc_test.dropna(subset=["fvc_pct"]).groupby("subject_id")))
    L = lm_test.sample(min(len(lm_test), max_rows * 3), random_state=seed)
    rows = []
    for r in L.itertuples():
        f = g.get(r.subject_id)
        if f is None:
            continue
        past = f[f["day"] <= r.day]
        fut = f[(f["day"] - r.day - horizon * DPM).abs() <= tol_days]
        if len(past) == 0 or len(fut) == 0 or past["fvc_pct"].iloc[-1] < FVC_SAFE:
            continue
        y = float(fut["fvc_pct"].iloc[0])
        h = (fut["day"].iloc[0] - r.day) / DPM
        (a, b), S = posterior(prior, past["day"].to_numpy(float), past["fvc_pct"].to_numpy(float), r.day,
                              getattr(r, "dfs", None), getattr(r, "bulbar_onset", None))
        m = a + b * h
        sd_obs = np.sqrt(S[0, 0] + h ** 2 * S[1, 1] + 2 * h * S[0, 1] + prior["sigma"] ** 2)
        last = float(past["fvc_pct"].iloc[-1])
        own = np.nan
        if len(past) >= 2 and (past["day"].iloc[-1] - past["day"].iloc[0]) > 60:
            bo, _, _ = _ols((past["day"].to_numpy(float) - r.day) / DPM, past["fvc_pct"].to_numpy(float))
            own = bo[0] + bo[1] * h
        rows.append({"y": y, "cone": m, "last": last, "own": own, "inside": abs(y - m) <= Z80 * sd_obs,
                     "p_below": float(norm.cdf((FVC_SAFE - m) / sd_obs)), "below": y < FVC_SAFE,
                     "n_past": len(past)})
        if len(rows) >= max_rows:
            break
    d = pd.DataFrame(rows)
    own = d.dropna(subset=["own"])
    return {
        "visitas": int(len(d)), "horizonte_meses": horizon,
        "cobertura_80": float(d["inside"].mean()),
        "error_cono": float((d["y"] - d["cone"]).abs().median()),
        "error_ultima_fvc": float((d["y"] - d["last"]).abs().median()),
        "error_pendiente_propia": float((own["y"] - own["own"]).abs().median()) if len(own) else np.nan,
        "error_cono_mismas_visitas": float((own["y"] - own["cone"]).abs().median()) if len(own) else np.nan,
        "cruzan_50_%": float(100 * d["below"].mean()),
        "auc_cruce_50": float(roc_auc_score(d["below"], d["p_below"])) if d["below"].nunique() == 2 else np.nan,
        "cobertura_con_1_medida": float(d.loc[d["n_past"] == 1, "inside"].mean()) if (d["n_past"] == 1).any() else np.nan,
    }
