"""
Atempo · la estación de trabajo del neurólogo (Streamlit).

    streamlit run app/app.py

Pantallas (docs/04_producto.md y docs/08_arquitectura.md):
  📋 Pacientes · 🧑‍⚕️ Ficha · ➕ Nueva visita · 👤 Nuevo paciente · 🧠 Modelo

La primera vez entrena el modelo con los datos sintéticos (~15 s) y precarga
pacientes de demo SINTÉTICOS que el modelo no vio al entrenar.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import config, db, explain, features, narrator, predict, registry, retrain, viz  # noqa: E402

DPM = config.DAYS_PER_MONTH
LIGHT_ICON = {"rojo": "🔴", "amarillo": "🟡", "verde": "🟢", "gris": "⚪", None: "·"}
LIGHT_ORDER = {"rojo": 0, "amarillo": 1, "verde": 2, "gris": 3}
PAGES = ["📋 Pacientes", "🧑‍⚕️ Ficha", "➕ Nueva visita", "👤 Nuevo paciente", "🧠 Modelo"]

BRAND = Path(__file__).resolve().parents[1] / "assets" / "brand"
st.set_page_config(page_title="Atempo", page_icon=str(BRAND / "atempo-favicon.svg"), layout="wide")


# ── Estado, BD y modelo ───────────────────────────────────────────────
@st.cache_resource
def get_conn():
    return db.connect()


@st.cache_resource
def get_bundle(version: str):
    return registry.load_version(version)


def ensure_ready(conn):
    """Primera ejecución: entrena un modelo con datos sintéticos y precarga pacientes demo."""
    if registry.active_version() is None:
        with st.spinner("Primera ejecución: entrenando el modelo con datos sintéticos…"):
            lm = retrain.landmarks_for_source("synthetic")
            model, metrics = retrain.train_and_evaluate(lm, "synthetic", verbose=False)
            v = registry.save_version(model, metrics, {"data_source": "synthetic", "origin": "app"})
            registry.promote(v)
    bundle = get_bundle(registry.active_version())
    if db.list_patients(conn).empty:
        with st.spinner("Precargando pacientes de demo (sintéticos)…"):
            db.seed_from_synthetic(conn, test_subjects=bundle[1].get("test_subjects"))
            predict.predict_all(conn, bundle)
    return bundle


def go(page: str, patient_id=None):
    if patient_id is not None:
        st.session_state["patient_id"] = int(patient_id)
    st.session_state["nav_to"] = page
    st.rerun()


conn = get_conn()
bundle = ensure_ready(conn)
model, metrics, meta = bundle

if "nav_to" in st.session_state:
    st.session_state["page"] = st.session_state.pop("nav_to")

# ── Barra lateral ─────────────────────────────────────────────────────
st.logo(str(BRAND / "atempo-logo.svg"), size="large", icon_image=str(BRAND / "atempo-mark.svg"))
st.sidebar.caption("**Comer y respirar, a tiempo.** El momento justo para la gastrostomía en la ELA · bitsxLaMarató 2026")
page = st.sidebar.radio("Pantalla", PAGES, key="page")
patients = db.list_patients(conn)
if "patient_id" not in st.session_state and len(patients):
    st.session_state["patient_id"] = int(patients["patient_id"].iloc[0])
st.sidebar.divider()
st.sidebar.caption(f"Modelo vigente: **{meta['version']}** · entrenado con **{metrics.get('data_source')}**  \n"
                   f"C-index nutrición {metrics['models']['main']['N']['c_index']:.2f} · "
                   f"respiración {metrics['models']['main']['R']['c_index']:.2f}")
st.sidebar.caption(f"Narrador: **{config.LLM_PROVIDER}**")
safe_risk = st.sidebar.slider(
    "Ventana segura: se cierra cuando el riesgo de VNI llega al…", 0.10, 0.50, config.SAFE_WINDOW_R_RISK, 0.05,
    format="%.2f", help="Supuesto clínico ajustable (por defecto 25 %). Cambia la ventana segura y el semáforo "
    "de la ficha; la lista de pacientes usa el valor por defecto.")
harm_ratio = st.sidebar.select_slider(
    "Llegar tarde a la gastrostomía es … veces peor que plantearla antes de tiempo",
    options=[1, 2, 3, 4, 6, 9], value=int(metrics.get("harm_ratio", config.HARM_RATIO)),
    help="Supuesto clínico explícito (por defecto 4). Fija el umbral del semáforo: umbral = 1 / (1 + N). "
    "Con 4, el semáforo se pone en rojo si el riesgo de sonda a 6 meses llega al 20 %. "
    "Subirlo = avisar antes, a cambio de más falsas alarmas.")
st.sidebar.caption(f"Umbral del semáforo: riesgo de sonda a 6 meses ≥ **{config.threshold_from_harm(harm_ratio):.0%}**")
st.sidebar.warning("Prototipo de investigación con datos sintéticos. Apoyo a la decisión: decide el equipo médico.")


def patient_selector(label="Paciente"):
    opts = patients.set_index("patient_id")["alias"].to_dict()
    if not opts:
        st.info("No hay pacientes. Cread uno en 👤 Nuevo paciente.")
        st.stop()
    cur = st.session_state.get("patient_id")
    ids = list(opts)
    pid = st.selectbox(label, ids, index=ids.index(cur) if cur in ids else 0,
                       format_func=lambda i: f"{LIGHT_ICON.get(patients.set_index('patient_id').loc[i, 'traffic_light'])} {opts[i]}")
    st.session_state["patient_id"] = int(pid)
    return int(pid)


def fmt_window(w, has_r=False):
    if has_r:
        return "ya usa VNI"
    if w is None or pd.isna(w):
        return "> 12 meses"
    return f"≈ {w:.0f} meses"


# ── 📋 Pacientes ──────────────────────────────────────────────────────
if page == "📋 Pacientes":
    st.header("📋 Mis pacientes")
    p = patients.copy()
    p["orden"] = p["traffic_light"].map(LIGHT_ORDER).fillna(9)
    p = p.sort_values(["orden", "safe_window_months", "p_n_6m"], ascending=[True, True, False], na_position="last")

    c = st.columns(4)
    c[0].metric("🔴 Plantear gastrostomía", int((p["traffic_light"] == "rojo").sum()))
    c[1].metric("🟡 Vigilar", int((p["traffic_light"] == "amarillo").sum()))
    c[2].metric("🟢 Seguimiento habitual", int((p["traffic_light"] == "verde").sum()))
    c[3].metric("⚪ Ya con sonda", int((p["traffic_light"] == "gris").sum()))

    q = st.text_input("Buscar por alias", placeholder="P-0…")
    if q:
        p = p[p["alias"].str.contains(q, case=False)]
    today = date.today()
    view = pd.DataFrame({
        "": p["traffic_light"].map(LIGHT_ICON),
        "Alias": p["alias"],
        "Edad": today.year - p["birth_year"],
        "Inicio": p["onset_site"],
        "Visitas": p["n_visits"],
        "Última visita": p["last_visit"],
        "Sonda a 6 m": (100 * p["p_n_6m"]).round(0),
        "VNI a 6 m": (100 * p["p_r_6m"]).round(0),
        "Resp. antes que deglución": (100 * p["p_r_before_n"]).round(0),
        "Ventana segura (meses)": p["safe_window_months"].round(1),
        "Modelo": p["model_version"],
    })
    st.caption("Ordenados por urgencia. Selecciona una fila para abrir la ficha. Riesgos en %.")
    ev = st.dataframe(view, hide_index=True, on_select="rerun", selection_mode="single-row",
                      column_config={"Sonda a 6 m": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d %%"),
                                     "VNI a 6 m": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d %%"),
                                     "Resp. antes que deglución": st.column_config.NumberColumn(format="%d %%")})
    if ev.selection.rows:
        go("🧑‍⚕️ Ficha", p["patient_id"].iloc[ev.selection.rows[0]])

# ── 🧑‍⚕️ Ficha ─────────────────────────────────────────────────────────
elif page == "🧑‍⚕️ Ficha":
    st.header("🧑‍⚕️ Ficha del paciente")
    pid = patient_selector()
    hist = db.get_patient_history(conn, pid)
    pt = hist["patient"]
    frames = db.history_to_frames(hist)
    if frames["alsfrs"].empty:
        st.info("Este paciente aún no tiene visitas.")
        if st.button("➕ Añadir la primera visita"):
            go("➕ Nueva visita", pid)
        st.stop()

    dates = frames["dates"]
    idx = st.select_slider("🕰️ Máquina del tiempo: ver el pronóstico tal como habría salido en la visita…",
                           options=list(range(len(dates))), value=len(dates) - 1,
                           format_func=lambda i: f"{i + 1} · {dates[i]}")
    is_last = idx == len(dates) - 1
    res = predict.predict_from_frames(model, metrics, frames, idx, safe_risk, harm_ratio)
    res["model"] = {"version": meta["version"], "c_index_N": metrics["models"]["main"]["N"]["c_index"]}
    prev = predict.predict_from_frames(model, metrics, frames, idx - 1, safe_risk, harm_ratio) if idx > 0 else None
    pr, f = res["prediction"], res["features"]

    # Cabecera
    a = frames["alsfrs"]
    st.caption(f"**{pt['alias']}** · {'mujer' if pt['sex'] == 'F' else 'hombre'} · inicio "
               f"{pt['onset_site'] or '—'} · {'con' if pt['riluzole'] else 'sin'} riluzol · {len(dates)} visitas")
    c = st.columns(4)
    c[0].metric("Edad", f"{f['age']:.0f}" if pd.notna(f["age"]) else "—")
    c[1].metric("Meses desde el inicio", f"{f['months_since_onset']:.0f}" if pd.notna(f["months_since_onset"]) else "—")
    c[2].metric("ALSFRS-R", f"{a['total48'].iloc[idx]:.0f}/48",
                None if idx == 0 else f"{a['total48'].iloc[idx] - a['total48'].iloc[idx - 1]:+.0f}")
    c[3].metric("ΔFS (puntos/mes)", f"{f['dfs']:.2f}" if pd.notna(f["dfs"]) else "—")
    if not is_last:
        st.info(f"🕰️ Estás viendo la visita {idx + 1} de {len(dates)}. En el gráfico de evolución, lo que hay a la "
                "derecha de la línea «hoy» es lo que pasó DESPUÉS: compáralo con lo que predecía el modelo.")

    # Semáforo
    light = pr["traffic_light"]
    box = {"rojo": st.error, "amarillo": st.warning, "verde": st.success, "gris": st.info}[light]
    box(f"{LIGHT_ICON[light]} **{pr['message']}**")

    k = st.columns(4)
    d = lambda key: None if prev is None else f"{100 * (pr[key] - prev['prediction'][key]):+.0f} pp"  # noqa: E731
    k[0].metric("Necesitar sonda a 6 meses", f"{100 * pr['p_n_6m']:.0f} %", d("p_n_6m"), delta_color="inverse")
    k[1].metric("Criterios de VNI a 6 meses", f"{100 * pr['p_r_6m']:.0f} %", d("p_r_6m"), delta_color="inverse")
    k[2].metric("Respiración antes que deglución", f"{100 * pr['p_r_before_n']:.0f} %")
    k[3].metric("🪟 Ventana segura", fmt_window(pr["safe_window_months"], pr["has_r"]))
    st.plotly_chart(viz.plot_safe_window(pr["safe_window_months"], light, has_niv=pr["has_r"]))
    st.caption(f"Ventana segura: meses hasta que el riesgo de cumplir criterios de VNI llega al "
               f"{safe_risk:.0%} (ajustable en la barra lateral). Antes de ese punto la gastrostomía es más segura.")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Evolución")
        a = a.assign(months=a["day"] / DPM)
        fv = frames["fvc"].assign(months=frames["fvc"]["day"] / DPM)
        wt = frames["weight"].assign(months=frames["weight"]["day"] / DPM)
        n_rows = a[(a["q3"] <= config.N_SWALLOW_MAX) | a["has_q5b"]]
        r_rows = a[a["r3"] <= config.R_RESP_INSUF_MAX]
        evs = {"N": n_rows["months"].min() if len(n_rows) else None,
               "R": r_rows["months"].min() if len(r_rows) else None}
        for _, o in hist["outcomes"].iterrows():
            key = {"PEG": "N", "NIV": "R", "death": "D"}[o["event_type"]]
            evs[key] = (pd.to_datetime(o["event_date"]) - frames["t0"]).days / DPM
        fig = viz.plot_trajectory(a, fv, wt, evs)
        if not is_last:
            fig.add_vline(x=a["months"].iloc[idx], line=dict(color="#111827", width=2),
                          annotation_text="hoy", annotation_position="top left")
        st.plotly_chart(fig)
    with col2:
        st.subheader("Pronóstico a 12 meses")
        cv = res["curves"]
        st.plotly_chart(viz.plot_risk_curves(cv["months"], cv["N"], cv["R"],
                                             None if prev is None else prev["curves"]["N"],
                                             None if prev is None else prev["curves"]["R"]))
        st.caption("Incidencia acumulada con riesgos competitivos (el fallecimiento compite con ambos eventos). "
                   "Líneas punteadas: pronóstico de la visita anterior.")
        st.subheader("¿Por qué?")
        for ev_key, name in [("N", "Nutrición"), ("R", "Respiración")]:
            items = res["top_factors"][ev_key]
            if items:
                st.markdown(f"**{name}**")
                for tf in items:
                    arrow = "⬆️ aumenta" if tf["direction"] == "+" else "⬇️ reduce"
                    st.markdown(f"- {explain.factor_text(tf)} → {arrow} el riesgo")

    st.subheader("💬 Explicar para…")
    e1, e2 = st.columns([1, 1])
    audience = e1.radio("Audiencia", config.AUDIENCES, horizontal=True,
                                    format_func=lambda x: {"medico": "🩺 Médico", "paciente": "🙂 Paciente",
                                                           "familia": "👪 Familia"}[x])
    language = e2.radio("Idioma", config.LANGUAGES, horizontal=True,
                                    format_func=lambda x: {"es": "Castellano", "ca": "Català"}[x])
    payload = explain.build_payload(pt, res, audience or "medico", language or "es")
    key = ("narr", pid, idx, audience, language, meta["version"])
    if key not in st.session_state:
        with st.spinner("Redactando…"):
            st.session_state[key] = narrator.narrate(payload)
    text, used = st.session_state[key]
    st.markdown(text)
    st.caption(f"Redactado con: {used}. El narrador solo recibe la salida del modelo (sin datos identificativos) "
               "y no puede añadir cifras: si lo hace, se usan las plantillas.")
    with st.expander("Ver el JSON que recibe el narrador"):
        st.json(payload)
    st.download_button("⬇️ Descargar informe (texto)", data=f"Atempo · {pt['alias']} · visita {dates[idx]}\n\n{text}\n",
                       file_name=f"pegasus_{pt['alias']}_{dates[idx]}.md")

    with st.expander("🔮 ¿Y si…? Simulador de la próxima visita"):
        last = hist["visits"].iloc[idx]
        s1, s2, s3, s4 = st.columns(4)
        ahead = s1.slider("Dentro de (meses)", 1, 6, 3)
        q3 = s2.slider("Ítem 3 (deglución)", 0, 4, int(last["q3"]) if pd.notna(last["q3"]) else 4)
        fvc0 = float(last["fvc_pct"]) if pd.notna(last["fvc_pct"]) else 80.0
        fvc = s3.slider("FVC (%)", 20, 120, int(round(fvc0)))
        w0 = float(last["weight_kg"]) if pd.notna(last["weight_kg"]) else 70.0
        wkg = s4.slider("Peso (kg)", 30.0, 130.0, round(w0, 1), 0.5)
        h2 = {**hist, "visits": hist["visits"].iloc[: idx + 1]}
        sim = predict.predict_from_frames(model, metrics, db.history_to_frames({
            **h2, "visits": pd.concat([h2["visits"], h2["visits"].iloc[[-1]].assign(
                visit_id=-1, q3=q3, fvc_pct=fvc, weight_kg=wkg,
                visit_date=(pd.to_datetime(h2["visits"]["visit_date"].iloc[-1])
                            + pd.Timedelta(days=round(ahead * DPM))).strftime("%Y-%m-%d"))], ignore_index=True)}), safe_risk=safe_risk, harm_ratio=harm_ratio)
        sp = sim["prediction"]
        m = st.columns(4)
        m[0].metric("Sonda a 6 m", f"{100 * sp['p_n_6m']:.0f} %", f"{100 * (sp['p_n_6m'] - pr['p_n_6m']):+.0f} pp", delta_color="inverse")
        m[1].metric("VNI a 6 m", f"{100 * sp['p_r_6m']:.0f} %", f"{100 * (sp['p_r_6m'] - pr['p_r_6m']):+.0f} pp", delta_color="inverse")
        m[2].metric("Semáforo", f"{LIGHT_ICON[sp['traffic_light']]} {sp['traffic_light']}")
        m[3].metric("Ventana segura", fmt_window(sp["safe_window_months"], sp["has_r"]))
        st.caption("Visita hipotética: no se guarda nada.")

    with st.expander("📝 Registrar lo que ha pasado (alimenta el modelo adaptativo)"):
        with st.form("outcome"):
            o1, o2 = st.columns(2)
            et = o1.selectbox("Evento", ["PEG", "NIV", "death"],
                              format_func=lambda x: {"PEG": "Gastrostomía colocada", "NIV": "Inicio de VNI",
                                                     "death": "Fallecimiento"}[x])
            ed = o2.date_input("Fecha", value=date.today())
            if st.form_submit_button("Guardar"):
                db.add_outcome(conn, pid, et, ed)
                st.success("Guardado. Se usará al reentrenar (🧠 Modelo).")
        if len(hist["outcomes"]):
            st.dataframe(hist["outcomes"][["event_type", "event_date", "source"]], hide_index=True)

# ── ➕ Nueva visita ───────────────────────────────────────────────────
elif page == "➕ Nueva visita":
    st.header("➕ Nueva visita")
    pid = patient_selector()
    hist = db.get_patient_history(conn, pid)
    v = hist["visits"]
    last = v.iloc[-1] if len(v) else None
    dflt = lambda k, d=4: int(last[k]) if last is not None and pd.notna(last[k]) else d  # noqa: E731
    if last is not None:
        st.caption(f"Valores precargados de la última visita ({last['visit_date']}). Cambia lo que haya cambiado.")

    peg = st.toggle("Ya lleva gastrostomía (se puntúa el ítem 5b en lugar del 5a)",
                    value=bool(last is not None and pd.notna(last["q5b"])))
    with st.form("nueva_visita"):
        vdate = st.date_input("Fecha de la visita", value=date.today())
        st.subheader("ALSFRS-R")
        g = st.columns(4)
        sel = lambda col, label, k: col.select_slider(label, options=[0, 1, 2, 3, 4], value=dflt(k))  # noqa: E731
        g[0].markdown("**Bulbar**")
        q1 = sel(g[0], "1 · Habla", "q1")
        q2 = sel(g[0], "2 · Salivación", "q2")
        q3 = sel(g[0], "3 · Deglución", "q3")
        g[1].markdown("**Motor fino**")
        q4 = sel(g[1], "4 · Escritura", "q4")
        q5 = sel(g[1], "5b · Manejo de utensilios (con PEG)" if peg else "5a · Cortar comida",
                 "q5b" if peg and last is not None and pd.notna(last["q5b"]) else "q5a")
        q6 = sel(g[1], "6 · Vestido e higiene", "q6")
        g[2].markdown("**Motor grueso**")
        q7 = sel(g[2], "7 · Girarse en la cama", "q7")
        q8 = sel(g[2], "8 · Caminar", "q8")
        q9 = sel(g[2], "9 · Subir escaleras", "q9")
        g[3].markdown("**Respiratorio**")
        r1 = sel(g[3], "10 · Disnea", "r1_dyspnea")
        r2 = sel(g[3], "11 · Ortopnea", "r2_orthopnea")
        r3 = sel(g[3], "12 · Insuficiencia respiratoria", "r3_resp_insufficiency")
        st.subheader("Respiración y nutrición")
        n1, n2 = st.columns(2)
        fvc = n1.number_input("FVC (% del teórico)", 0.0, 150.0,
                              float(last["fvc_pct"]) if last is not None and pd.notna(last["fvc_pct"]) else 80.0, 1.0)
        wkg = n2.number_input("Peso (kg)", 20.0, 200.0,
                              float(last["weight_kg"]) if last is not None and pd.notna(last["weight_kg"]) else 70.0, 0.1)
        notes = st.text_input("Notas (opcional, sin datos identificativos)")
        submitted = st.form_submit_button("💾 Guardar y calcular pronóstico", type="primary")

    if submitted:
        warn = []
        if last is not None and pd.notna(last["fvc_pct"]) and last["fvc_pct"] - fvc > 10:
            warn.append(f"La FVC ha caído {last['fvc_pct'] - fvc:.0f} puntos desde la última visita.")
        if peg and last is not None and pd.isna(last["q5b"]):
            warn.append("Paso de 5a a 5b: se registra que ya lleva gastrostomía.")
        if q3 <= config.N_SWALLOW_MAX:
            warn.append("Ítem 3 ≤ 1: ya necesita sonda para alimentarse.")
        before = None if hist["predictions"].empty else hist["predictions"].iloc[-1]
        try:
            vid = db.add_visit(conn, pid, visit_date=vdate, q1=q1, q2=q2, q3=q3, q4=q4,
                               q5a=None if peg else q5, q5b=q5 if peg else None, q6=q6, q7=q7, q8=q8, q9=q9,
                               r1_dyspnea=r1, r2_orthopnea=r2, r3_resp_insufficiency=r3,
                               fvc_pct=fvc, weight_kg=wkg, notes=notes or None)
        except ValueError as e:
            st.error(str(e))
            st.stop()
        for w in warn:
            st.warning(w)
        out = predict.predict_patient(conn, pid, model_bundle=bundle, safe_risk=safe_risk, harm_ratio=harm_ratio)
        p2 = out["prediction"]
        st.success("Visita guardada y pronóstico recalculado con toda la historia del paciente.")
        c = st.columns(3)
        if before is not None:
            c[0].metric("Semáforo", f"{LIGHT_ICON[p2['traffic_light']]} {p2['traffic_light']}",
                        f"antes: {before['traffic_light']}", delta_color="off")
            c[1].metric("Sonda a 6 m", f"{100 * p2['p_n_6m']:.0f} %", f"{100 * (p2['p_n_6m'] - before['p_n_6m']):+.0f} pp",
                        delta_color="inverse")
            c[2].metric("VNI a 6 m", f"{100 * p2['p_r_6m']:.0f} %", f"{100 * (p2['p_r_6m'] - before['p_r_6m']):+.0f} pp",
                        delta_color="inverse")
        else:
            c[0].metric("Semáforo", f"{LIGHT_ICON[p2['traffic_light']]} {p2['traffic_light']}")
            c[1].metric("Sonda a 6 m", f"{100 * p2['p_n_6m']:.0f} %")
            c[2].metric("VNI a 6 m", f"{100 * p2['p_r_6m']:.0f} %")
        st.info(p2["message"])
        st.session_state["patient_id"] = pid
        st.button("Ver la ficha →", on_click=lambda: st.session_state.update(nav_to="🧑‍⚕️ Ficha"))

# ── 👤 Nuevo paciente ─────────────────────────────────────────────────
elif page == "👤 Nuevo paciente":
    st.header("👤 Nuevo paciente")
    st.caption("Solo un alias: nunca el nombre ni el número de historia clínica.")
    with st.form("nuevo_paciente"):
        alias = st.text_input("Alias", placeholder="p. ej. N-001")
        c = st.columns(3)
        sex = c[0].selectbox("Sexo", ["F", "M"], format_func=lambda x: {"F": "Mujer", "M": "Hombre"}[x])
        by = c[1].number_input("Año de nacimiento", 1920, 2010, 1962)
        site = c[2].radio("Inicio", ["espinal", "bulbar"], horizontal=True, format_func=str.capitalize)
        c = st.columns(3)
        onset = c[0].date_input("Inicio de síntomas", value=date(date.today().year - 1, 1, 15))
        diag = c[1].date_input("Diagnóstico", value=date(date.today().year - 1, 7, 1))
        height = c[2].number_input("Talla (cm)", 120, 220, 168)
        ril = st.checkbox("Toma riluzol", value=True)
        created = st.form_submit_button("Crear paciente", type="primary")
    if created:
        try:
            if diag < onset:
                raise ValueError("El diagnóstico no puede ser anterior al inicio de síntomas")
            pid = db.add_patient(conn, alias, sex, int(by), onset, diag, site, ril, float(height))
        except (ValueError, Exception) as e:  # noqa: BLE001 — alias repetido, fechas…
            st.error(f"No se ha podido crear: {e}")
            st.stop()
        st.success(f"Paciente {alias} creado. Ahora registra su primera visita.")
        go("➕ Nueva visita", pid)

# ── 🧠 Modelo ─────────────────────────────────────────────────────────
else:
    st.header("🧠 Modelo")
    st.caption("El modelo es la parte que predice. El narrador (LLM) no sabe nada de medicina: solo redacta lo que sale de aquí.")

    st.subheader("Versión vigente e historial")
    vers = pd.DataFrame(registry.list_versions())
    st.dataframe(vers[["version", "status", "created_at", "data_source", "origin", "c_index_N", "c_index_R",
                       "brier_N_6m", "brier_R_6m"]].round(3), hide_index=True)

    st.subheader("Métricas clínicas en pacientes que el modelo no vio (no accuracy)")
    st.dataframe(retrain.results_table(metrics).round(3), hide_index=True)
    fv = metrics["models"]["first_visit"]
    st.caption(f"Solo primera visita (comparación justa con un modelo «de una vez») · C-index nutrición: "
               f"Atempo {fv['main_N_c']:.3f} · Lizio 2026 {fv['lizio_N_c']:.3f} · línea base {fv['baseline_N_c']:.3f}. "
               f"Entrenamiento: {metrics['n_train_patients']} pacientes · prueba: {metrics['n_test_patients']}.")
    if metrics.get("data_source") == "synthetic":
        st.warning("Métricas con datos SINTÉTICOS: son optimistas. Las reales salen de entrenar con PRO-ACT en local.")

    hr = metrics.get("harm_ratio", config.HARM_RATIO)
    st.markdown(f"**Semáforo**: umbral por relación de daños — *llegar tarde a la gastrostomía es {hr:g} veces peor "
                f"que plantearla antes de tiempo* → umbral = 1 / (1 + {hr:g}) = "
                f"{config.threshold_from_harm(hr):.0%}. Medido en prueba:")
    st.dataframe(pd.DataFrame(metrics["at_threshold"]).T.round(3))
    if metrics.get("harm_ratio_table"):
        st.caption("Sonda (N) a 6 meses con otras relaciones de daños (más alta = avisa antes, más falsas alarmas):")
        st.dataframe(pd.DataFrame(metrics["harm_ratio_table"]["N"]).round(3), hide_index=True)

    ev_sel = st.radio("Evento", ["N", "R"], horizontal=True,
                                  format_func=lambda x: {"N": "Nutrición (sonda)", "R": "Respiración (VNI)"}[x]) or "N"
    h_sel = st.radio("Horizonte", config.HORIZONS_MONTHS, index=1, horizontal=True, format_func=lambda x: f"{x} meses")
    g1, g2 = st.columns(2)
    g1.plotly_chart(viz.plot_calibration(pd.DataFrame(metrics["calibration"][f"{ev_sel}_{h_sel}m"]),
                                         f"Calibración a {h_sel} meses"))
    g2.plotly_chart(viz.plot_decision_curve(pd.DataFrame(metrics["decision_curve"][f"{ev_sel}_6m"]),
                                            "Curva de decisión a 6 meses"))

    st.subheader("Variables que eligió el modelo (LASSO) y su efecto")
    summ = pd.DataFrame(metrics["summary"])
    st.plotly_chart(viz.plot_forest(summ, ev_sel))
    st.dataframe(summ[summ["evento"] == ev_sel][["descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "p", "HR_por_DE"]]
                 .round(3), hide_index=True)

    st.subheader("🔄 Modelo adaptativo")
    st.markdown("1. **Cada visita** actualiza el pronóstico con toda la historia (automático).  \n"
                "2. **Recalibración** con los resultados de este hospital.  \n"
                "3. **Reentreno**: candidato evaluado en los mismos pacientes de prueba → puerta de calidad → "
                "promoción con aprobación humana.")
    local = retrain.app_landmarks(conn)
    drift = retrain.detect_drift(metrics.get("train_feature_stats", {}), local)
    if len(drift):
        st.markdown("**¿Se parecen mis pacientes a los de entrenamiento?** (diferencia de medias estandarizada)")
        st.dataframe(drift.round(2), hide_index=True)
    with_out = retrain.collect_training_data(conn)
    st.caption(f"Pacientes de la app con algún evento conocido: {with_out['subject_id'].nunique() if len(with_out) else 0}")

    b1, b2, b3 = st.columns(3)
    if b1.button("🧪 Entrenar candidato con los datos nuevos"):
        with st.spinner("Reentrenando…"):
            base_lm = retrain.landmarks_for_source(metrics.get("data_source", "synthetic"))
            cand, cm = retrain.train_candidate(base_lm, with_out, metrics.get("data_source", "synthetic"),
                                               penalizer=metrics.get("penalizer"))
            v = registry.save_version(cand, cm, {"data_source": metrics.get("data_source"), "origin": "app (reentreno)",
                                                 "app_patients": int(with_out["subject_id"].nunique()) if len(with_out) else 0})
        ok, msg = retrain.passes_quality_gate(cm, metrics)
        st.session_state["candidate"] = (v, ok, msg)
    if "candidate" in st.session_state:
        v, ok, msg = st.session_state["candidate"]
        (st.success if ok else st.error)(f"Candidato {v}: {msg}")
        if ok and b2.button(f"✅ Promover {v} (aprobación humana)"):
            registry.promote(v)
            n = predict.predict_all(conn, get_bundle(v))
            del st.session_state["candidate"]
            st.success(f"{v} es el modelo vigente. Recalculados {n} pacientes.")
            st.rerun()
    if b3.button("↩️ Volver a la versión anterior"):
        r = registry.rollback()
        if r:
            predict.predict_all(conn, get_bundle(r))
            st.rerun()
        else:
            st.info("No hay ninguna versión anterior.")
