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

# ── App: base de datos y modelos ──────────────────────────────────────
DB_PATH = ROOT / "data" / "pegasus.db"          # SQLite local (NO se sube)
MODELS_DIR = ROOT / "models"                     # versiones del modelo (NO se sube)
SEED_DEMO_PATIENTS = 40                          # pacientes sintéticos precargados en la BD

# ── Modelo adaptativo: puerta de calidad para promover una versión ────
PROMOTION_MAX_CINDEX_DROP = 0.01     # el candidato no puede perder más de esto de C-index
PROMOTION_MAX_BRIER_INCREASE = 0.005 # ni empeorar la calibración más de esto
RECALIBRATION_MIN_OUTCOMES = 30      # resultados locales mínimos para recalibrar

# ── Semáforo: umbral elegido priorizando sensibilidad ─────────────────
TARGET_SENSITIVITY = 0.85

# ── Narrador LLM (ver .env.example) ───────────────────────────────────
import os  # noqa: E402

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "templates")   # templates | gemini | ollama
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
AUDIENCES = ["medico", "paciente", "familia"]
LANGUAGES = ["es", "ca"]
