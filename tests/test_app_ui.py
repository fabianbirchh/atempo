"""
Recorrido de la interfaz con AppTest de Streamlit: cada pantalla carga sin errores
y los botones principales hacen lo que dicen. Usa una copia de la BD para no tocar la de demo.

    pytest -q tests/test_app_ui.py
"""
import shutil
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1 import element_tree as _et

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "app.py")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "app"))


# AppTest recorre letra a letra el valor de un segmented_control de selección única: lo corregimos
def _indices(self):
    v = self.value
    if v is None:
        vals = []
    elif isinstance(v, (list, tuple)):
        vals = list(v)
    else:                                   # un solo valor: texto o número (p. ej. los ítems 0-4)
        vals = [v]
    return [self.options.index(self.format_func(x)) for x in vals]


_et.ButtonGroup.indices = property(_indices)


@pytest.fixture(autouse=True)
def db_copy(tmp_path, monkeypatch):
    """Trabaja sobre una copia de la BD (si existe) para no ensuciar los pacientes de demo."""
    from pegasus import config, db
    src = Path(config.DB_PATH)
    dst = tmp_path / "pegasus.db"
    if src.exists():
        shutil.copy(src, dst)
    monkeypatch.setenv("PEGASUS_DB", str(dst))          # la app recarga config y db en cada ejecución
    monkeypatch.setattr(config, "DB_PATH", dst)
    monkeypatch.setattr(db.connect, "__defaults__", (dst,))
    import streamlit as st
    st.cache_resource.clear()
    yield


def fresh(page, **state):
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["auth"] = {"user": "doctor", "role": "clinico", "name": "Equipo"}
    at.session_state["page"] = page
    for k, v in state.items():
        at.session_state[k] = v
    return at


def btn(at, label):
    for b in at.button:
        if b.label.strip().startswith(label):
            return b
    raise AssertionError(f"No hay botón {label!r}: {[b.label for b in at.button]}")


def ok(at):
    assert not at.exception, at.exception[0].value


@pytest.mark.parametrize("page", ["Agenda", "Pacientes", "Ficha", "Nueva visita", "Nuevo paciente"])
def test_pantallas_cargan(page):
    at = fresh(page)
    at.run()
    ok(at)


def test_agenda_navega_por_meses():
    at = fresh("Agenda")
    at.run()
    d0 = at.session_state["agenda_day"]
    btn(at, "›").click().run()
    ok(at)
    assert at.session_state["agenda_day"] > d0
    btn(at, "Hoy").click().run()
    assert at.session_state["agenda_day"] == d0


def test_ficha_botones_de_accion():
    at = fresh("Ficha")
    at.run()
    btn(at, "Volver a pacientes").click().run()
    assert at.session_state["page"] == "Pacientes"
    at = fresh("Ficha")
    at.run()
    btn(at, "Nueva visita").click().run()
    assert at.session_state["page"] == "Nueva visita"


def test_ficha_maquina_del_tiempo_y_simulador():
    at = fresh("Ficha")
    at.run()
    tl = [b for b in at.button_group if (b.key or "").startswith("fi_tl_")]     # línea de tiempo de visitas
    if tl:
        tl[0].set_value(0).run()
        ok(at)
        assert "Estás viendo la visita 1" in " ".join(m.value for m in at.markdown)



def test_nueva_visita_se_guarda_y_abre_la_ficha():
    at = fresh("Nueva visita")
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "Paciente ya registrado" in txt and "Paciente nuevo" in txt   # primero se elige quién viene
    at = fresh("Nueva visita", nv_mode="Paciente ya registrado")
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "¿Qué paciente viene?" in txt and "?nvp=" in txt               # después, qué paciente
    at = fresh("Nueva visita", nv_mode="Paciente ya registrado", nv_pid=1)
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "seguimiento" in txt or "Primera visita" in txt         # dice qué tipo de visita es
    btn(at, "Guardar").click().run()
    ok(at)
    assert at.session_state["page"] == "Ficha"
    txt = " ".join(m.value for m in at.markdown)
    assert "guardada" in txt                                        # la ficha explica qué ha pasado


def test_interfaz_paciente_carga_y_muestra_numeros_si_se_piden():
    at = fresh("Ficha", iface="paciente")
    at.run()
    ok(at)
    assert not any("%" in m.value for m in at.metric)       # sin cifras por defecto
    tg = [t for t in at.toggle if "números" in t.label]
    if tg:
        tg[0].set_value(True).run()
        ok(at)


