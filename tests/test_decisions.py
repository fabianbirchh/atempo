import pytest
"""#25 · La decisión sobre la gastrostomía se guarda y se respeta."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import db, decisions as D  # noqa: E402

HOY = date(2026, 12, 12)


def test_sin_decision_manda_la_recomendacion():
    assert D.group("rojo", None, HOY) == "hablar"
    assert D.group("amarillo", None, HOY) == "vigilar"
    assert D.group("gris", None, HOY) == "sonda"


def test_si_no_la_quiere_no_se_insiste_salvo_que_empeore():
    dec = {"status": "rechazada", "light": "rojo", "decision_date": "2026-11-01"}
    assert D.group("rojo", dec, HOY) == "decidido"
    dec = {"status": "rechazada", "light": "amarillo", "decision_date": "2026-11-01"}
    ok, why = D.respected(dec, "rojo", HOY)
    assert not ok and "empeorado" in why
    assert D.group("rojo", dec, HOY) == "hablar"


def test_valores_vacios_de_la_base_de_datos_no_cuentan_como_empeorar():
    nan = float("nan")
    dec = {"status": "rechazada", "light": nan, "until_date": nan, "note": nan, "decision_date": "2026-11-01"}
    assert D.respected(dec, "rojo", HOY) == (True, None)
    assert D.group("rojo", dec, HOY) == "decidido"
    assert D.describe(dec) == "No la quiere · 1 nov"


def test_prefiere_esperar_hasta_una_fecha():
    dec = {"status": "pospuesta", "light": "rojo", "until_date": "2027-03-01", "decision_date": "2026-12-01"}
    assert D.group("rojo", dec, HOY) == "decidido"
    assert "hasta el 1 mar" in D.describe(dec)
    ok, why = D.respected(dec, "rojo", date(2027, 3, 2))
    assert not ok and "plazo" in why


def test_planteada_sigue_a_la_vista_y_colocada_va_a_sonda():
    assert D.group("rojo", {"status": "planteada", "light": "rojo"}, HOY) == "hablar"
    assert D.group("rojo", {"status": "realizada"}, HOY) == "sonda"


def test_se_guarda_con_historial_y_colocada_registra_el_evento(tmp_path):
    c = db.connect(tmp_path / "h.db")
    pid = db.add_patient(c, alias="T-1", sex="F", birth_year=1960)
    db.add_decision(c, pid, "planteada", "2026-11-01", light="rojo")
    db.add_decision(c, pid, "realizada", "2026-12-01", light="rojo")
    h = db.get_patient_history(c, pid)
    assert list(h["decisions"]["status"]) == ["planteada", "realizada"]
    assert list(h["outcomes"]["event_type"]) == ["PEG"]
    last = db.last_decisions(c)
    assert last.set_index("patient_id").loc[pid, "status"] == "realizada"


def test_ventana_segura_se_cuenta_desde_hoy():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "app"))
    import ui
    hoy = date(2026, 12, 12)
    assert ui.window_left(9.2, "2026-09-09", hoy) == pytest.approx(9.2 - 94 / 30.44)   # pasan 3 meses: quedan ~6
    assert ui.window_text(ui.window_left(9.2, "2026-09-09", hoy)) == "≈ 6 meses"
    assert ui.window_text(ui.window_left(6.0, "2025-12-14", hoy)) == "Cerrada"          # la visita es de hace un año
    assert ui.window_text(ui.window_left(0.0, "2025-12-14", hoy)) == "Ya usa VNI"
    assert ui.window_text(ui.window_left(None, "2026-12-01", hoy)) == "> 12 meses"



def test_la_curva_de_un_evento_que_ya_ha_llegado_no_se_dibuja():
    import numpy as np
    from pegasus import viz
    m = np.linspace(0, 12, 13)
    names = lambda f: [t.name for t in f.data]
    assert "Cumplir criterios de VNI" not in names(viz.plot_risk_curves(m, m / 20, m / 30, m / 25, m / 35, has_r=True))
    assert "Necesitar sonda (gastrostomía)" not in names(viz.plot_risk_curves(m, m / 20, m / 30, has_n=True))
    assert len(viz.plot_risk_curves(m, m / 20, m / 30, m / 25, m / 35).data) == 4
