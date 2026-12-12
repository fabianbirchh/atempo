"""
Narrador LLM: "el modelo no sabe nada, solo explica".

El LLM NO calcula, NO predice y NO decide. Recibe el JSON de `explain.build_payload`
(sin datos identificativos y nunca datos de PRO-ACT) y lo redacta para la audiencia.
Proveedores: gemini (API de Google) · ollama (local) · templates.
Si algo falla, o el texto trae una cifra que no está en el JSON → plantillas (plan B).
"""
from __future__ import annotations

import json
import os
import re
import time

from . import config, explain

SYSTEM_PROMPT = """Eres un asistente que REDACTA resultados de un modelo de pronóstico de ELA.
Reglas:
- Usa SOLO la información del JSON. No añadas diagnósticos, tratamientos, cifras ni datos que no estén.
- Adapta el tono a la audiencia indicada ("medico", "paciente", "familia") y escribe en el idioma indicado ("es" = castellano, "ca" = catalán).
- "medico": conciso y técnico (riesgos a 6 y 12 meses, probabilidad de que la respiración llegue antes, ventana segura, factores, versión del modelo).
- "paciente" y "familia": lenguaje sencillo y cálido, SIN porcentajes ni números de riesgo, sin hablar de supervivencia ni de muerte, orientado a la conversación con el equipo médico. Para la familia, añade qué observar en casa y qué preguntar en la próxima visita.
- Máximo 150 palabras.
- Termina siempre recordando que la decisión la toma el equipo médico junto al paciente.
"""

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _user_prompt(payload: dict) -> str:
    return "Redacta la explicación a partir de este JSON:\n" + json.dumps(payload, ensure_ascii=False, indent=1)


def _gemini(payload: dict) -> str:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Falta GEMINI_API_KEY en .env")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key)
    # Los Gemini actuales "piensan" antes de responder y ese razonamiento cuenta en
    # max_output_tokens: con un límite bajo el texto sale cortado. La longitud ya la
    # limita el prompt (máx. 150 palabras).
    cfg = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.2,
                                      max_output_tokens=4096)
    models = [config.GEMINI_MODEL] + [m for m in config.GEMINI_FALLBACK_MODELS if m != config.GEMINI_MODEL]
    resp, last = None, None
    for model in models:
        for attempt in range(2):  # el nivel gratuito a veces da 503 (saturado): un reintento
            try:
                resp = client.models.generate_content(model=model, contents=_user_prompt(payload), config=cfg)
                break
            except Exception as e:  # noqa: BLE001
                last = e
                if "503" in str(e) and not attempt:
                    time.sleep(2)
                    continue
                break
        if resp is not None:
            break
        if not any(code in str(last) for code in ("429", "404", "503")):
            raise last                       # otro error (clave mala, red…): no tiene sentido seguir
    if resp is None:
        raise RuntimeError("Cuota de Gemini agotada" if "429" in str(last) else f"Gemini no disponible: {last}")
    if resp.candidates and str(resp.candidates[0].finish_reason).endswith("MAX_TOKENS"):
        raise RuntimeError("Respuesta de Gemini cortada")
    return (resp.text or "").strip()


def _ollama(payload: dict) -> str:
    import requests
    r = requests.post(f"{config.OLLAMA_URL}/api/chat", timeout=90, json={
        "model": config.OLLAMA_MODEL, "stream": False, "options": {"temperature": 0.2},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": _user_prompt(payload)}]})
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def narrate(payload: dict, provider: str | None = None, local_only: bool = False) -> tuple[str, str]:
    """Devuelve (texto, proveedor_usado). Ante cualquier problema → plantillas.
    `local_only`: el paciente viene de PRO-ACT → nada sale del ordenador (Ollama local o plantillas)."""
    provider = provider or config.LLM_PROVIDER
    if local_only and provider == "gemini":
        return explain.render_template(payload), "plantillas (paciente de PRO-ACT: no se envía a un LLM externo)"
    if provider in ("gemini", "ollama"):
        try:
            text = _gemini(payload) if provider == "gemini" else _ollama(payload)
            if text and numbers_match(text, payload):
                return text, provider
            reason = "cifras que no están en el JSON" if text else "respuesta vacía"
            return explain.render_template(payload), f"plantillas (el LLM devolvió {reason})"
        except Exception as e:  # noqa: BLE001 — sin clave, sin red, sin Ollama…
            why = "cuota agotada" if "429" in str(e) or "Cuota" in str(e) else type(e).__name__
            return explain.render_template(payload), f"plantillas ({provider} no disponible: {why})"
    return explain.render_template(payload), "plantillas"


def _payload_numbers(obj) -> set[str]:
    out = set()
    if isinstance(obj, dict):
        for v in obj.values():
            out |= _payload_numbers(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out |= _payload_numbers(v)
    elif isinstance(obj, bool) or obj is None:
        pass
    elif isinstance(obj, (int, float)):
        out |= {str(int(round(obj))), f"{obj:g}".replace(".", ","), f"{obj:g}"}
    else:
        out |= set(NUM_RE.findall(str(obj)))
        out |= {str(int(n)) for n in re.findall(r"\d+", str(obj))}
    return out


def numbers_match(text: str, payload: dict) -> bool:
    """Comprobación de seguridad: todos los números del texto deben estar en el payload.
    Se permiten además los horizontes (3, 6, 12 meses) y el ítem de la escala (1-12)."""
    allowed = _payload_numbers(payload) | {str(h) for h in config.HORIZONS_MONTHS} | {str(i) for i in range(1, 13)}
    for n in NUM_RE.findall(text):
        if n not in allowed and n.replace(",", ".") not in allowed and str(int(float(n.replace(",", ".")))) not in allowed:
            return False
    return True
