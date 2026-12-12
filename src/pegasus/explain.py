"""
Explicación: salida estructurada (JSON) + textos con PLANTILLAS (sin LLM).

Es el plan B del narrador y, a la vez, lo único que recibe el LLM.
Principios (docs/05_etica.md): para paciente y familia, sin porcentajes ni
pronóstico de supervivencia, orientado a la conversación con el equipo médico.
"""
from __future__ import annotations

import numpy as np

from . import insights

LIGHT_TEXT = {
    "es": {"rojo": "rojo", "amarillo": "amarillo", "verde": "verde", "gris": "no aplica"},
    "ca": {"rojo": "vermell", "amarillo": "groc", "verde": "verd", "gris": "no aplica"},
}


MESSAGES = {
    "es": {
        "tube": "Ya se alimenta por sonda (ítem 3 ≤ 1 o ítem 5b): el modelo de gastrostomía no aplica.",
        "niv_act": "Ya usa VNI. Si la gastrostomía está indicada, conviene no retrasarla: la función respiratoria seguirá bajando.",
        "niv_ok": "Ya usa VNI. Riesgo nutricional bajo a corto plazo: seguimiento habitual de la deglución y el peso.",
        "red_resp_first": "La respiración probablemente se deteriorará antes que la deglución: valorar adelantar la gastrostomía mientras la función respiratoria lo permita.",
        "red": "Riesgo alto de necesitar soporte nutricional en los próximos meses: es buen momento para plantear la gastrostomía.",
        "yellow": "Riesgo en aumento: abrir la conversación sobre la gastrostomía y revisar en ≤ 3 meses.",
        "yellow_resp_first": "La deglución aún aguanta, pero la respiración probablemente fallará antes y la ventana segura se cierra dentro del año: plantear la gastrostomía con antelación.",
        "green": "Riesgo bajo a corto plazo: seguimiento habitual.",
    },
    "ca": {
        "tube": "Ja s'alimenta per sonda (ítem 3 ≤ 1 o ítem 5b): el model de gastrostomia no s'aplica.",
        "niv_act": "Ja fa servir VNI. Si la gastrostomia està indicada, convé no endarrerir-la: la funció respiratòria continuarà baixant.",
        "niv_ok": "Ja fa servir VNI. Risc nutricional baix a curt termini: seguiment habitual de la deglució i el pes.",
        "red_resp_first": "La respiració probablement empitjorarà abans que la deglució: valorar avançar la gastrostomia mentre la funció respiratòria ho permeti.",
        "red": "Risc alt de necessitar suport nutricional en els propers mesos: és un bon moment per plantejar la gastrostomia.",
        "yellow": "Risc en augment: obrir la conversa sobre la gastrostomia i revisar en ≤ 3 mesos.",
        "yellow_resp_first": "La deglució encara aguanta, però la respiració probablement fallarà abans i la finestra segura es tanca dins de l'any: plantejar la gastrostomia amb antelació.",
        "green": "Risc baix a curt termini: seguiment habitual.",
    },
}

# Variables binarias: cómo nombrarlas según su valor
BINARY_LABELS = {
    "bulbar_onset": {1: {"es": "Inicio bulbar", "ca": "Inici bulbar"}, 0: {"es": "Inicio espinal", "ca": "Inici espinal"}},
    "male": {1: {"es": "Sexo masculino", "ca": "Sexe masculí"}, 0: {"es": "Sexo femenino", "ca": "Sexe femení"}},
    "riluzole": {1: {"es": "Toma riluzol", "ca": "Pren riluzole"}, 0: {"es": "No toma riluzol", "ca": "No pren riluzole"}},
}


def factor_text(tf: dict, lang: str = "es") -> str:
    """"Subescala bulbar = 7" o "Inicio espinal" para una variable del top de factores."""
    v = tf.get("value")
    if tf["variable"] in BINARY_LABELS and v is not None:
        return BINARY_LABELS[tf["variable"]][int(round(v))][lang]
    if v is None:
        return tf["label"]
    txt = f"{tf['label']} = {insights._fmt(v)}"
    if tf.get("reference_text"):
        ref = tf["reference_text"]
        if lang == "ca":
            ref = ref.replace("lo típico", "el típic").replace("a los", "als").replace(
                "a partir de", "a partir de").replace("meses de evolución", "mesos d'evolució")
        txt += f" ({ref})"
    return txt


