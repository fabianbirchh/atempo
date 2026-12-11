"""
Pronóstico de un paciente de la BD con el modelo vigente (nivel 1 adaptativo:
se recalcula con cada visita nueva).
"""
from __future__ import annotations


def predict_patient(conn, patient_id: int, at_visit_id: int | None = None) -> dict:
    """Devuelve el pronóstico en la última visita (o en `at_visit_id` para la máquina del tiempo).

    Pasos:
      1. db.get_patient_history → visitas hasta esa fecha (nada posterior).
      2. Construir las variables de esa visita con las MISMAS funciones que en entrenamiento.
      3. registry.load_active() → incidencia acumulada N/R a 3/6/12 m, P(R antes que N).
      4. Ventana segura (meses) y semáforo (umbral elegido por sensibilidad).
      5. Top 3 factores.
      6. db.save_prediction con la versión del modelo.

    Salida: dict con las claves del JSON de docs/08_arquitectura.md §6 ("prediction", "top_factors", "model").
    """
    raise NotImplementedError


def what_if(conn, patient_id: int, changes: dict) -> dict:
    """Simulador "¿y si…?": igual que predict_patient pero con una visita hipotética
    (p. ej. {"q3": 2, "weight_kg": -2}). No se guarda en la BD."""
    raise NotImplementedError
