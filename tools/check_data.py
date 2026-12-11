"""
Comprueba que los datos reales tienen las tablas y columnas que espera `load.py`,
SIN mostrar ningún valor (solo nombres de archivo, nombres de columna y recuentos).

    python tools/check_data.py            # mira data/raw/
    python tools/check_data.py --data synthetic

La salida se puede compartir (también con la IA): no contiene datos de pacientes.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pegasus import load  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="raw")
    args = ap.parse_args()
    d = ROOT / "data" / args.data
    files = sorted(p for p in d.rglob("*") if p.suffix.lower() in {".csv", ".txt"})
    print(f"Carpeta: data/{args.data} · {len(files)} archivos csv/txt")
    for p in files:
        print(f"  - {p.relative_to(d)}")

    print("\nTablas que necesita PEGasus:")
    for key in load.FILE_KEYWORDS:
        try:
            p = load._find_file(key, d)
            cols = list(load.pd.read_csv(p, nrows=0).columns)
            print(f"  ✅ {key:<13} → {p.name} · {len(cols)} columnas: {', '.join(cols[:40])}"
                  + (" …" if len(cols) > 40 else ""))
        except Exception as e:  # noqa: BLE001
            print(f"  ❌ {key:<13} → {type(e).__name__}: {e}")

    print("\nCarga completa (solo recuentos):")
    try:
        tabs = load.load_all(d)
        for k, v in tabs.items():
            print(f"  {k:<9} filas={len(v):>7} · pacientes={v['subject_id'].nunique():>6} · "
                  f"columnas={list(v.columns)}")
        a = tabs["alsfrs"]
        print(f"  ALSFRS-R revisada (con ítem 12): {a['revised'].mean():.0%} de las visitas")
    except Exception as e:  # noqa: BLE001
        print(f"  ❌ {type(e).__name__}: {e}")
        print("  → Pasa este mensaje (no los datos) para ajustar load.py.")


if __name__ == "__main__":
    main()
