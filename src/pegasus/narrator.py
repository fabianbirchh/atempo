"""
Narrador LLM: "el modelo no sabe nada, solo explica".

El LLM NO calcula, NO predice y NO decide. Recibe el JSON de `explain.build_payload`
y lo redacta para la audiencia. Proveedores: gemini (API) · ollama (local) · templates.
Si algo falla → `explain.render_template` (plan B). Ver docs/08_arquitectura.md §6.
"""
from __future__ import annotations

from . import config, explain

SYSTEM_PROMPT = """Eres un asistente que REDACTA resultados de un modelo de pronóstico de ELA.
Reglas:
- Usa SOLO la información del JSON. No añadas diagnósticos, tratamientos, cifras ni datos que no estén.
- Adapta el tono a la audiencia indicada ("medico", "paciente", "familia") y al idioma ("es" o "ca").
- Para "paciente" y "familia": lenguaje sencillo, sin porcentajes, sin hablar de supervivencia, orientado a la conversación con el equipo médico.
- Termina siempre recordando que la decisión la toma el equipo médico junto al paciente.
"""


def narrate(payload: dict, provider: str = config.LLM_PROVIDER) -> tuple[str, str]:
    """Devuelve (texto, proveedor_usado).

    TODO:
      - provider == "gemini": cliente `google.genai` con GEMINI_API_KEY (de .env, con python-dotenv).
      - provider == "ollama": POST a f"{OLLAMA_URL}/api/chat" con OLLAMA_MODEL.
      - Validar con `numbers_match`; si no coincide, hay error o falta la clave → plantillas.
    """
    raise NotImplementedError


def numbers_match(text: str, payload: dict) -> bool:
    """Comprobación de seguridad: todos los números que aparecen en el texto deben
    existir en el payload (p. ej. 35 %, 4 meses). Si el LLM se inventa una cifra → False."""
    raise NotImplementedError
