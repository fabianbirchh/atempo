"""
Prepara los datos reales en tu portátil (NO los sube a GitHub).

    python tools/setup_data.py --github        # los baja del repo PRIVADO del equipo (recomendado)
    python tools/setup_data.py                 # o los busca en ~/Downloads
    python tools/setup_data.py --from RUTA     # o en otra carpeta

Busca el export de PRO-ACT (carpeta `2026_07_28_PROACT_ALL_FORMS` o el `.zip`)
y `VOC-ALS.xlsx`, los copia a `data/raw/` y `data/voc/` (ignorados por git)
y comprueba que se cargan con `tools/check_data.py`.

Con --github clona https://github.com/fabianbirchh/bitsxmarato-pegasus-data (privado: pide
acceso a Fabian) en data/_private/ (ignorado por git). Si no, se piden a la organización (Slack).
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
PRIVATE = ROOT / "data" / "_private"
DATA_REPO = "fabianbirchh/bitsxmarato-pegasus-data"


def fetch_github() -> Path:
    """Clona (o actualiza) el repo privado de datos en data/_private/ y devuelve la carpeta."""
    if (PRIVATE / ".git").exists():
        subprocess.run(["git", "-C", str(PRIVATE), "pull", "-q"], check=True)
    else:
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gh", "repo", "clone", DATA_REPO, str(PRIVATE), "--", "-q"], check=True)
    return PRIVATE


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
    ap.add_argument("--github", action="store_true", help=f"bajar los datos del repo privado {DATA_REPO}")
    args = ap.parse_args()
    if args.github:
        base = fetch_github()
        src = base / "proact"
        voc_src = base / "voc"
    else:
        src = voc_src = Path(args.src).expanduser()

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

    voc = next(iter(sorted(voc_src.glob("VOC-ALS*.xlsx"))), None)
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
