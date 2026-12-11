"""
Registro de versiones del modelo (modelo adaptativo, docs/08_arquitectura.md §3).

Cada versión se guarda en `config.MODELS_DIR / vN /` con:
  model.joblib  ·  metrics.json  ·  meta.json (fecha, datos usados, estado)
Estados: "candidate" | "active" | "retired". Solo hay un "active".
"""
from __future__ import annotations

from . import config


def save_version(model, metrics: dict, meta: dict) -> str:
    """Guarda un modelo nuevo como "candidate" y devuelve su versión ("v1", "v2"…)."""
    raise NotImplementedError


def list_versions() -> list[dict]:
    """Historial de versiones con métricas y estado, para la pantalla 🧠 Modelo."""
    raise NotImplementedError


def load_active():
    """Carga el modelo vigente ("active"). Si no hay, error claro."""
    raise NotImplementedError


def promote(version: str) -> None:
    """Marca `version` como "active" y la anterior como "retired" (aprobación humana)."""
    raise NotImplementedError


def rollback() -> None:
    """Vuelve a la versión activa anterior."""
    raise NotImplementedError
