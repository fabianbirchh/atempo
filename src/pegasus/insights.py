"""
Explicabilidad clínica de un pronóstico (docs/13 §2-5, tareas #21-#24).

  r_first_info     (#21) «Si aparece uno de los dos, ¿cuál antes?» y cuándo ocultarlo.
  clinical_factors (#22) factores agrupados (sin duplicados), con dominio, referencia y fuerza.
  what_changed     (#23) qué ha movido el riesgo desde la visita anterior.
  data_quality     (#24) datos que faltan y nivel de confianza.

Todo se calcula con el modelo ya entrenado y la fila de variables de la visita: no se
reentrena nada y no hace falta tener los datos de entrenamiento en la app.
Funciona con el modelo base y con las variantes de docs/15 (columnas `<var>__rcs` de los
efectos curvos, `<a>__x__<b>` de las interacciones y los indicadores `*_missing`).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .features import FEATURE_LABELS

# ── Agrupación de variables ───────────────────────────────────────────
# Variables que dicen lo mismo se muestran como UN factor (sin duplicados, #22).
# grupo → (variable que se enseña, [variables y columnas que suman en el grupo])
GROUPS = {
    "fvc": ("fvc_last", ["fvc_last", "fvc_min", "fvc_missing", "fvc80_months"]),
    "weight": ("weight_loss_pct", ["weight_loss_pct", "weight_missing"]),
    "labs": (None, ["lab_missing"]),
}
_GROUP_OF = {v: g for g, (_, vs) in GROUPS.items() for v in vs}

DOMAIN = {
    # deglución
    "bulbar": "deglución", "q1": "deglución", "q2": "deglución", "q3": "deglución",
    "slope_bulbar": "deglución", "dysphagia_months": "deglución",
    # respiración
    "fvc": "respiración", "fvc_slope": "respiración", "dyspnea": "respiración",
    "orthopnea": "respiración", "slope_resp12": "respiración", "resp12": "respiración",
    "bicarbonate": "respiración", "chloride": "respiración",
    # nutrición
    "weight": "nutrición", "weight_slope": "nutrición", "bmi": "nutrición",
    "albumin": "nutrición", "creatinine": "nutrición",
    # velocidad de la enfermedad
    "dfs": "velocidad", "slope_total": "velocidad", "kings_regions": "velocidad",
    "fine": "velocidad", "gross": "velocidad",
}  # el resto (edad, sexo, inicio, riluzol, meses de evolución…) → "perfil"

GROUP_LABELS = {"fvc": "FVC (% del teórico)", "weight": "Peso perdido (%)",
                "labs": "Analíticas"}

# Variables binarias: no tiene sentido «lo típico: 0,4»
BINARY = {"male", "bulbar_onset", "riluzole", "old_scale"}

# Bandas de «mismo momento de la enfermedad» (meses desde el inicio de síntomas)
MONTH_BANDS = [0, 12, 24, 36, 60, np.inf]

# Una contribución de log(3) (el factor triplica o divide por 3 el riesgo) llena la barra
FULL_BAR = math.log(3)


def base_variable(col: str) -> str:
    """Variable original de una columna del modelo (parte curva o interacción incluidas)."""
    if col.endswith("__rcs"):
        return col[:-5]
    if "__x__" in col:   # la interacción se cuenta en su variable continua (no en la binaria)
        parts = col.split("__x__")
        return next((v for v in parts if v not in BINARY), parts[0])
    return col


def group_of(col: str) -> str:
    b = base_variable(col)
    return _GROUP_OF.get(b, b)


def _display_var(group: str) -> str | None:
    return GROUPS[group][0] if group in GROUPS else group


def _label(group: str) -> str:
    return GROUP_LABELS.get(group) or FEATURE_LABELS.get(group, group)


def _num(x) -> float | None:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if np.isnan(x) else x


def _fmt(v: float | None) -> str:
    if v is None:
        return "sin dato"
    if float(v).is_integer() or abs(v) >= 10:
        s = f"{abs(v):.0f}"
    else:
        s = (f"{abs(v):.2f}" if abs(v) < 1 else f"{abs(v):.1f}").replace(".", ",")
    return ("−" if v < 0 and s.strip("0,") else "") + s


def _fmt_delta(d: float) -> str:
    s = _fmt(abs(d))
    return f"+{s}" if d > 0 else f"−{s}"


# ── #21 · ¿Cuál antes? ────────────────────────────────────────────────
SHOW_R_FIRST_MIN = 0.20   # se oculta si P(N o R en 12 meses) < 20 %

R_FIRST_TEXT = {
    "es": {
        "resp": "Si aparece uno de los dos, probablemente la respiración ({n} de cada 100)",
        "swal": "Si aparece uno de los dos, probablemente la deglución ({n} de cada 100)",
        "both": "Si aparece uno de los dos, cualquiera puede llegar antes (la respiración, {n} de cada 100)",
        "hidden": "Es poco probable que haga falta sonda o VNI en el próximo año ({n} de cada 100)",
    },
    "ca": {
        "resp": "Si n'apareix un dels dos, probablement la respiració ({n} de cada 100)",
        "swal": "Si n'apareix un dels dos, probablement la deglució ({n} de cada 100)",
        "both": "Si n'apareix un dels dos, qualsevol pot arribar abans (la respiració, {n} de cada 100)",
        "hidden": "És poc probable que calgui sonda o VNI l'any vinent ({n} de cada 100)",
    },
}


def r_first_text(p_r_first: float, p_any_12m: float, lang: str = "es") -> str:
    t = R_FIRST_TEXT[lang]
    if p_any_12m < SHOW_R_FIRST_MIN:
        return t["hidden"].format(n=int(round(100 * p_any_12m)))
    n = int(round(100 * p_r_first))
    if n >= 60:
        return t["resp"].format(n=n)
    if n <= 40:
        return t["swal"].format(n=100 - n)
    return t["both"].format(n=n)


def p_any_12m(model, row: pd.DataFrame, p_n12: float, p_r12: float) -> float:
    """P(N o R en 12 meses). Con el modelo de «qué llega primero» es exacta (suma de dos
    incidencias acumuladas que compiten); si no existe, una aproximación prudente."""
    try:
        from .models import _horizon_index
        c = model.f_.cif(row)
        j = _horizon_index(12)
        return float(np.clip(c["N"][0, j] + c["R"][0, j], 0, 1))
    except Exception:  # noqa: BLE001 — modelos sin f_ (p. ej. línea base antigua)
        return float(np.clip(1 - (1 - p_n12) * (1 - p_r12), 0, 1))


def r_first_info(model, row: pd.DataFrame, p: dict) -> dict:
    pa = p_any_12m(model, row, p["p_n_12m"], p["p_r_12m"])
    return {"p_n_or_r_12m": pa,
            "show_r_first": bool(pa >= SHOW_R_FIRST_MIN),
            "r_first_text": r_first_text(p["p_r_before_n"], pa, "es")}


# ── #22 · Factores clínicos ───────────────────────────────────────────
def build_reference(df: pd.DataFrame, features: list[str] | None = None) -> dict:
    """«Paciente típico en el mismo momento»: medianas de entrenamiento por banda de meses
    desde el inicio. Se guarda en el modelo (`model.reference_ = build_reference(train)`).
    Solo cifras agregadas: no contiene ningún paciente."""
    feats = [f for f in (features or FEATURE_LABELS) if f in df.columns and f not in BINARY]
    bands = pd.cut(df["months_since_onset"], MONTH_BANDS, right=False)
    med = df[feats].astype(float).groupby(bands, observed=False).median()
    return {"bands": [float(b) for b in MONTH_BANDS],
            "medians": [{k: (None if pd.isna(v) else float(v)) for k, v in r.items()}
                        for _, r in med.iterrows()],
            "overall": {k: (None if pd.isna(v) else float(v))
                        for k, v in df[feats].astype(float).median().items()}}


def reference_value(model, var: str, months: float | None) -> tuple[float | None, str | None]:
    """(valor típico, texto). Usa `model.reference_` si existe; si no, la mediana de
    entrenamiento que guarda el preprocesador (sin banda de meses)."""
    if var in BINARY or var is None:
        return None, None
    ref = getattr(model, "reference_", None)
    if ref:
        v, where = None, None
        if months is not None:
            i = int(np.searchsorted(ref["bands"], months, side="right") - 1)
            if 0 <= i < len(ref["medians"]):
                v = ref["medians"][i].get(var)
                lo, hi = ref["bands"][i], ref["bands"][i + 1]
                where = (f"a los {int(lo)}-{int(hi)} meses de evolución" if np.isfinite(hi)
                         else f"a partir de {int(lo)} meses de evolución")
        if v is None:
            v, where = ref["overall"].get(var), None
        if v is not None:
            return v, f"lo típico {where}: {_fmt(v)}" if where else f"lo típico: {_fmt(v)}"
    for sub in ("n_", "r_"):
        prep = getattr(getattr(model, sub, None), "prep_", None)
        med = getattr(prep, "median_", None)
        if med is not None and var in med.index:
            v = float(med[var])
            return v, f"lo típico: {_fmt(v)}"
    return None, None


def _contributions(model, row: pd.DataFrame, event: str) -> pd.Series:
    sub = model.n_ if event == "N" else model.r_
    return sub.contributions(row, event)


# Ajustes por la fuente de los datos, no factores del paciente: no se enseñan como «por qué» (M21)
NOT_SHOWN = {"old_scale"}


def grouped_contributions(model, row: pd.DataFrame, event: str) -> pd.Series:
    c = _contributions(model, row, event)
    c = c[[k not in NOT_SHOWN for k in c.index]]
    return c.groupby([group_of(k) for k in c.index]).sum()


def clinical_factors(model, row: pd.DataFrame, event: str, k: int = 3) -> list[dict]:
    """Top-k factores del paciente para `event`, agrupados y con referencia (#22).
    Conserva las claves de `models.top_factors` (variable, label, value, effect, direction)."""
    g = grouped_contributions(model, row, event)
    g = g[g.abs() > 1e-9]
    top = g.reindex(g.abs().sort_values(ascending=False).index)[:k]
    X = row.iloc[0]
    months = _num(X.get("months_since_onset"))
    out = []
    for grp, eff in top.items():
        var = _display_var(grp)
        val = _num(X.get(var)) if var else None
        ref, ref_text = reference_value(model, var, months)
        out.append({
            "variable": var or grp, "group": grp, "label": _label(grp), "value": val,
            "effect": float(eff), "direction": "+" if eff > 0 else "-",
            "domain": DOMAIN.get(grp, "perfil"),
            "reference": ref, "reference_text": ref_text,
            "strength": float(min(1.0, abs(eff) / FULL_BAR)),
        })
    return out


# ── #23 · ¿Qué ha cambiado? ───────────────────────────────────────────
# Avanzan solos con el tiempo: no son «lo que ha cambiado» en la visita
TIME_ONLY = {"age", "months_since_onset", "diag_delay_months"}


def what_changed(model, prev: pd.DataFrame | None, now: pd.DataFrame, k: int = 3,
                 min_effect: float = 0.05) -> list[dict]:
    """Los cambios de variables que más han movido el riesgo (N o R) desde la visita anterior.
    `direction` "+" = el cambio sube el riesgo de `event`."""
    if prev is None or prev.empty:
        return []
    cand = {}
    for ev in ("N", "R"):
        d = grouped_contributions(model, now, ev) - grouped_contributions(model, prev, ev)
        for grp, delta in d.items():
            if abs(delta) >= min_effect and abs(delta) > abs(cand.get(grp, (0, None))[0]):
                cand[grp] = (float(delta), ev)
    a, b = prev.iloc[0], now.iloc[0]
    out = []
    for grp, (delta, ev) in sorted(cand.items(), key=lambda kv: -abs(kv[1][0])):
        if len(out) == k:
            break
        var = _display_var(grp)
        before, after = (_num(a.get(var)), _num(b.get(var))) if var else (None, None)
        if grp in TIME_ONLY or (before is None and "slope" in (var or "")) \
                or (before is not None and after is not None and abs(after - before) < 1e-9):
            continue   # la pendiente solo «aparece» al tener 2 visitas: no es un cambio clínico
        if before is not None and after is not None:
            text = f"{_fmt(before)} → {_fmt(after)} ({_fmt_delta(after - before)})"
        else:
            text = f"{_fmt(before)} → {_fmt(after)}"
        out.append({"variable": var or grp, "label": _label(grp), "before": before, "after": after,
                    "delta_text": text, "event": ev, "direction": "+" if delta > 0 else "-",
                    "effect": delta})
    return out


# ── #24 · Datos que faltan y confianza ────────────────────────────────
MISSING_TEXT = {
    "fvc_last": "Sin FVC reciente (≤ 4 meses): se ha usado un valor típico",
    "weight_loss_pct": "Sin peso: se ha usado un valor típico",
    "slope_total": "Primera visita o visitas muy seguidas: aún no hay pendientes (se usa solo el ΔFS)",
    "labs": "Sin analítica reciente: se ha usado un valor típico",
}
KEY_MISSING = {"fvc_last", "weight_loss_pct"}   # pesan doble en la confianza
OOD_VARS = ["age", "months_since_onset", "dfs", "fvc_last", "bmi", "weight_loss_pct"]


def _model_columns(model) -> set[str]:
    cols = set()
    for sub in ("n_", "r_"):
        for c in getattr(getattr(model, sub, None), "selected_", {}).values():
            cols |= {base_variable(x) for x in c}
    return cols


def data_quality(model, row: pd.DataFrame, metrics: dict | None = None) -> dict:
    X = row.iloc[0]
    used = _model_columns(model)
    missing = []
    for var in ("fvc_last", "weight_loss_pct", "slope_total"):
        if var in X.index and _num(X[var]) is None:
            missing.append({"variable": var, "text": MISSING_TEXT[var]})
    lab_cols = [c for c in ("bicarbonate", "chloride", "albumin", "creatinine") if c in X.index]
    if lab_cols and (used & set(lab_cols) or "lab_missing" in used) \
            and all(_num(X[c]) is None for c in lab_cols):
        missing.append({"variable": "labs", "text": MISSING_TEXT["labs"]})

    # ¿Se parece a los pacientes de entrenamiento? Fuera del percentil 1-99 → poco habitual
    unusual = []
    prep = getattr(getattr(model, "n_", None), "prep_", None)
    if prep is not None and hasattr(prep, "lo_"):
        for var in OOD_VARS:
            v = _num(X.get(var))
            if v is None or var not in prep.lo_.index:
                continue
            if v < prep.lo_[var] or v > prep.hi_[var]:
                unusual.append(f"{FEATURE_LABELS.get(var, var)} poco habitual en los pacientes "
                               f"de entrenamiento ({_fmt(v)})")

    score = sum(2 if m["variable"] in KEY_MISSING else 1 for m in missing) + len(unusual)
    reasons = []
    n_key = sum(m["variable"] in KEY_MISSING for m in missing)
    if n_key:
        reasons.append(f"Falta{'n' if n_key > 1 else ''} {n_key} dato{'s' if n_key > 1 else ''} clave")
    if any(m["variable"] == "slope_total" for m in missing):
        reasons.append("Aún no hay evolución (una sola visita reciente)")
    reasons += unusual

    # Calidad del modelo en el subgrupo del paciente, si la evaluación la trae (#30)
    sub = (metrics or {}).get("subgroups") or {}
    onset = "bulbar" if _num(X.get("bulbar_onset")) == 1 else "espinal"
    c_sub = (sub.get(f"inicio_{onset}") or {}).get("c_index_N")
    if c_sub is not None and c_sub < 0.65:
        score += 1
        reasons.append(f"El modelo acierta menos en pacientes con inicio {onset} (C-index {c_sub:.2f})")

    confidence = "alta" if score == 0 else "media" if score <= 2 else "baja"
    return {"missing": missing, "confidence": confidence, "reasons": reasons, "score": score}
