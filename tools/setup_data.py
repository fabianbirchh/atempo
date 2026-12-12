"""
Prepara los datos reales en tu portátil (NO los sube a GitHub).

    python tools/setup_data.py                 # busca en ~/Downloads
    python tools/setup_data.py --from RUTA     # o en otra carpeta

Busca el export de PRO-ACT (carpeta `2026_07_28_PROACT_ALL_FORMS` o el `.zip`)
y `VOC-ALS.xlsx`, los copia a `data/raw/` y `data/voc/` (ignorados por git)
y comprueba que se cargan con `tools/check_data.py`.

Los datos se piden a la organización (Slack, #ajuda o el mensaje de djg).
Condiciones de PRO-ACT: no compartir el acceso ni subirlos a ningún sitio.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, VOC = ROOT / "data" / "raw", ROOT / "data" / "voc"


def find_proact(src: Path) -> Path | None:
    for p in sorted(src.glob("*PROACT*")):
        if p.is_dir() and any(p.glob("F_PROACT_*.csv")):
            return p
    for p in sorted(src.glob("*PROACT*.zip")):
        return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", default=str(Path.home() / "Downloads"))
    src = Path(ap.parse_args().src).expanduser()

    pro = find_proact(src)
    if pro is None:
        print(f"❌ No encuentro PRO-ACT en {src}. Descarga el zip del Slack y vuelve a ejecutar.")
        return 1
    RAW.mkdir(parents=True, exist_ok=True)
    if pro.suffix == ".zip":
        with zipfile.ZipFile(pro) as z:
            for m in z.namelist():
                name = Path(m).name
                if name.startswith("F_PROACT_") and name.endswith(".csv"):
                    (RAW / name).write_bytes(z.read(m))
    else:
        for f in pro.glob("F_PROACT_*.csv"):
            shutil.copy2(f, RAW / f.name)
    print(f"✅ PRO-ACT: {len(list(RAW.glob('F_PROACT_*.csv')))} tablas en data/raw/")

    voc = next(iter(sorted(src.glob("VOC-ALS*.xlsx"))), None)
    if voc:
        VOC.mkdir(parents=True, exist_ok=True)
        shutil.copy2(voc, VOC / "VOC-ALS.xlsx")
        print("✅ VOC-ALS en data/voc/")
    else:
        print("ℹ️  No encuentro VOC-ALS.xlsx (opcional).")

    tracked = subprocess.run(["git", "ls-files", "data/raw", "data/voc"], cwd=ROOT,
                             capture_output=True, text=True).stdout.split()
    tracked = "\n".join(t for t in tracked if not t.endswith(".gitkeep"))
    if tracked:
        print("⚠️  ¡Hay datos reales seguidos por git! No hagas commit y avisa al equipo:\n" + tracked)
        return 1
    print("🔒 Git los ignora: no se subirán.\n")
    return subprocess.call([sys.executable, str(ROOT / "tools" / "check_data.py")], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
