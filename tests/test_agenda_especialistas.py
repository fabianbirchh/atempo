"""Visitas de otros especialistas (PR de la vista del paciente): no borran las citas del equipo y el médico no las ve."""
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import agenda  # noqa: E402

HOY = date(2026, 12, 14)
PAC = pd.DataFrame({"patient_id": [1, 2, 3], "alias": ["P-1", "P-2", "PA-1"], "traffic_light": ["rojo", "gris", "rojo"],
                    "safe_window_months": [3.0, None, 2.0], "origen": ["app", "app", "proact"]})


def _conn():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE patients (patient_id INTEGER PRIMARY KEY)")
    c.executemany("INSERT INTO patients VALUES (?)", [(1,), (2,), (3,)])
    agenda.ensure_table(c)
    return c


def test_especialistas_no_borran_las_citas_del_equipo_y_el_medico_no_las_ve():
    c = _conn()
    agenda.seed_demo(c, PAC, HOY)
    agenda.add(c, 1, date(2027, 3, 8), "09:00")                     # una cita creada a mano
    n_neuro = c.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    agenda.seed_specialists(c, PAC, HOY)
    kinds = dict(c.execute("SELECT kind, COUNT(*) FROM appointments GROUP BY kind").fetchall())
    assert kinds["Revisión"] == n_neuro                                # no se ha borrado ninguna
    assert set(kinds) - {"Revisión"} <= set(agenda.OTHER_KINDS) and len(kinds) > 1
    assert c.execute("SELECT COUNT(*) FROM appointments WHERE patient_id=3").fetchone()[0] == 0   # PRO-ACT: cerrado
    medico = agenda.between(c, HOY, date(2027, 12, 31), PAC)
    persona = agenda.between(c, HOY, date(2027, 12, 31), PAC, all_kinds=True)
    assert not medico["kind"].isin(agenda.OTHER_KINDS).any() and persona["kind"].isin(agenda.OTHER_KINDS).any()
    agenda.seed_specialists(c, PAC, HOY)                               # el mismo día no se repite
    assert dict(c.execute("SELECT kind, COUNT(*) FROM appointments GROUP BY kind").fetchall()) == kinds


def test_al_cambiar_de_dia_la_demo_no_borra_las_citas_del_equipo():
    """La agenda de demo se regenera cada día; las citas que crea el equipo se quedan (antes se borraban)."""
    from datetime import timedelta
    c = _conn()
    agenda.seed_demo(c, PAC, HOY)
    agenda.add(c, 1, date(2027, 3, 8), "09:00")                     # la crea el equipo
    agenda.seed_demo(c, PAC, HOY + timedelta(days=1))              # al día siguiente, la demo se regenera
    agenda.seed_specialists(c, PAC, HOY + timedelta(days=1))
    assert c.execute("SELECT COUNT(*) FROM appointments WHERE patient_id=1 AND day='2027-03-08' AND time='09:00' "
                     "AND demo=0").fetchone()[0] == 1
    # y la demo no le da otra revisión de neurología a quien ya tiene la suya
    assert c.execute(f"SELECT COUNT(*) FROM appointments WHERE patient_id=1 AND {agenda.NEURO_SQL}").fetchone()[0] == 1


def test_bd_antigua_sin_columna_demo():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE appointments (appt_id INTEGER PRIMARY KEY, patient_id INTEGER, day TEXT, time TEXT, "
              "kind TEXT DEFAULT 'Revisión', created_at TEXT)")
    c.execute("INSERT INTO appointments (patient_id, day, time) VALUES (1, '2026-12-14', '09:00')")
    agenda.ensure_table(c)
    assert c.execute("SELECT demo FROM appointments").fetchone()[0] == 1
