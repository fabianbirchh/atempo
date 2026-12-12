"""
Registro de versiones del modelo (modelo adaptativo, docs/08_arquitectura.md §3).

Cada versión se guarda en `config.MODELS_DIR / vN /` con:
  model.joblib  ·  metrics.json  ·  meta.json (fecha, datos usados, estado)
Estados: "candidate" | "active" | "retired". Solo hay un "active".
`models/` NO se sube a GitHub (un modelo entrenado con PRO-ACT se queda en local).
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np

from . import config


def _dir() -> Path:
    d = Path(config.MODELS_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def _write(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=_json_default))


def _read(path: Path):
    return json.loads(path.read_text())


def _versions() -> list[Path]:
    return sorted((p for p in _dir().glob("v*") if p.is_dir() and p.name[1:].isdigit()),
                  key=lambda p: int(p.name[1:]))


def save_version(model, metrics: dict, meta: dict) -> str:
    """Guarda un modelo nuevo como "candidate" y devuelve su versión ("v1", "v2"…)."""
    n = int(_versions()[-1].name[1:]) + 1 if _versions() else 1
    version = f"v{n}"
    d = _dir() / version
    d.mkdir()
    from .models import strip_training_rows
    joblib.dump(strip_training_rows(model), d / "model.joblib")   # nunca datos por visita
    _write(d / "metrics.json", metrics)
    _write(d / "meta.json", {"version": version, "created_at": datetime.now().isoformat(timespec="seconds"),
                             "status": "candidate", **meta})
    return version


def list_versions() -> list[dict]:
    """Historial de versiones con métricas principales y estado (para la pantalla 🧠 Modelo)."""
    out = []
    for d in _versions():
        meta, metrics = _read(d / "meta.json"), _read(d / "metrics.json")
        main = metrics.get("models", {}).get("main", {})
        out.append({**meta,
                    "c_index_N": main.get("N", {}).get("c_index"),
                    "c_index_R": main.get("R", {}).get("c_index"),
                    "brier_N_6m": main.get("N", {}).get("brier_6m"),
                    "brier_R_6m": main.get("R", {}).get("brier_6m")})
    return out


def _set_status(version: str, status: str) -> None:
    p = _dir() / version / "meta.json"
    meta = _read(p)
    meta["status"] = status
    meta[f"{status}_at"] = datetime.now().isoformat(timespec="seconds")
    _write(p, meta)


def active_version() -> str | None:
    for v in reversed(list_versions()):
        if v["status"] == "active":
            return v["version"]
    return None


def load_version(version: str):
    d = _dir() / version
    return joblib.load(d / "model.joblib"), _read(d / "metrics.json"), _read(d / "meta.json")


def load_active():
    """Carga el modelo vigente: (modelo, métricas, meta). Error claro si no hay ninguno."""
    v = active_version()
    if v is None:
        raise RuntimeError("No hay ningún modelo activo. Entrenad uno con:  python tools/train.py")
    return load_version(v)


def promote(version: str) -> None:
    """Marca `version` como "active" y la anterior como "retired" (aprobación humana)."""
    prev = active_version()
    if prev == version:
        return
    if prev:
        _set_status(prev, "retired")
    _set_status(version, "active")


def rollback() -> str | None:
    """Vuelve a la versión retirada más reciente. Devuelve la versión restaurada."""
    current = active_version()
    retired = [v for v in list_versions() if v["status"] == "retired"]
    if not retired:
        return None
    target = retired[-1]["version"]
    if current:
        _set_status(current, "candidate")
    _set_status(target, "active")
    return target