def test_ficha_secciones_se_recuerdan():
    at = fresh("Ficha", fi_sec="¿Y si…?")
    at.run()
    ok(at)
    assert not [b for b in at.button if b.label.strip().startswith("Vista del paciente")]   # fuera de la ficha
    sl = [s_ for s_ in at.slider if s_.label.startswith("Ítem 3")]
    assert sl
    sl[0].set_value(1).run()
    ok(at)
    assert at.session_state["fi_sec"] == "¿Y si…?"                                       # no vuelve a la primera
    for sec in ["Pronóstico", "Evolución", "¿Por qué?", "Explicar"]:
        at.session_state["fi_sec"] = sec
        at.run()
        ok(at)


# ── Entrada: pantalla de carga, «¿Quién eres?» e inicio de sesión ────────
def test_entrada_pide_perfil_y_login():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    ok(at)
    assert "auth" not in at.session_state
    btn(at, "Soy del equipo clínico").click().run()
    at.text_input(key="gate_user").input("doctor")
    at.text_input(key="gate_pwd").input("mal")
    btn(at, "Entrar").click().run()
    assert "auth" not in at.session_state
    at.text_input(key="gate_pwd").input("123")
    btn(at, "Entrar").click().run()
    ok(at)
    assert at.session_state["auth"]["role"] == "clinico"


def test_cerrar_sesion_vuelve_a_la_entrada():
    at = fresh("Agenda")
    at.run()
    btn(at, "Cerrar sesión").click().run()
    ok(at)
    btn(at, "Soy del equipo clínico")   # vuelve a «¿Quién eres?»


def test_login_paciente_ve_solo_su_vista():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    btn(at, "Soy paciente").click().run()
    at.text_input(key="gate_user").input("paciente@hospital.cat")
    at.text_input(key="gate_pwd").input("123")
    btn(at, "Entrar").click().run()
    ok(at)
    assert at.session_state["auth"]["role"] == "paciente"
    assert not any(s.label == "Paciente" for s in at.selectbox)   # no puede elegir otros pacientes
    assert not any(s.label == "Menú" for s in at.button_group)     # ni entrar en la parte clínica


def test_credenciales_de_otro_perfil_no_valen():
    import acceso
    assert acceso.check("doctor", "123", "paciente") is None
    assert acceso.check("Doctor@x.cat", "123", "clinico")["role"] == "clinico"


def test_agenda_incluye_lo_de_la_unidad():
    at = fresh("Agenda")
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "Próximos 3 meses" in txt and "Gastrostomía hecha" in txt


def test_nueva_visita_paciente_nuevo_muestra_sus_datos():
    at = fresh("Nueva visita", nv_mode="Paciente nuevo")
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "Datos del paciente" in txt
    assert any(b.label.startswith("Crear paciente") for b in at.button)
    at.text_input(key="np_alias").set_value("PRUEBA-T").run()
    btn(at, "Crear paciente").click().run()
    ok(at)
    assert at.session_state["page"] == "Ficha"                     # alta + primera visita y abre su ficha


def test_pagina_modelo_y_su_boton():
    at = fresh("Pacientes")
    at.run()
    btn(at, "Modelo").click().run()                                 # botón arriba a la derecha
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "El modelo" in txt and "¿Mejor que lo publicado?" in txt  # comparaciones con su «i»
    at.session_state["md_tab"] = "Cómo aprende"                      # la sección elegida se recuerda
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "Pacientes de este hospital" in txt and "¿Mejor que lo publicado?" not in txt


def test_ficha_registrar_la_decision_y_la_lista_la_respeta():
    from pegasus import config, db
    at = fresh("Ficha")
    at.run()
    pid = at.session_state["patient_id"]
    dec = [b for b in at.button_group if b.key == f"fi_dec_{pid}"][0]
    dec.set_value("rechazada").run()
    btn(at, "Guardar decisión").click().run()
    ok(at)
    c = db.connect(config.DB_PATH)
    assert c.execute("SELECT status FROM decisions WHERE patient_id=?", (pid,)).fetchone()[0] == "rechazada"
    assert "No la quiere" in " ".join(m.value for m in at.markdown)
    at = fresh("Pacientes")
    at.run()
    ok(at)
    txt = " ".join(m.value for m in at.markdown)
    assert "Hablar de la gastrostomía" in txt or "Decisión tomada" in txt
