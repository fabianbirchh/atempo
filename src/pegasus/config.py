"""
Configuración central: rutas, umbrales clínicos y parámetros.

Cambiad aquí `DATA_DIR` para pasar de datos sintéticos a reales.
Los umbrales de eventos están pendientes de validar con el IDIBELL (docs/06_plan.md).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ── Datos ─────────────────────────────────────────────────────────────
# "synthetic" para desarrollar; "raw" para los datos reales (NUNCA con IA, NUNCA a GitHub)
DATA_SOURCE = "synthetic"
DATA_DIR = ROOT / "data" / DATA_SOURCE
PROCESSED_DIR = ROOT / "data" / "processed"

FILES = {
    "alsfrs": "PROACT_ALSFRS.csv",
    "fvc": "PROACT_FVC.csv",
    "vitals": "PROACT_VITALSIGNS.csv",
    "demographics": "PROACT_DEMOGRAPHICS.csv",
    "history": "PROACT_ALSHISTORY.csv",
    "death": "PROACT_DEATHDATA.csv",
    "riluzole": "PROACT_RILUZOLE.csv",
}

DAYS_PER_MONTH = 30.44

# ── Definición de eventos (a validar con el IDIBELL) ──────────────────
N_SWALLOW_MAX = 1          # N: ítem 3 (deglución) <= 1  → necesita sonda
N_USE_Q5B = True           # N: también si se puntúa el ítem 5b (ya lleva gastrostomía)
R_RESP_INSUF_MAX = 3       # R: ítem 12 (R_3) <= 3 → ya usa VNI
R_FVC_PCT_MAX = 50         # R alternativo: FVC < 50 % del teórico
WEIGHT_LOSS_PCT = 10       # N alternativo: pérdida de peso >= 10 %

# ── Modelado ──────────────────────────────────────────────────────────
HORIZONS_MONTHS = [3, 6, 12]
MAIN_HORIZON_MONTHS = 6
MAX_FOLLOWUP_MONTHS = 12   # truncado desde cada landmark
RANDOM_STATE = 42
TEST_SIZE = 0.2            # partición POR PACIENTE

# ── Semáforo de la ventana segura (a calibrar) ────────────────────────
TRAFFIC_LIGHT = {
    "red_p_r_before_n": 0.5,   # P(R antes que N) por encima → rojo si además el riesgo a 6 m es alto
    "red_p6": 0.4,
    "yellow_p6": 0.2,
}
