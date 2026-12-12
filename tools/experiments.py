"""
Experimentos del modelo (docs/15) de una vez, en paralelo, y modelo definitivo.

    python tools/experiments.py --data raw --jobs 100          # MareNostrum (o portátil con --jobs 8)
    python tools/experiments.py --data synthetic --quick        # prueba rápida

Método (para no engañarnos):
  1. Partición por paciente 80/20 (la misma que tools/train.py). La PRUEBA no se mira para decidir.
  2. Fase 1 · cada cambio por separado (W, B, S, D, L, I) frente a E0, con validación cruzada
     por paciente (5 pliegues) DENTRO del entrenamiento. Un cambio se queda si mejora la VC.
  3. Fase 2 · se combinan los que se quedan y se prueba quitar cada uno (¿sigue sumando?).
  4. Final · penalización con la regla de 1 EE, ajuste en todo el entrenamiento y evaluación UNA
     vez en prueba, con intervalos bootstrap por paciente; sensibilidades (otra definición de R,
     sin regla de confirmación); comprobación de signos clínicos.
Todo lo que se escribe en reports/ son cifras AGREGADAS (se pueden compartir).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
# Los procesos paralelos (joblib/loky) también tienen que encontrar el paquete `pegasus`
os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ROOT / "src"), os.environ.get("PYTHONPATH")]))
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from pegasus.experiments import main  # noqa: E402

if __name__ == "__main__":
    main()
