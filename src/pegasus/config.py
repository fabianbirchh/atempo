"""
Configuración central: rutas, umbrales clínicos y parámetros.

Cambiad aquí `DATA_DIR` para pasar de datos sintéticos a reales.
Los umbrales de eventos están pendientes de validar con el IDIBELL (docs/06_plan.md).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

try:  # carga .env si existe (claves de API; .env NO se sube a GitHub)
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass

# ── Datos ─────────────────────────────────────────────────────────────
# "synthetic" para desarrollar; "raw" para los datos reales (NUNCA a GitHub)
import os  # noqa: E402

DATA_SOURCE = os.getenv("PEGASUS_DATA", "synthetic")   # o `PEGASUS_DATA=raw` sin tocar el código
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
    "svc": "PROACT_SVC.csv",
    "labs": "PROACT_LABS.csv",
}

DAYS_PER_MONTH = 30.44

# ── Definición de eventos (a validar con el IDIBELL) ──────────────────
N_SWALLOW_MAX = 1          # N: ítem 3 (deglución) <= 1  → necesita sonda
N_USE_Q5B = True           # N: también si se puntúa el ítem 5b (ya lleva gastrostomía)
# Confirmación: un criterio solo cuenta como evento si se mantiene en la siguiente medición
# disponible (o si es la última). Evita eventos falsos por un valor aislado, p. ej. un «5b»
# que desaparece en la visita siguiente o una FVC de 17 % entre dos de 70 % (revisión 1.6).
EVENT_CONFIRM = os.getenv("PEGASUS_EVENT_CONFIRM", "1") != "0"
R_RESP_INSUF_MAX = 3       # R: ítem 12 (R_3) <= 3 → ya usa VNI
R_FVC_PCT_MAX = 50         # R alternativo: FVC < 50 % del teórico
# Definición de R: "item12" (principal, confirmada por el IDIBELL) o "item12_or_fvc"
# (sensibilidad: incluye pacientes con escala antigua). También: PEGASUS_R_DEF=item12_or_fvc
R_DEFINITION = os.getenv("PEGASUS_R_DEF", "item12")
WEIGHT_LOSS_PCT = 10       # N alternativo: pérdida de peso >= 10 %

# ── Modelado ──────────────────────────────────────────────────────────
HORIZONS_MONTHS = [3, 6, 12]
MAIN_HORIZON_MONTHS = 6
MAX_FOLLOWUP_MONTHS = 12   # truncado desde cada landmark
RANDOM_STATE = 42
TEST_SIZE = 0.2            # partición POR PACIENTE

# ── Nivel de alerta y ventana segura ─────────────────────────────────────────
# Rojo: P(N a 6 m) >= umbral elegido por sensibilidad (se guarda con el modelo) o ventana <= 3 m.
# Amarillo: P(N a 6 m) >= la mitad del umbral, P(N a 12 m) >= umbral o ventana <= 6 m.
SAFE_WINDOW_R_RISK = 0.25      # ventana segura = meses hasta que P(criterios de VNI) llega al 25 %
RED_WINDOW_MONTHS = 3
YELLOW_WINDOW_MONTHS = 6
R_FIRST_ALERT = 0.5            # P(R antes que N) >= esto → "valorar adelantar la gastrostomía"
DEFAULT_THRESHOLD_N6 = 0.2     # si el modelo no trae umbral

# ── App: base de datos y modelos ──────────────────────────────────────
DB_PATH = Path(os.getenv("PEGASUS_DB", ROOT / "data" / "pegasus.db"))   # SQLite local (NO se sube); los tests usan una copia
MODELS_DIR = ROOT / "models"                     # versiones del modelo (NO se sube)
SEED_DEMO_PATIENTS = 40                          # pacientes sintéticos precargados en la BD

# ── Modelo adaptativo: puerta de calidad para promover una versión ────
PROMOTION_MAX_CINDEX_DROP = 0.01     # el candidato no puede perder más de esto de C-index
PROMOTION_MAX_BRIER_INCREASE = 0.005 # ni empeorar la calibración más de esto
RECALIBRATION_MIN_OUTCOMES = 30      # resultados locales mínimos para recalibrar

# ── Nivel de alerta: umbral por relación de daños (docs/15 · M14) ────────────
# "Llegar tarde a la gastrostomía es HARM_RATIO veces peor que plantearla antes de tiempo."
# Teoría de la decisión (Pauker y Kassirer 1980; Vickers y Elkin 2006): conviene actuar si
#   p / (1 − p) ≥ daño(falsa alarma) / daño(caso perdido)  →  umbral = 1 / (1 + HARM_RATIO).
# Con 4 → umbral 20 %. Es un supuesto clínico explícito y ajustable en la app, no un resultado.
HARM_RATIO = 4.0
THRESHOLD_RULE = "harm"         # "harm" (por defecto) o "sensitivity" (umbral con sensibilidad ≥ objetivo)
TARGET_SENSITIVITY = 0.85       # se sigue midiendo como comprobación
# Amarillo de la sonda: 9:1 → 10 %. Coincide con el umbral de Youden (9,5 %) elegido fuera de pliegue
# en el entrenamiento (reports/umbrales_proact.md, M26).
HARM_RATIO_YELLOW = 9.0
# VNI (M26): la acción es «adelantar la evaluación respiratoria» (espirometría, gasometría,
# neumología), poco invasiva y reversible; llegar tarde resta supervivencia y calidad de vida
# (Bourke 2006). Por eso se acepta más falsa alarma que en la sonda: 6:1 → 14 %, que coincide con
# el umbral de Youden en entrenamiento (15,5 %).
HARM_RATIO_R = 6.0


# ── Criterios de las guías: la «doble llave» (#20, guidelines.py) ─────────
GUIDE_DYSPHAGIA_Q3_MAX = 2     # ítem 3 ≤ 2: ya cambia la consistencia de la dieta (EFNS 2012, EAN 2024)
GUIDE_WEIGHT_LOSS_PCT = 10     # pérdida de peso ≥ 10 % (EFNS 2012)
GUIDE_BMI_MIN = 18.5           # IMC < 18,5 (EFNS 2012)
GUIDE_FVC_SAFE = 50            # FVC > 50 %: gastrostomía endoscópica aún segura (AAN 2009, EAN 2024)


def threshold_from_harm(harm_ratio: float) -> float:
    return 1.0 / (1.0 + float(harm_ratio))

# ── Narrador LLM (ver .env.example) ───────────────────────────────────

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "templates")   # templates | gemini | ollama
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
# Si el modelo principal agota la cuota gratuita (429: 20 peticiones/día) o deja de existir (404),
# se prueba el siguiente. «Lite» tiene más cuota y basta para redactar 150 palabras.
GEMINI_FALLBACK_MODELS = [m for m in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-flash-lite-latest").split(",") if m]
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
AUDIENCES = ["medico", "paciente", "familia"]
LANGUAGES = ["es", "ca"]
