"""
Criterios de las guías para plantear la gastrostomía: la «doble llave» (#20, docs/13 · P0-0).

El equipo no tiene que fiarse solo del modelo. Las guías son auditables y se calculan con los
datos de la visita; el modelo aporta la anticipación. La tarjeta de la ficha enseña las dos cosas
juntas y una frase que las cruza.

Umbrales en config.py (GUIDE_*), con su fuente:
- Disfagia: ítem 3 de la ALSFRS-R ≤ 2 (ya cambia la consistencia de la dieta). EFNS 2012, EAN 2024.
- Pérdida de peso ≥ 10 % respecto al primer peso registrado. EFNS 2012.
- IMC < 18,5. EFNS 2012.
- FVC > 50 %: la gastrostomía endoscópica aún es segura. AAN 2009, EFNS 2012, EAN 2024.

Las tres primeras indican plantearla; la cuarta dice si hoy es seguro hacerla.
"""
from __future__ import annotations

from . import config


def _num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if x != x else x


def _fmt(x: float, dec: int = 0) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def check(features: dict, prediction: dict | None = None) -> dict:
    """Las cuatro casillas, si las guías ya lo indican, si hoy es seguro y una frase que cruza guías y modelo.

    `features`: las variables de la visita (predict_from_frames → «features»).
    `prediction`: la salida del modelo («prediction»), para la frase; opcional.
    """
    f = features or {}
    q3, wl, bmi, fvc = _num(f.get("q3")), _num(f.get("weight_loss_pct")), _num(f.get("bmi")), _num(f.get("fvc_last"))
    crit = [
        {"key": "dysphagia", "label": f"Disfagia (ítem 3 ≤ {config.GUIDE_DYSPHAGIA_Q3_MAX})",
         "met": None if q3 is None else q3 <= config.GUIDE_DYSPHAGIA_Q3_MAX,
         "value_text": "sin dato" if q3 is None else f"ítem 3 = {q3:.0f}", "source": "EFNS 2012 · EAN 2024"},
        {"key": "weight_loss", "label": f"Pérdida de peso ≥ {config.GUIDE_WEIGHT_LOSS_PCT} %",
         "met": None if wl is None else wl >= config.GUIDE_WEIGHT_LOSS_PCT,
         "value_text": "sin dato" if wl is None else (f"{_fmt(wl)} % perdido" if wl > 0 else "sin pérdida"),
         "source": "EFNS 2012"},
        {"key": "bmi", "label": f"IMC < {_fmt(config.GUIDE_BMI_MIN, 1)}",
         "met": None if bmi is None else bmi < config.GUIDE_BMI_MIN,
         "value_text": "sin dato" if bmi is None else f"IMC {_fmt(bmi, 1)}", "source": "EFNS 2012"},
        {"key": "fvc_safe", "label": f"FVC > {config.GUIDE_FVC_SAFE} % (aún segura)",
         "met": None if fvc is None else fvc > config.GUIDE_FVC_SAFE,
         "value_text": "sin FVC reciente" if fvc is None else f"FVC {fvc:.0f} %", "source": "AAN 2009 · EAN 2024"},
    ]
    indicated = any(c["met"] is True for c in crit[:3])
    safe_now = crit[3]["met"]
    return {"criteria": crit, "indicated": indicated, "safe_now": safe_now,
            "summary": summary(indicated, safe_now, prediction or {})}


def summary(indicated: bool, safe_now: bool | None, p: dict) -> str:
    """Una frase que cruza las guías con el nivel de alerta del modelo."""
    light = p.get("traffic_light")
    if light == "gris" or p.get("has_n"):
        return "Ya cumple el criterio de sonda: la pregunta ya no es cuándo, sino cómo hacerla con seguridad."
    pn = _num(p.get("p_n_6m"))
    win = _num(p.get("safe_window_months"))
    model_says = light in ("rojo", "amarillo")
    if indicated and light == "rojo":
        s = "Las guías y el modelo coinciden: es momento de plantear la gastrostomía."
    elif indicated:
        s = "Las guías ya lo indican aunque el modelo aún no lo vea urgente: conviene plantearla igualmente."
    elif model_says:
        s = "Las guías aún no lo indican, pero el modelo lo anticipa"
        bits = []
        if pn is not None:
            bits.append(f"{100 * pn:.0f} % de necesitar sonda en 6 meses")
        if win is not None and 0 < win <= config.YELLOW_WINDOW_MONTHS:
            bits.append(f"la ventana segura se cierra en ≈ {win:.0f} meses")
        s += (": " + " y ".join(bits) + "." if bits else ".") + " Es el momento de empezar la conversación."
    else:
        s = "Ni las guías ni el modelo lo indican todavía: seguimiento habitual."
    if (indicated or model_says) and safe_now is False:
        s += " Con la FVC ≤ 50 %, valorad el riesgo del procedimiento (anestesia, vía radiológica)."
    return s
