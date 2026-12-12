"""
El modelo definitivo (entrenado con PRO-ACT) se comparte por el repositorio PRIVADO de datos,
nunca por este repositorio. Así cada portátil del equipo usa el mismo modelo en la demo.

    python tools/install_model.py                 # lo baja del repo privado y lo activa
    python tools/install_model.py --export v8     # (Fabian) lo prepara en data/_private/modelos/

El modelo se guarda SIN datos por visita (models.strip_training_rows): coeficientes, riesgo base,
recalibración, umbrales, cono de la FVC, 50 modelos bootstrap compactos y tablas agregadas de
grupos ≥ 30 pacientes.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import joblib  # noqa: E402

from pegasus import models, registry  # noqa: E402

SHARED = ROOT / "data" / "_private" / "modelos" / "proact"


def export(version: str) -> None:
    model, metrics, meta = registry.load_version(version)
    SHARED.mkdir(parents=True, exist_ok=True)
    joblib.dump(models.strip_training_rows(model), SHARED / "model.joblib")
    metrics.pop("test_subjects", None)
    (SHARED / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False, default=str))
    (SHARED / "meta.json").write_text(json.dumps({**meta, "exported_from": version}, indent=2, ensure_ascii=False))
    print(f"✅ {version} preparado en {SHARED.relative_to(ROOT)} "
          f"({(SHARED / 'model.joblib').stat().st_size / 1e6:.1f} MB). Ahora: commit + push en data/_private.")


def install(src: Path | None = None) -> int:
    global SHARED
    if src:                                  # copia ya bajada (p. ej. la del checkout principal)
        SHARED = src
    else:
        from setup_data import fetch_github
        try:
            fetch_github()                   # clona o actualiza el repo privado (necesita acceso)
        except Exception as e:  # noqa: BLE001 — sin red o sin acceso: se usa lo que haya
            print(f"ℹ️  No he podido actualizar el repo privado ({type(e).__name__}); uso la copia local.")
    if not (SHARED / "model.joblib").exists():
        print("❌ No encuentro el modelo en el repo privado (data/_private/modelos/proact/).")
        return 1
    model = joblib.load(SHARED / "model.joblib")
    metrics = json.loads((SHARED / "metrics.json").read_text())
    meta = json.loads((SHARED / "meta.json").read_text())
    meta = {k: v for k, v in meta.items() if k not in ("version", "created_at", "status", "active_at")}
    v = registry.save_version(model, metrics, {**meta, "origin": "repo privado del equipo"})
    registry.promote(v)
    from pegasus import config, db, predict
    n = 0
    if Path(config.DB_PATH).exists():   # pacientes de la demo ya creados: se recalculan con el modelo nuevo
        n = predict.predict_all(db.connect(), registry.load_version(v))
    print(f"✅ Modelo definitivo ({meta.get('exported_from', '?')}) instalado como {v} y activo"
          + (f"; recalculados {n} pacientes" if n else "") + ". Reinicia la app.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", metavar="VERSION", help="preparar esta versión para el repo privado")
    ap.add_argument("--from", dest="src", type=Path, help="instalar desde esta carpeta (sin bajar nada)")
    a = ap.parse_args()
    if a.export:
        export(a.export)
    else:
        sys.exit(install(a.src))
