"""
Paso 1a · Carga y unión de tablas.

Objetivo: leer las tablas de PRO-ACT (o las sintéticas) y dejarlas limpias y con
un eje temporal común: días desde el inicio del ensayo (`*_Delta`) y, a partir
de la historia de ELA, días/meses desde el inicio de síntomas.
"""
from __future__ import annotations

import pandas as pd

from . import config


def load_table(name: str) -> pd.DataFrame:
    """Lee una tabla por su nombre lógico (claves de `config.FILES`).

    TODO:
      - Leer `config.DATA_DIR / config.FILES[name]`.
      - Normalizar el nombre de la columna de paciente a `subject_id`
        (en PRO-ACT real puede venir como `subject_id` o `Subject_ID`).
    """
    raise NotImplementedError


def load_alsfrs() -> pd.DataFrame:
    """Tabla ALSFRS con una fila por visita.

    TODO:
      - Renombrar `ALSFRS_Delta` → `day`.
      - Marcar la versión de la escala: `revised = R_1..R_3 no nulos`.
      - Crear `Q5` = Q5a si existe, si no Q5b; y `has_gastrostomy_q5b` = Q5b no nulo.
      - Calcular un total comparable (ALSFRS_R_Total si existe; si no, decidid qué hacer
        con la escala antigua y documentarlo).
      - Ordenar por subject_id, day y eliminar visitas duplicadas.
    """
    raise NotImplementedError


def load_fvc() -> pd.DataFrame:
    """FVC con una fila por medición.

    TODO:
      - `day` = Forced_Vital_Capacity_Delta.
      - `fvc_pct` = máximo de los 3 intentos (`pct_of_Normal_Trial_1..3`). Es la práctica
        habitual: la mejor de las maniobras.
    """
    raise NotImplementedError


def load_weight() -> pd.DataFrame:
    """Peso con una fila por medición: subject_id, day, weight_kg, height_cm.

    TODO: cuidado con unidades en el PRO-ACT real (kg/lb) y valores imposibles.
    """
    raise NotImplementedError


def load_patients() -> pd.DataFrame:
    """Una fila por paciente con: edad, sexo, inicio bulbar (bool), onset_day,
    diagnosis_day, riluzol, murió (bool), death_day.

    TODO: unir demographics + history + death + riluzole por subject_id.
    """
    raise NotImplementedError
