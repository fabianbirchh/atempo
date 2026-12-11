"""
PEGasus · la estación de trabajo del neurólogo (Streamlit).

    streamlit run app/app.py

Pantallas (docs/04_producto.md y docs/08_arquitectura.md):
  📋 Pacientes · 🧑‍⚕️ Ficha · ➕ Nueva visita · 👤 Nuevo paciente · 🧠 Modelo

Esqueleto: todo lo marcado TODO lo implementa el equipo.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import config  # noqa: E402

st.set_page_config(page_title="PEGasus", page_icon="🐴", layout="wide")

# ── Barra lateral ─────────────────────────────────────────────────────
st.sidebar.title("🐴 PEGasus")
st.sidebar.caption("Llegar a tiempo a la gastrostomía en la ELA · bitsxLaMarató 2026")
page = st.sidebar.radio(
    "Pantalla",
    ["📋 Pacientes", "🧑‍⚕️ Ficha", "➕ Nueva visita", "👤 Nuevo paciente", "🧠 Modelo"],
)
st.sidebar.divider()
st.sidebar.caption(f"Datos: **{config.DATA_SOURCE}** · Narrador: **{config.LLM_PROVIDER}**")
st.sidebar.caption("Modelo vigente: TODO (registry.list_versions)")
st.sidebar.warning("Prototipo de investigación. Apoyo a la decisión: decide el equipo médico.")

# TODO: conn = db.connect(); si la BD está vacía → db.seed_from_synthetic(conn)
# TODO: paciente seleccionado en st.session_state["patient_id"]


# ── 📋 Pacientes ──────────────────────────────────────────────────────
if page == "📋 Pacientes":
    st.header("📋 Mis pacientes")
    st.info("TODO: db.list_patients → tabla con alias, edad, meses desde el inicio, último "
            "semáforo y ventana segura; ordenada por urgencia; buscador; clic → Ficha")
    st.metric("Pacientes en zona roja en los próximos 3 meses", "TODO")

# ── 🧑‍⚕️ Ficha ─────────────────────────────────────────────────────────
elif page == "🧑‍⚕️ Ficha":
    st.header("🧑‍⚕️ Ficha del paciente")
    st.info("TODO: cabecera (alias, edad, inicio bulbar/espinal, meses desde el inicio, ΔFS)")
    st.info("TODO: control deslizante de visita (máquina del tiempo) → predict.predict_patient(at_visit_id)")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Evolución")
        st.info("TODO: viz.plot_trajectory (ALSFRS-R por dominios, FVC, peso, umbrales, eventos)")
    with col2:
        st.subheader("Pronóstico a 12 meses")
        st.info("TODO: viz.plot_risk_curves (N y R con banda de incertidumbre)")
    st.subheader("🪟 Ventana segura")
    st.info("TODO: viz.plot_safe_window + semáforo + mensaje")
    st.subheader("¿Por qué?")
    st.info("TODO: los 3 factores que más pesan")
    st.subheader("Explicar para…")
    audience = st.segmented_control("Audiencia", config.AUDIENCES, default="medico")
    language = st.segmented_control("Idioma", config.LANGUAGES, default="es")
    st.info("TODO: explain.build_payload → narrator.narrate → mostrar texto + proveedor usado")
    with st.expander("🔮 ¿Y si…? (simulador)"):
        st.info("TODO: sliders de ítem 3, FVC, peso → predict.what_if")

# ── ➕ Nueva visita ───────────────────────────────────────────────────
elif page == "➕ Nueva visita":
    st.header("➕ Nueva visita")
    with st.form("nueva_visita"):
        st.date_input("Fecha de la visita")
        st.subheader("ALSFRS-R")
        st.info("TODO: 12 selectores 0–4 (con 5a/5b) agrupados por dominio")
        st.subheader("Respiración y nutrición")
        st.number_input("FVC (% del teórico)", 0.0, 150.0, step=1.0)
        st.number_input("Peso (kg)", 20.0, 200.0, step=0.1)
        submitted = st.form_submit_button("Guardar y calcular pronóstico")
    if submitted:
        st.info("TODO: validar (aviso 5a→5b, caída de FVC > 10) → db.add_visit → "
                "predict.predict_patient → mostrar el cambio respecto a la visita anterior")

# ── 👤 Nuevo paciente ─────────────────────────────────────────────────
elif page == "👤 Nuevo paciente":
    st.header("👤 Nuevo paciente")
    with st.form("nuevo_paciente"):
        st.text_input("Alias (no uséis nombres reales)")
        st.selectbox("Sexo", ["Mujer", "Hombre"])
        st.number_input("Año de nacimiento", 1920, 2010, 1965)
        st.date_input("Inicio de síntomas")
        st.date_input("Diagnóstico")
        st.radio("Inicio", ["Espinal", "Bulbar"], horizontal=True)
        st.checkbox("Toma riluzol")
        created = st.form_submit_button("Crear paciente")
    if created:
        st.info("TODO: db.add_patient → ir a Nueva visita")

# ── 🧠 Modelo ─────────────────────────────────────────────────────────
else:
    st.header("🧠 Modelo")
    st.subheader("Versión vigente e historial")
    st.info("TODO: registry.list_versions (versión, fecha, estado, C-index, Brier)")
    st.subheader("Métricas clínicas (no accuracy)")
    st.info("TODO: C-index y AUC a 3/6/12 m · gráfico de calibración · curva de decisión · "
            "sensibilidad/especificidad/VPP/VPN en el umbral del semáforo")
    st.subheader("Variables del modelo")
    st.info("TODO: model.summary() → hazard ratio con IC 95 % (forest plot)")
    st.subheader("🔄 Modelo adaptativo")
    st.info("TODO: retrain.detect_drift · botón 'Reentrenar con los datos nuevos' → "
            "candidato vs. vigente → retrain.passes_quality_gate → botón 'Promover' (registry.promote)")
