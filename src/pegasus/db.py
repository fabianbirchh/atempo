"""
Base de datos local (SQLite) de la app: pacientes, visitas, predicciones y resultados.

Esquema completo en docs/08_arquitectura.md §2. La BD es un archivo local
(`config.DB_PATH`) y NO se sube a GitHub.
"""
from __future__ import annotations

import sqlite3

import pandas as pd

from . import config

SCHEMA = """
-- TODO: completar con las columnas de docs/08_arquitectura.md §2
CREATE TABLE IF NOT EXISTS patients (patient_id INTEGER PRIMARY KEY, alias TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS visits (visit_id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS predictions (pred_id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS outcomes (outcome_id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL);
"""


def connect(path=config.DB_PATH) -> sqlite3.Connection:
    """Abre (y crea si no existe) la BD con el esquema."""
    raise NotImplementedError


def seed_from_synthetic(conn: sqlite3.Connection, n: int = config.SEED_DEMO_PATIENTS) -> None:
    """Precarga `n` pacientes sintéticos (con sus visitas) para la demo.

    TODO: leer data/synthetic, elegir pacientes variados (incluido alguno en el que
    la respiración falle antes que la deglución) y convertir días relativos en fechas.
    """
    raise NotImplementedError


def add_patient(conn: sqlite3.Connection, **fields) -> int:
    """Crea un paciente y devuelve su id. Solo alias, nunca nombre real."""
    raise NotImplementedError


def add_visit(conn: sqlite3.Connection, patient_id: int, **fields) -> int:
    """Guarda una visita (ALSFRS-R, FVC, peso) y devuelve su id.

    TODO: validar ítems 0–4, que solo uno de q5a/q5b esté relleno, fechas crecientes.
    """
    raise NotImplementedError


def add_outcome(conn: sqlite3.Connection, patient_id: int, event_type: str, event_date: str) -> int:
    """Registra lo que de verdad pasó (PEG, NIV, death). Alimenta el reentreno."""
    raise NotImplementedError


def save_prediction(conn: sqlite3.Connection, visit_id: int, model_version: str, pred: dict) -> int:
    """Guarda una predicción con la versión del modelo que la hizo (trazabilidad)."""
    raise NotImplementedError


def list_patients(conn: sqlite3.Connection) -> pd.DataFrame:
    """Pacientes con su último semáforo y ventana segura, para la pantalla 📋."""
    raise NotImplementedError


def get_patient_history(conn: sqlite3.Connection, patient_id: int) -> dict[str, pd.DataFrame]:
    """Datos del paciente + visitas (+ predicciones) para la ficha y para `predict`."""
    raise NotImplementedError
