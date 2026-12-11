"""
Explicación: salida estructurada + textos con PLANTILLAS (sin LLM).

Es el plan B del narrador y la base que el LLM recibe. Principios de comunicación
en docs/05_etica.md y docs/04_producto.md.
"""
from __future__ import annotations

# Nombres legibles de las variables del modelo (rellenar con las que sobrevivan a LASSO)
FEATURE_LABELS = {
    # "q3": {"es": "Deglución (ítem 3)", "ca": "Deglució (ítem 3)"},
    # "dfs": {"es": "Velocidad de progresión", "ca": "Velocitat de progressió"},
}


def build_payload(patient: dict, prediction: dict, audience: str, language: str = "es") -> dict:
    """JSON que se pasa al narrador (docs/08_arquitectura.md §6).

    ⚠ Minimización: sin nombre, historia clínica ni fechas exactas.
    """
    raise NotImplementedError


def render_template(payload: dict) -> str:
    """Texto con plantillas según `audience`:

    - medico: riesgos a 3/6/12 m, P(R antes que N), ventana segura, factores con HR, versión del modelo.
    - paciente: sin porcentajes; "es un buen momento para hablar de…"; recordar al equipo médico.
    - familia: qué preparar y qué preguntar en la próxima visita.

    Siempre termina recordando que la decisión es del equipo médico.
    """
    raise NotImplementedError
