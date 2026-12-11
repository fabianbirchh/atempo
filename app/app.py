"""
PEGasus · interfaz (Streamlit).  Ejecutar:  streamlit run app/app.py

Esqueleto de las vistas (ver docs/04_producto.md). Todo lo marcado TODO lo
implementa el equipo.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

st.set_page_config(page_title="PEGasus", page_icon="🐴", layout="wide")

st.sidebar.title("🐴 PEGasus")
st.sidebar.caption("Llegar a tiempo a la gastrostomía en la ELA · bitsxLaMarató 2026")
view = st.sidebar.radio("Vista", ["Consulta (neurólogo)", "Paciente y familia", "Unidad"])
st.sidebar.warning("Prototipo de investigación. No sustituye el criterio clínico.")

# TODO: selector de paciente (datos sintéticos en la demo)
# TODO: control deslizante de visita ("máquina del tiempo")

if view == "Consulta (neurólogo)":
    st.header("Consulta")
    st.info("TODO: cabecera del paciente (edad, inicio, meses desde el inicio, ΔFS)")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Evolución")
        st.info("TODO: viz.plot_trajectory")
    with col2:
        st.subheader("Riesgo en los próximos 12 meses")
        st.info("TODO: viz.plot_risk_curves")
    st.subheader("🪟 Ventana segura")
    st.info("TODO: viz.plot_safe_window + semáforo + mensaje")
    st.subheader("¿Por qué?")
    st.info("TODO: los 3 factores que más pesan, en frases")

elif view == "Paciente y familia":
    st.header("Cómo estás y qué puede venir")
    st.info("TODO: lenguaje claro, sin porcentajes alarmantes (docs/04_producto.md, docs/05_etica.md)")
    st.subheader("Prepara tu próxima visita")
    st.info("TODO: preguntas sugeridas")

else:
    st.header("Unidad de ELA")
    st.info("TODO: lista de pacientes ordenada por urgencia de la ventana segura")