def _pct(x) -> int:
    return int(round(100 * float(x)))


def _months(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else int(round(float(x)))


def build_payload(patient: dict, result: dict, audience: str, language: str = "es") -> dict:
    """JSON que se pasa al narrador (docs/08_arquitectura.md §6).

    ⚠ Minimización: sin nombre, historia clínica ni fechas exactas. Solo el alias,
    la edad, el tipo de inicio, los meses de evolución y la salida del modelo.
    """
    p = result["prediction"]
    f = result.get("features", {})
    dq = result.get("data_quality") or {}
    p_any = p.get("p_n_or_r_12m", 1.0)
    show_rf = p.get("show_r_first", True)
    factors = []
    for ev in ["N", "R"]:
        for tf in result.get("top_factors", {}).get(ev, [])[:3]:
            factors.append({"evento": ("nutrición" if ev == "N" else "respiración") if language == "es"
                            else ("nutrició" if ev == "N" else "respiració"),
                            "factor": factor_text(tf, language),
                            "efecto": ("aumenta" if tf["direction"] == "+" else "reduce") if language == "es"
                            else ("augmenta" if tf["direction"] == "+" else "redueix")})
    return {
        "audience": audience,
        "language": language,
        "patient": {
            "alias": patient.get("alias"),
            "age": _months(f.get("age")),
            "onset": patient.get("onset_site"),
            "months_since_onset": _months(f.get("months_since_onset")),
        },
        "prediction": {
            "p_n_6m_pct": _pct(p["p_n_6m"]),
            "p_n_12m_pct": _pct(p["p_n_12m"]),
            "p_r_6m_pct": _pct(p["p_r_6m"]),
            "p_r_12m_pct": _pct(p["p_r_12m"]),
            "p_r_before_n_pct": _pct(p["p_r_before_n"]),
            "show_r_first": bool(show_rf),
            "r_first_text": insights.r_first_text(p["p_r_before_n"], p_any, language),
            "safe_window_months": _months(p["safe_window_months"]),
            "traffic_light": p["traffic_light"],
            "already_tube": bool(p.get("has_n")),
            "already_niv": bool(p.get("has_r")),
            "clinical_message": MESSAGES[language].get(p.get("message_key"), p.get("message")),
        },
        "top_factors": factors,
        "changes": [{"factor": c["label"], "cambio": c["delta_text"],
                     "evento": ("nutrición" if c["event"] == "N" else "respiración") if language == "es"
                     else ("nutrició" if c["event"] == "N" else "respiració"),
                     "efecto": ("aumenta" if c["direction"] == "+" else "reduce") if language == "es"
                     else ("augmenta" if c["direction"] == "+" else "redueix")}
                    for c in result.get("changes", [])[:3]],
        "similar": (result.get("similar") or {}).get("text"),
        "data_quality": {"confidence": dq.get("confidence", "alta"),
                         "missing": [m["text"] for m in dq.get("missing", [])],
                         "reasons": dq.get("reasons", [])},
        "model": {"version": result.get("model", {}).get("version"),
                  "c_index_N": round(float(result.get("model", {}).get("c_index_N") or 0), 2)},
    }


# ── Plantillas ────────────────────────────────────────────────────────
def _medico(pl: dict, lang: str) -> str:
    p, m = pl["prediction"], pl["model"]
    w = p["safe_window_months"]
    de = "risc de" if lang == "ca" else "riesgo de"
    fx = "; ".join(f"{x['factor']} ({x['efecto']} {de} {x['evento']})" for x in pl["top_factors"][:4])
    if lang == "ca":
        lines = [
            f"**Semàfor: {LIGHT_TEXT['ca'][p['traffic_light']]}.** {p['clinical_message']}",
            f"- Risc de necessitar sonda: {p['p_n_6m_pct']} % a 6 mesos, {p['p_n_12m_pct']} % a 12 mesos.",
            f"- Risc de complir criteris de VNI: {p['p_r_6m_pct']} % a 6 mesos, {p['p_r_12m_pct']} % a 12 mesos.",
            f"- Quin arriba abans? {p['r_first_text']}.",
            "- Finestra segura: " + ("ja fa servir VNI." if p["already_niv"] else
                                     (f"≈ {w} mesos." if w is not None else "més de 12 mesos.")),
            f"- Factors principals: {fx}.",
            f"- Model {m['version']} (índex C nutrició {m['c_index_N']}). Suport a la decisió: decideix l'equip.",
        ]
        if pl.get("changes"):
            lines.insert(-1, "- Què ha canviat des de l'última visita: " + "; ".join(
                f"{c['factor']} {c['cambio']} ({c['efecto']} risc de {c['evento']})" for c in pl["changes"]) + ".")
        dq = pl.get("data_quality", {})
        if dq.get("confidence") in ("media", "baja"):
            conf = {"media": "mitjana", "baja": "baixa"}[dq["confidence"]]
            lines.insert(-1, f"- ⚠️ Confiança {conf}: " + "; ".join(dq.get("missing", []) + dq.get("reasons", [])[:2]) + ".")
    else:
        lines = [
            f"**Nivel de alerta: {LIGHT_TEXT['es'][p['traffic_light']]}.** {p['clinical_message']}",
            f"- Riesgo de necesitar sonda: {p['p_n_6m_pct']} % a 6 meses, {p['p_n_12m_pct']} % a 12 meses.",
            f"- Riesgo de cumplir criterios de VNI: {p['p_r_6m_pct']} % a 6 meses, {p['p_r_12m_pct']} % a 12 meses.",
            f"- ¿Cuál llega antes? {p['r_first_text']}.",
            "- Ventana segura: " + ("ya usa VNI." if p["already_niv"] else
                                    (f"≈ {w} meses." if w is not None else "más de 12 meses.")),
            f"- Factores principales: {fx}.",
            f"- Modelo {m['version']} (C-index nutrición {m['c_index_N']}). Apoyo a la decisión: decide el equipo.",
        ]
        if pl.get("similar"):
            lines.insert(-1, f"- Pacientes como este: {pl['similar']}")
        if pl.get("changes"):
            lines.insert(-1, "- Qué ha cambiado desde la última visita: " + "; ".join(
                f"{c['factor']} {c['cambio']} ({c['efecto']} riesgo de {c['evento']})" for c in pl["changes"]) + ".")
        dq = pl.get("data_quality", {})
        if dq.get("confidence") in ("media", "baja"):
            lines.insert(-1, f"- ⚠️ Confianza {dq['confidence']}: " + "; ".join(
                dq.get("missing", []) + dq.get("reasons", [])[:2]) + ".")
    return "\n".join(lines)


def _paciente(pl: dict, lang: str) -> str:
    p = pl["prediction"]
    light = p["traffic_light"]
    resp_first = p["p_r_before_n_pct"] >= 60 and p.get("show_r_first", True)
    low_conf = pl.get("data_quality", {}).get("confidence") == "baja"
    if lang == "ca":
        if p["already_tube"]:
            body = "Ja t'alimentes per sonda, així que aquesta eina no et dona cap recomanació nova sobre la gastrostomia."
        elif p["already_niv"] and light in ("rojo", "amarillo"):
            body = ("Ja fas servir el respirador. Si el teu equip et proposa la gastrostomia, val la pena parlar-ne "
                    "aviat: com més aviat es faci, més segura és.")
        elif light == "rojo":
            body = ("Les dades de les teves últimes visites indiquen que és un bon moment per parlar de la "
                    "gastrostomia amb el teu equip. Fer-la quan encara respires bé la fa més segura i et pot "
                    "ajudar a mantenir el pes i la força.")
            if resp_first:
                body += " En el teu cas, la respiració podria canviar abans que la deglució, i per això val la pena no esperar."
        elif light == "amarillo":
            body = ("Hi ha alguns canvis que convé vigilar. Pot ser útil començar a parlar de la gastrostomia "
                    "a la propera visita, sense presses, per decidir amb calma.")
            if resp_first:
                body += " En el teu cas, la respiració podria canviar abans que la deglució: fer-la amb temps és més segur."
        else:
            body = "Ara mateix no hi ha senyals que calgui decidir res sobre la gastrostomia. Seguirem revisant-ho a cada visita."
        if low_conf:
            body += " Falten algunes dades de les últimes visites, així que aquesta orientació és menys segura de l'habitual."
        return body + "\n\nAixò és una ajuda per a la conversa: la decisió la preneu tu i el teu equip mèdic."
    if p["already_tube"]:
        body = "Ya te alimentas por sonda, así que esta herramienta no te da ninguna recomendación nueva sobre la gastrostomía."
    elif p["already_niv"] and light in ("rojo", "amarillo"):
        body = ("Ya usas el respirador. Si tu equipo te propone la gastrostomía, merece la pena hablarlo pronto: "
                "cuanto antes se haga, más segura es.")
    elif light == "rojo":
        body = ("Los datos de tus últimas visitas indican que es un buen momento para hablar de la gastrostomía "
                "con tu equipo. Hacerla cuando aún respiras bien es más seguro y te puede ayudar a mantener "
                "el peso y las fuerzas.")
        if resp_first:
            body += " En tu caso, la respiración podría cambiar antes que la deglución, y por eso merece la pena no esperar."
    elif light == "amarillo":
        body = ("Hay algunos cambios que conviene vigilar. Puede ser útil empezar a hablar de la gastrostomía en "
                "la próxima visita, sin prisas, para decidir con calma.")
        if resp_first:
            body += " En tu caso, la respiración podría cambiar antes que la deglución: hacerla con tiempo es más segura."
    else:
        body = "Ahora mismo no hay señales de que haga falta decidir nada sobre la gastrostomía. Lo seguiremos revisando en cada visita."
    if low_conf:
        body += " Faltan algunos datos de las últimas visitas, así que esta orientación es menos segura de lo habitual."
    return body + "\n\nEsto es una ayuda para la conversación: la decisión la tomáis tú y tu equipo médico."


def _familia(pl: dict, lang: str) -> str:
    p = pl["prediction"]
    light = p["traffic_light"]
    if lang == "ca":
        intro = {
            "rojo": "És un bon moment per preparar la conversa sobre la gastrostomia a la propera visita.",
            "amarillo": "Convé estar atents a alguns canvis i començar a informar-se sobre la gastrostomia.",
            "verde": "De moment no cal prendre decisions; seguiu amb les revisions habituals.",
            "gris": "Ja s'alimenta per sonda: centreu-vos en el seu maneig i en la respiració.",
        }[light]
        tips = ["Apunteu si li costa més empassar, si tus quan menja o beu, o si triga més a menjar.",
                "Pesar-lo cada setmana ajuda a veure canvis.",
                "Fixeu-vos si li falta l'aire en estirar-se o si es desperta cansat.",
                "Preguntes per a la visita: què implica la gastrostomia? Quan és més segur fer-la? Com és la recuperació?"]
        return intro + "\n\n" + "\n".join(f"- {t}" for t in tips) + \
            "\n\nAquesta eina ajuda a preparar la conversa: la decisió és de la persona i del seu equip mèdic."
    intro = {
        "rojo": "Es un buen momento para preparar la conversación sobre la gastrostomía en la próxima visita.",
        "amarillo": "Conviene estar atentos a algunos cambios y empezar a informarse sobre la gastrostomía.",
        "verde": "De momento no hace falta tomar decisiones; seguid con las revisiones habituales.",
        "gris": "Ya se alimenta por sonda: centraos en su manejo y en la respiración.",
    }[light]
    tips = ["Apuntad si le cuesta más tragar, si tose al comer o beber, o si tarda más en comer.",
            "Pesarle cada semana ayuda a ver cambios.",
            "Fijaos si le falta el aire al tumbarse o si se despierta cansado.",
            "Preguntas para la visita: ¿qué implica la gastrostomía? ¿Cuándo es más segura? ¿Cómo es la recuperación?"]
    return intro + "\n\n" + "\n".join(f"- {t}" for t in tips) + \
        "\n\nEsta herramienta ayuda a preparar la conversación: la decisión es de la persona y de su equipo médico."


def render_template(payload: dict) -> str:
    """Texto con plantillas según `audience` ("medico", "paciente", "familia") e idioma ("es", "ca")."""
    lang = payload.get("language", "es")
    return {"medico": _medico, "paciente": _paciente, "familia": _familia}[payload["audience"]](payload, lang)
