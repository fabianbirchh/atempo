"""
Atempo · la estación de trabajo del neurólogo (Streamlit).

    streamlit run app/app.py

Pantallas (docs/04_producto.md y docs/08_arquitectura.md):
  📋 Pacientes · 🧑‍⚕️ Ficha · ➕ Nueva visita · 👤 Nuevo paciente · 🧠 Modelo

La primera vez entrena el modelo con los datos sintéticos (~15 s) y precarga
pacientes de demo SINTÉTICOS que el modelo no vio al entrenar.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as pgo
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import acceso  # noqa: E402
import agenda  # noqa: E402
import ui  # noqa: E402
import vista_paciente  # noqa: E402
from pegasus import config, db, explain, features, narrator, predict, registry, retrain, viz  # noqa: E402
from pegasus import evaluate as E  # noqa: E402

# Streamlit no recarga los módulos importados: así los cambios de la interfaz se ven sin reiniciar
import importlib  # noqa: E402
from pegasus import events as _events  # noqa: E402
for _m in (config, _events, predict, ui, agenda, viz, vista_paciente, acceso):
    importlib.reload(_m)

DPM = config.DAYS_PER_MONTH
LIGHT_ICON = {"rojo": "🔴", "amarillo": "🟡", "verde": "🟢", "gris": "⚪", None: "·"}
LIGHT_ORDER = {"rojo": 0, "amarillo": 1, "verde": 2, "gris": 3}
NAV = ["Agenda", "Pacientes", "Nueva visita"]          # menú de arriba
PAGES = NAV + ["Ficha", "Nuevo paciente"]               # Ficha y Nuevo paciente cuelgan de Pacientes
PAGE_ICON = {"Agenda": "▦", "Unidad": "◔", "Pacientes": "◫", "Ficha": "◉", "Nueva visita": "＋", "Nuevo paciente": "◌", "Modelo": "◈"}

BRAND = Path(__file__).resolve().parents[1] / "assets" / "brand"
st.set_page_config(page_title="Atempo", page_icon=str(BRAND / "atempo-favicon.svg"), layout="wide",
                   initial_sidebar_state="expanded")
ui.inject_css()
auth = acceso.gate()  # pantalla de carga, «¿Quién eres?» e inicio de sesión (demo)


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
HARM_DEFAULT = int(metrics.get("harm_ratio", config.HARM_RATIO))

if "nav_to" in st.session_state:
    st.session_state["page"] = st.session_state.pop("nav_to")
if "iface_to" in st.session_state:
    st.session_state["iface"] = st.session_state.pop("iface_to")

# Enlaces del calendario: ?d=AAAA-MM-DD (elegir día) · ?pid=N (abrir ficha)
_qp = st.query_params
if "d" in _qp:
    try:
        st.session_state["agenda_day"] = date.fromisoformat(_qp["d"])
    except ValueError:
        pass
    st.session_state["page"] = "Agenda"
    del st.query_params["d"]
if "pid" in _qp:
    st.session_state.update(patient_id=int(_qp["pid"]), page="Ficha")
    del st.query_params["pid"]

# ── Barra superior (sustituye a la barra lateral) ─────────────────────
patients = db.list_patients(conn)
if "patient_id" not in st.session_state and len(patients):
    st.session_state["patient_id"] = int(patients["patient_id"].iloc[0])
IS_PATIENT = auth["role"] == "paciente"
iface = "paciente" if IS_PATIENT else st.session_state.setdefault("iface", "clinico")
if st.session_state.get("page") not in PAGES:
    st.session_state["page"] = "Agenda"
st.session_state["nav"] = {"Ficha": "Pacientes", "Nuevo paciente": "Pacientes"}.get(st.session_state["page"],
                                                                                 st.session_state["page"])


def _on_nav():
    v = st.session_state.get("nav")
    if v:
        st.session_state["page"] = v
    elif st.session_state["page"] in ("Ficha", "Nuevo paciente"):   # volver a pulsar «Pacientes» = volver a la lista
        st.session_state["page"] = "Pacientes"


st.markdown(ui.TOPBAR_CSS, unsafe_allow_html=True)
with st.container(key="topbar"):
    tb = st.columns([1.2, 4, 1.2], vertical_alignment="center")
    tb[0].markdown(ui.brand_html(), unsafe_allow_html=True)
    if iface == "clinico":
        tb[1].segmented_control("Menú", NAV, key="nav", on_change=_on_nav, label_visibility="collapsed")
    safe_risk, harm_ratio = config.SAFE_WINDOW_R_RISK, HARM_DEFAULT   # supuestos clínicos por defecto
    with tb[2].popover(auth["user"].capitalize()):
        acceso.user_menu(auth)

page = st.session_state["page"]
if st.query_params.get("vista") == "modelo":   # solo para el equipo: métricas y versiones (no está en el menú)
    page = "Modelo"

# ── Interfaz del PACIENTE (se enseña en la consulta) ──────────────────
if iface == "paciente":
    if not IS_PATIENT:
        if st.button("← Volver al equipo clínico", type="tertiary", key="back_clin"):
            st.session_state.update(iface="clinico", page="Ficha")
            st.rerun()
    opts = patients.set_index("patient_id")["alias"].to_dict()
    if not opts:
        st.info("No hay pacientes todavía.")
        st.stop()
    h1, h2, h3 = st.columns([3, 0.4, 2.3] if IS_PATIENT else [3, 1.4, 1.3])
    ids = list(opts)
    cur = st.session_state.get("patient_id")
    if IS_PATIENT:  # la persona solo ve lo suyo (demo: el primer paciente en amarillo o rojo, que enseña más)
        _demo = patients.assign(_o=patients["traffic_light"].map({"amarillo": 0, "rojo": 1}).fillna(9)).sort_values(["_o", "alias"])
        pid_p = st.session_state.setdefault("my_patient_id", int(_demo["patient_id"].iloc[0]))
    else:
        pid_p = h2.selectbox("Paciente", ids, index=ids.index(cur) if cur in ids else 0, format_func=lambda i: opts[i])
    st.session_state["patient_id"] = int(pid_p)
    _lc, _sc = h3.columns([2.2, 1], vertical_alignment="bottom") if IS_PATIENT else (h3, None)
    lang_p = _lc.segmented_control("Idioma", config.LANGUAGES, default="es", key="pm_lang",
                                   format_func=lambda x: {"es": "Castellano", "ca": "Català"}[x]) or "es"
    if IS_PATIENT and _sc.button(vista_paciente.TXT[lang_p]["logout"], key="pm_logout", width="stretch"):
        acceso.logout()   # «Salir» a la vista, en la misma fila que el idioma
        st.rerun()
    hist_p = db.get_patient_history(conn, pid_p)
    frames_p = db.history_to_frames(hist_p)
    with h1:
        _last = hist_p["visits"]["visit_date"].iloc[-1] if len(hist_p["visits"]) else None
        vista_paciente.header(hist_p["patient"], _last, lang_p)
    if frames_p["alsfrs"].empty:
        st.info("Este paciente aún no tiene visitas.")
        st.stop()
    res_p = predict.predict_from_frames(model, metrics, frames_p, None, config.SAFE_WINDOW_R_RISK, HARM_DEFAULT)
    res_p["model"] = {"version": meta["version"], "c_index_N": metrics["models"]["main"]["N"]["c_index"]}

    def _narrate(audience, lang):
        key = ("narr", int(pid_p), len(frames_p["dates"]) - 1, audience, lang, meta["version"])
        if key not in st.session_state:
            with st.spinner("Preparando…"):
                st.session_state[key] = narrator.narrate(explain.build_payload(hist_p["patient"], res_p, audience, lang))
        return st.session_state[key][0]

    agenda.seed_demo(conn, patients)   # demo: que haya agenda aunque el equipo no la haya abierto hoy
    _ap = agenda.between(conn, date.today(), date.today() + timedelta(days=365), patients)
    _ap = _ap[_ap["patient_id"] == int(pid_p)] if len(_ap) else _ap
    appts_p = _ap[["day", "time", "kind"]].to_dict("records") if len(_ap) else []
    vista_paciente.render(pt=hist_p["patient"], res=res_p, lang=lang_p, narrate=_narrate, appts=appts_p)
    st.stop()

# ── Interfaz del EQUIPO CLÍNICO ───────────────────────────────────────

def patient_selector(label="Paciente"):
    opts = patients.set_index("patient_id")["alias"].to_dict()
    if not opts:
        st.info("No hay pacientes. Crea uno en «Nuevo paciente».")
        st.stop()
    cur = st.session_state.get("patient_id")
    ids = list(opts)
    pid = st.selectbox(label, ids, index=ids.index(cur) if cur in ids else 0,
                       format_func=lambda i: opts[i])
    st.session_state["patient_id"] = int(pid)
    return int(pid)


def fmt_window(w, has_r=False):
    if has_r:
        return "ya usa VNI"
    if w is None or pd.isna(w):
        return "> 12 meses"
    return f"≈ {w:.0f} meses"


# ── Pacientes: la lista de trabajo del médico ─────────────────────────
ACTION = {"rojo": "Plantear gastrostomía", "amarillo": "Hablarlo · revisar ≤ 3 meses",
          "verde": "Seguimiento habitual", "gris": "Ya con sonda"}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def clinical_snapshot(conn) -> pd.DataFrame:
    """Última ALSFRS-R, su cambio desde la visita anterior y la última FVC de cada paciente."""
    v = pd.read_sql_query("SELECT * FROM visits ORDER BY patient_id, visit_date", conn)
    if v.empty:
        return pd.DataFrame(columns=["patient_id", "alsfrs", "alsfrs_delta", "fvc"])
    items = ["q1", "q2", "q3", "q4", "q6", "q7", "q8", "q9", "r1_dyspnea", "r2_orthopnea", "r3_resp_insufficiency"]
    v["alsfrs"] = v[items].sum(axis=1, min_count=1) + v["q5a"].fillna(v["q5b"])
    g = v.groupby("patient_id")
    out = pd.DataFrame({"alsfrs": g["alsfrs"].last(),
                        "alsfrs_delta": g["alsfrs"].apply(lambda x: x.iloc[-1] - x.iloc[-2] if len(x) > 1 else np.nan),
                        "fvc": g["fvc_pct"].last()})
    return out.reset_index()


def planning_data() -> dict:
    """Lo que antes era «Unidad» (#27): a quién adelantar la visita y qué habrá que preparar."""
    today = date.today()
    lp = pd.read_sql_query("""
        SELECT v.patient_id, p.p_n_3m, p.p_n_6m, p.p_n_12m, p.p_r_3m, p.p_r_6m, p.p_r_12m,
               p.safe_window_months, p.traffic_light,
               ROW_NUMBER() OVER (PARTITION BY v.patient_id ORDER BY v.visit_date DESC, p.pred_id DESC) AS rn
        FROM predictions p JOIN visits v USING (visit_id)""", conn)
    lp = lp[lp["rn"] == 1].merge(patients[["patient_id", "alias", "last_visit"]], on="patient_id")
    cand = lp[lp["traffic_light"] != "gris"]          # quien ya lleva sonda no cuenta

    def expected(col, df):
        pr_ = df[col].fillna(0).clip(0, 1)
        m, sd = pr_.sum(), float(np.sqrt((pr_ * (1 - pr_)).sum()))
        return m, max(0.0, m - 1.96 * sd), m + 1.96 * sd

    n3, n3lo, n3hi = expected("p_n_3m", cand)
    n6, _, _ = expected("p_n_6m", cand)
    r3, r3lo, r3hi = expected("p_r_3m", lp[lp["safe_window_months"] != 0])

    agenda.ensure_table(conn)
    nxt = pd.read_sql_query("SELECT patient_id, MIN(day) AS next_visit FROM appointments WHERE day >= ? "
                            "GROUP BY patient_id", conn, params=(today.isoformat(),))
    w = cand.merge(nxt, on="patient_id", how="left")

    def months_to_next(r):
        if pd.notna(r["next_visit"]):
            return (date.fromisoformat(r["next_visit"]) - today).days / 30.44
        last = pd.to_datetime(r["last_visit"]) if pd.notna(r["last_visit"]) else pd.Timestamp(today)
        due = last + pd.Timedelta(weeks=ui.next_review_weeks(r["traffic_light"], r["safe_window_months"]))
        return max(0.0, (due.date() - today).days / 30.44)

    if len(w):
        w["m_next"] = w.apply(months_to_next, axis=1)
        closing = w[w["safe_window_months"].notna() & (w["safe_window_months"] > 0)
                    & (w["safe_window_months"] <= w["m_next"])].sort_values("safe_window_months")
    else:
        closing = w


    return {"closing": closing, "n3": n3, "n3lo": n3lo, "n3hi": n3hi, "n6": n6, "r3": r3}


UNIT_SEGS = [("gris", "Gastrostomía hecha", "#334155"), ("rojo", "Plantear ahora", "#A6322D"),
             ("amarillo", "Vigilar", "#D99894"), ("verde", "Estable", "#E2E8F0")]


def unit_card(pl: dict) -> None:
    """«Cómo está tu unidad»: dos barras (gastrostomía y ventilación), qué preparar y a quién adelantar."""
    tl = patients["traffic_light"]
    n = max(len(patients), 1)

    def bar(segs):
        parts = "".join(f'<span title="{lab}: {k}" style="flex:{k};background:{col}"></span>' for lab, k, col in segs if k)
        legend = "".join(f'<span class="u-leg"><i style="background:{col}"></i>{lab} <b>{k}</b></span>'
                         for lab, k, col in segs)
        return f'<div class="u-bar">{parts}</div><div class="u-legend">{legend}</div>'

    g = [(lab, int((tl == key).sum()), col) for key, lab, col in UNIT_SEGS]
    vni = int((patients["safe_window_months"] == 0).sum())
    v = [("Con VNI", vni, "#2F5D8A"), ("Sin VNI", n - vni, "#DCE5EE")]
    closing = pl["closing"]
    adel = ""
    if len(closing):
        links = " ".join(f'<a href="?pid={int(r["patient_id"])}&s=clinico" target="_self">{ui.esc(r["alias"])}</a>'
                         for _, r in closing.head(4).iterrows())
        adel = (f'<div class="u-alert"><b>Adelantar visita · {len(closing)}</b>'
                f'<span>se les cierra la ventana antes de su cita: {links}</span></div>')
    st.markdown(
        f'<div class="u-card"><div class="u-head"><span>Tu unidad</span><span class="u-n">{len(patients)} pacientes</span></div>'
        f'<div class="u-t">Gastrostomía</div>{bar(g)}'
        f'<div class="u-t">Ventilación</div>{bar(v)}'
        f'<div class="u-prep"><div><b>≈ {pl["n3"]:.0f}</b><span>gastrostomías en 3 meses</span></div>'
        f'<div><b>≈ {pl["n6"]:.0f}</b><span>en 6 meses</span></div>'
        f'<div><b>≈ {pl["r3"]:.0f}</b><span>inicios de VNI en 3 meses</span></div></div>{adel}</div>',
        unsafe_allow_html=True)


if page == "Agenda":
    agenda.ensure_table(conn)
    agenda.seed_demo(conn, patients)
    today = date.today()
    sel = st.session_state.setdefault("agenda_day", today)
    first = sel.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    last = nxt - timedelta(days=1)
    prv = (first - timedelta(days=1)).replace(day=1)

    h1, h2 = st.columns([3, 2.3])
    with h1:
        ui.page_header("Agenda", f"{MESES[first.month - 1].capitalize()} {first.year}")
    with h2:
        st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
        n1, n2, n3, n4 = st.columns([1, 1.4, 1, 2.2])
        n4.button("＋  Nueva cita", width="stretch", type="primary", key="new_appt_btn",
                  on_click=lambda: st.session_state.update(open_appt=True))
        if n1.button("‹", width="stretch", help="Mes anterior"):
            st.session_state["agenda_day"] = prv
            st.rerun()
        if n2.button("Hoy", width="stretch"):
            st.session_state["agenda_day"] = today
            st.rerun()
        if n3.button("›", width="stretch", help="Mes siguiente"):
            st.session_state["agenda_day"] = nxt
            st.rerun()

    g0 = first - timedelta(days=first.weekday())
    weeks = ((last - g0).days // 7) + 1
    g1 = g0 + timedelta(days=7 * weeks - 1)
    ev = agenda.month_events(conn, g0, g1, patients, today)
    snap = clinical_snapshot(conn)
    prio = {"rojo": 0, "amarillo": 1, "gris": 2, "verde": 3}

    rows_html = []
    for w in range(weeks):
        cells = []
        for k in range(7):
            d = g0 + timedelta(days=7 * w + k)
            de = ev[ev["day"] == d.isoformat()] if len(ev) else ev
            if len(de):
                de = de.assign(_p=de["traffic_light"].map(prio).fillna(4)).sort_values(["past", "_p", "time"])
            items = []
            for _, r in de.head(2).iterrows():
                past = bool(r["past"])
                hi = (not past) and r["traffic_light"] == "rojo"
                bar = "#E2E8F0" if past else ui.LIGHT_COLOR.get(r["traffic_light"], "#E2E8F0")
                label = ui.esc(r["alias"]) if past else f"{r['time']} {ui.esc(r['alias'])}"
                items.append(f'<div class="ev{" hi" if hi else ""}{" past" if past else ""}">'
                             f'<i style="background:{bar}"></i>{label}</div>')
            if len(de) > 2:
                items.append(f'<div class="more">{len(de) - 2} más</div>')
            cls = " ".join(c for c in ["today" if d == today else "", "sel" if d == sel else "",
                                       "out" if d.month != first.month else ""] if c)
            cells.append(f'<td class="{cls}"><a class="cell" href="?d={d.isoformat()}&s=clinico" target="_self">'
                         f'<div class="num">{d.day}</div>{"".join(items)}</a></td>')
        rows_html.append("<tr>" + "".join(cells) + "</tr>")
    head = "".join(f"<th>{x}</th>" for x in ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"])

    left, right = st.columns([2.2, 1.3], gap="medium")
    with left:
        with st.container(border=True):
            st.markdown(f'<table class="cal" style="--weeks:{weeks}"><thead><tr>{head}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>',
                        unsafe_allow_html=True)

    with right:
        unit_card(planning_data())
        day_ev = ev[ev["day"] == sel.isoformat()] if len(ev) else ev
        with st.container(border=True, height=232, key="daybox"):
            title = "Hoy" if sel == today else f"{DIAS[sel.weekday()].capitalize()} {sel.day}"
            st.markdown(f"<div class='pg-kicker'>{ui.esc(DIAS[sel.weekday()])}, {sel.day} de "
                        f"{MESES[sel.month - 1]}</div><div style='font-size:1.5rem;font-weight:800;"
                        f"letter-spacing:-0.025em;color:#0F172A'>{ui.esc(title)}</div>", unsafe_allow_html=True)
            if day_ev.empty:
                st.markdown("<div class='pg-note' style='margin-top:10px'>Sin visitas este día.</div>",
                            unsafe_allow_html=True)
            else:
                future = day_ev[~day_ev["past"].astype(bool)]
                n_hi = int((future["traffic_light"] == "rojo").sum())
                if len(future):
                    sub = f"{len(future)} visitas" + (f" · {n_hi} prioritarias" if n_hi else "")
                else:
                    sub = f"{len(day_ev)} visitas realizadas"
                st.markdown(f"<div class='pg-sub' style='margin:2px 0 8px'>{sub}</div>", unsafe_allow_html=True)
                d2 = day_ev.merge(snap, on="patient_id", how="left").merge(
                    patients[["patient_id", "safe_window_months"]], on="patient_id", how="left")
                d2 = d2.assign(_p=d2["traffic_light"].map(prio).fillna(4)).sort_values(["_p", "time"])
                html_rows = []
                for _, r in d2.iterrows():
                    past = bool(r["past"])
                    if past:
                        info = "Visita hecha · pronóstico actualizado" if r.get("done") == True else "Visita realizada"  # noqa: E712
                    else:
                        info = ACTION.get(r["traffic_light"], "Revisión")
                        w = r["safe_window_months"]
                        if w is not None and not pd.isna(w):
                            info += " · ya con VNI" if w == 0 else f" · ventana ≈ {w:.0f} m"
                    bar = "#E2E8F0" if past else ui.LIGHT_COLOR.get(r["traffic_light"], "#E2E8F0")
                    html_rows.append(
                        f'<a class="row-link" href="?pid={int(r["patient_id"])}&s=clinico" target="_self">'
                        f'<span style="width:4px;height:34px;border-radius:2px;background:{bar};flex:none"></span>'
                        f'<span class="row-time">{r["time"] or "—"}</span>'
                        f'<span class="row-main"><div class="row-name">{ui.esc(r["alias"])}</div>'
                        f'<div class="row-sub">{ui.esc(info)}</div></span><span class="row-chev">›</span></a>')
                st.markdown('<div class="rows">' + "".join(html_rows) + "</div>", unsafe_allow_html=True)

                if len(future):
                    pl = agenda.day_payload(day_ev[~day_ev["past"].astype(bool)].drop(columns=["alias", "traffic_light"])
                                            .merge(patients, on="patient_id", how="left"), snap)
                    key = ("brief", sel.isoformat(), len(future), meta["version"])
                    if key not in st.session_state:
                        st.session_state[key] = agenda.briefing(pl)
                    text, used = st.session_state[key]
                    with st.expander("Resumen del día"):
                        st.markdown(text)
                        st.markdown(f"<div class='pg-note'>Redactado con: {used}.</div>", unsafe_allow_html=True)

        @st.dialog("Nueva cita")
        def new_appt():
            opts = patients.set_index("patient_id")["alias"].to_dict()
            pid_ = st.selectbox("Paciente", list(opts), format_func=lambda i: opts[i])
            c1, c2 = st.columns(2)
            d_ = c1.date_input("Día", value=max(sel, today))
            t_ = c2.selectbox("Hora", agenda.SLOTS)
            kind = st.selectbox("Tipo", ["Revisión", "Primera visita", "Hablar de la gastrostomía", "Control respiratorio"])
            if st.button("Guardar cita", type="primary", width="stretch"):
                agenda.add(conn, pid_, d_, t_, kind)
                for k in [k for k in st.session_state if isinstance(k, tuple) and k[0] == "brief"]:
                    del st.session_state[k]
                st.session_state["agenda_day"] = d_
                st.rerun()

        if st.session_state.pop("open_appt", False):
            new_appt()

elif page == "Pacientes":
    today = date.today()
    h1, h2 = st.columns([4, 1])
    with h1:
        ui.page_header(f"{DIAS[today.weekday()]}, {today.day} de {MESES[today.month - 1]}", "Pacientes")
    with h2:
        st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
        if st.button("＋  Nuevo paciente", type="primary", width="stretch"):
            go("Nuevo paciente")

    p = patients.merge(clinical_snapshot(conn), on="patient_id", how="left")
    p["orden"] = p["traffic_light"].map(LIGHT_ORDER).fillna(9)
    p = p.sort_values(["orden", "safe_window_months", "p_n_6m"], ascending=[True, True, False], na_position="last")
    counts = p["traffic_light"].value_counts()
    filters = ["todos", "rojo", "amarillo", "verde", "gris"]
    names = {"todos": f"Todos · {len(p)}", "rojo": f"Plantear gastrostomía · {counts.get('rojo', 0)}",
             "amarillo": f"Vigilar · {counts.get('amarillo', 0)}", "verde": f"Seguimiento · {counts.get('verde', 0)}",
             "gris": f"Con sonda · {counts.get('gris', 0)}"}

    f1, f2 = st.columns([4, 1.3])
    with f1:
        flt = st.segmented_control("Filtro", filters, default="todos", format_func=lambda x: names[x],
                                   label_visibility="collapsed", key="flt") or "todos"
    q = f2.text_input("Buscar", placeholder="Buscar paciente…", label_visibility="collapsed")
    if flt != "todos":
        p = p[p["traffic_light"] == flt]
    if q:
        p = p[p["alias"].str.contains(q, case=False)]

    if counts.get("rojo", 0) and flt == "todos" and not q:
        st.markdown(
            f"<div style='background:#FEF2F2;border:1px solid #FECACA;border-radius:12px;padding:12px 16px;"
            f"margin:6px 0 14px;color:#991B1B;font-size:.92rem'>{ui.dot('rojo')}&nbsp;&nbsp;<b>"
            f"{counts.get('rojo', 0)} pacientes</b> deberían hablar de la gastrostomía en esta visita: "
            f"riesgo alto de necesitar sonda o la ventana segura se cierra en menos de 3 meses.</div>",
            unsafe_allow_html=True)

    def ventana(w):
        if w is None or pd.isna(w):
            return "> 12 meses"
        return "Ya con VNI" if w == 0 else f"≈ {w:.0f} meses"

    def minibar(v, col):
        if v is None or pd.isna(v):
            return '<span class="pl-na">—</span>'
        return (f'<span class="pl-mb"><span style="width:{max(3, min(100, 100 * v)):.0f}%;background:{col}"></span></span>'
                f'<span class="pl-pct">{100 * v:.0f} %</span>')

    def num(v, fmt="{:.0f}"):
        return "—" if v is None or pd.isna(v) else fmt.format(v)

    rows = ['<div class="pl-row pl-head"><span></span><span>Paciente</span><span>Qué hacer</span>'
            '<span>Ventana segura</span><span>Sonda · 6 m</span><span>VNI · 6 m</span><span>ALSFRS-R</span>'
            '<span>FVC</span><span>Última visita</span><span></span></div>']
    for _, r in p.iterrows():
        tlc = r["traffic_light"]
        age = f"{today.year - int(r['birth_year'])} años" if pd.notna(r["birth_year"]) else ""
        meta = " · ".join(x for x in [age, {"F": "mujer", "M": "hombre"}.get(r["sex"], ""),
                                       r["onset_site"] if pd.notna(r["onset_site"]) else ""] if x)
        delta = r["alsfrs_delta"]
        dtxt = "" if delta is None or pd.isna(delta) or delta == 0 else f' <span class="pl-d">{delta:+.0f}</span>'
        rows.append(
            f'<a class="pl-row" href="?pid={int(r["patient_id"])}&s=clinico" target="_self">'
            f'<span class="pl-bar" style="background:{ui.LIGHT_COLOR.get(tlc, "#E2E8F0")}"></span>'
            f'<span><div class="row-name">{ui.esc(r["alias"])}</div><div class="row-sub">{ui.esc(meta)}</div></span>'
            f'<span>{ui.pill(tlc)}</span>'
            f'<span class="pl-v">{ui.esc(ventana(r["safe_window_months"]))}</span>'
            f'<span>{minibar(r["p_n_6m"], ui.C_N)}</span><span>{minibar(r["p_r_6m"], ui.C_R)}</span>'
            f'<span class="pl-v">{num(r["alsfrs"])}{dtxt}</span><span class="pl-v">{num(r["fvc"], "{:.0f} %")}</span>'
            f'<span class="pl-s">{ui.esc(r["last_visit"] or "—")}</span><span class="row-chev">›</span></a>')
    if len(p) == 0:
        rows.append("<div class='pg-note' style='padding:16px'>Ningún paciente coincide.</div>")
    st.markdown('<div class="plist">' + "".join(rows) + "</div>", unsafe_allow_html=True)
    st.markdown("<div class='pg-note' style='margin-top:8px'>Ordenados por urgencia. Pulsa un paciente para abrir su ficha. "
                "Ventana segura: meses hasta que el riesgo de necesitar VNI hace la gastrostomía más arriesgada.</div>",
                unsafe_allow_html=True)

# ── Ficha ─────────────────────────────────────────────────────────────
elif page == "Ficha":
    top1, top2 = st.columns([3, 2])
    with top2:
        pid = patient_selector()
    hist = db.get_patient_history(conn, pid)
    pt = hist["patient"]
    frames = db.history_to_frames(hist)
    with top1:
        sexo = "Mujer" if pt["sex"] == "F" else "Hombre"
        ui.page_header("Ficha del paciente", pt["alias"],
                       f"{sexo} · inicio {pt['onset_site'] or '—'} · {'con' if pt['riluzole'] else 'sin'} riluzol")
    a1, a2, a3, a4, _sp = st.columns([1, 1.4, 1.4, 1.5, 1.6])
    if a1.button("←  Pacientes", width="stretch"):
        go("Pacientes")
    if a2.button("＋  Nueva visita", type="primary", width="stretch"):
        go("Nueva visita", pid)
    @st.dialog("Registrar evento")
    def outcome_dialog():
        st.markdown("<div class='pg-note' style='margin-bottom:10px'>Lo que ha pasado de verdad alimenta el modelo "
                    "adaptativo: se usa al reentrenar en «Modelo».</div>", unsafe_allow_html=True)
        with st.form("outcome"):
            o1, o2 = st.columns(2)
            et = o1.selectbox("Evento", ["PEG", "NIV", "death"],
                              format_func=lambda x: {"PEG": "Gastrostomía colocada", "NIV": "Inicio de VNI",
                                                     "death": "Fallecimiento"}[x])
            ed = o2.date_input("Fecha", value=date.today())
            if st.form_submit_button("Guardar", type="primary"):
                db.add_outcome(conn, pid, et, ed)
                st.success("Guardado.")
        prev_out = db.get_patient_history(conn, pid)["outcomes"]
        if len(prev_out):
            st.dataframe(prev_out[["event_type", "event_date", "source"]].rename(
                columns={"event_type": "Evento", "event_date": "Fecha", "source": "Origen"}), hide_index=True)

    if a3.button("Registrar evento", width="stretch", help="Gastrostomía colocada, inicio de VNI…"):
        outcome_dialog()
    if a4.button("Vista del paciente", width="stretch", help="Lo mismo en lenguaje claro, para enseñárselo"):
        st.session_state["iface_to"] = "paciente"
        st.rerun()
    if frames["alsfrs"].empty:
        st.info("Este paciente aún no tiene visitas.")
        if st.button("Añadir la primera visita", type="primary"):
            go("Nueva visita", pid)
        st.stop()

    dates = frames["dates"]
    idx = len(dates) - 1
    if len(dates) > 1:
        idx = st.select_slider("Máquina del tiempo · ver el pronóstico tal como salió en la visita",
                               options=list(range(len(dates))), value=len(dates) - 1,
                               format_func=lambda i: f"Visita {i + 1} · {dates[i]}")
    is_last = idx == len(dates) - 1
    res = predict.predict_from_frames(model, metrics, frames, idx, safe_risk, harm_ratio)
    res["model"] = {"version": meta["version"], "c_index_N": metrics["models"]["main"]["N"]["c_index"]}
    prev = predict.predict_from_frames(model, metrics, frames, idx - 1, safe_risk, harm_ratio) if idx > 0 else None
    pr, f = res["prediction"], res["features"]
    a = frames["alsfrs"]
    light = pr["traffic_light"]

    if not is_last:
        st.info(f"Estás viendo la visita {idx + 1} de {len(dates)}. En «Evolución», lo que queda a la derecha "
                "de la línea «hoy» es lo que pasó después: compáralo con lo que predecía el modelo.")

    # Hero: estado + frase clave + datos del paciente
    tot = a["total48"].iloc[idx]
    delay = ui.months_between(pt.get("onset_date"), pt.get("diagnosis_date")) if pt.get("diagnosis_date") else None
    chips = [f"{f['age']:.0f} años" if pd.notna(f["age"]) else "edad —",
             f"retraso diagnóstico {delay:.0f} meses" if delay is not None and delay >= 0 else "",
             f"ALSFRS-R {tot:.0f}/48" + ("" if idx == 0 else f" ({tot - a['total48'].iloc[idx - 1]:+.0f})"),
             f"{f['months_since_onset']:.0f} meses de evolución" if pd.notna(f["months_since_onset"]) else "",
             f"ΔFS {f['dfs']:.2f} puntos/mes" if pd.notna(f["dfs"]) else "",
             f"{len(dates)} visitas · última {dates[-1]}"]
    ui.hero(light, pr["message"], [c for c in chips if c])
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    def delta(key):
        if prev is None:
            return None
        d = 100 * (pr[key] - prev["prediction"][key])
        return f"{d:+.0f} pp desde la visita anterior"

    show_rf, rf_text = ui.r_first(pr)
    weeks = ui.next_review_weeks(light, pr.get("safe_window_months"))
    nxt_day = pd.to_datetime(dates[idx]) + pd.Timedelta(weeks=weeks)
    kp = [ui.kpi("Necesitar sonda · 6 meses", f"{100 * pr['p_n_6m']:.0f}%", delta("p_n_6m"), color=ui.C_N),
          ui.kpi("Criterios de VNI · 6 meses", f"{100 * pr['p_r_6m']:.0f}%", delta("p_r_6m"), color=ui.C_R)]
    if show_rf:
        first_word = "Respiración" if (pr.get("p_r_before_n") or 0) >= 0.5 else "Deglución"
        kp.append(ui.kpi("Si aparece uno de los dos, ¿cuál antes?", first_word, rf_text))
    else:
        kp.append(ui.kpi("Si aparece uno de los dos, ¿cuál antes?", "—", "riesgo bajo a 12 meses: no aplica"))
    kp.append(ui.kpi("Próxima revisión", f"{weeks} semanas", f"hacia el {nxt_day.day} de {MESES[nxt_day.month - 1]}"))
    ui.kpi_row(kp)
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    t_res, t_evo, t_why, t_exp, t_sim = st.tabs(["Resumen", "Evolución", "¿Por qué?", "Explicar", "Simulador"])

    with t_res:
        changes = res.get("changes")
        if changes is None:
            changes = ui.changes_fallback(frames, idx)
        dq = res.get("data_quality") or ui.quality_fallback(frames, idx)
        r1, r2, r3 = st.columns([1.45, 1, 1], gap="medium")
        with r3:
            fv_now = ui._nearest(frames["fvc"], "fvc_pct", a["day"].iloc[idx])
            with st.container(border=True):
                st.markdown("### Riesgo de la gastrostomía hoy")
                st.markdown(ui.fvc_risk_card(fv_now[0] if fv_now else None), unsafe_allow_html=True)
        with r1:
            with st.container(border=True):
                st.markdown("### Qué ha cambiado desde la última visita")
                st.markdown(ui.change_rows(changes), unsafe_allow_html=True)
        with r2:
            with st.container(border=True):
                st.markdown("### Fiabilidad de este pronóstico")
                st.markdown(f"<div style='margin:4px 0 10px'>{ui.quality_badge(dq)}</div>", unsafe_allow_html=True)
                st.markdown("".join(f"<div class='pg-note' style='margin-bottom:4px'>· {ui.esc(x)}</div>"
                                    for x in dq.get("reasons", [])), unsafe_allow_html=True)
        try:  # paneles de Guillem (doble llave y decisión), cuando existan
            import ui_clinico
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            g1, g2 = st.columns([1.5, 1], gap="medium")
            with g1:
                with st.container(border=True):
                    ui_clinico.render_guias(res)
            with g2:
                with st.container(border=True):
                    ui_clinico.render_decision(conn, pid)
        except ImportError:
            pass
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("### Ventana segura para la gastrostomía")
            st.plotly_chart(ui.window_bar(pr["safe_window_months"], light, has_niv=pr["has_r"]),
                            config={"displayModeBar": False})
            st.markdown(f"<div class='pg-note'>Meses hasta que el riesgo de cumplir criterios de VNI llega al "
                        f"{safe_risk:.0%}. Antes de ese punto la gastrostomía es más segura.</div>",
                        unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("### Pronóstico a 12 meses")
            cv = res["curves"]
            fig = viz.plot_risk_curves(cv["months"], cv["N"], cv["R"],
                                       None if prev is None else prev["curves"]["N"],
                                       None if prev is None else prev["curves"]["R"])
            unc = res.get("uncertainty")
            if unc:   # banda 10-90 % de los modelos bootstrap (incertidumbre del propio modelo)
                for ev_key, rgba in [("N", "rgba(200,16,46,0.13)"), ("R", "rgba(30,58,138,0.13)")]:
                    mm = unc["months"]
                    fig.add_trace(pgo.Scatter(x=mm + mm[::-1], y=[100 * v for v in unc[ev_key]["hi"]]
                                             + [100 * v for v in unc[ev_key]["lo"][::-1]],
                                             fill="toself", fillcolor=rgba, line=dict(width=0), hoverinfo="skip",
                                             showlegend=ev_key == "N", name="Incertidumbre del modelo (10-90 %)"))
            st.plotly_chart(ui.style_fig(fig, 380), config={"displayModeBar": False})
            band_txt = ""
            if unc:
                lo6, hi6 = unc["N"]["6m"]
                band_txt = (f" Banda: incertidumbre del modelo ({unc['B']} modelos bootstrap); sonda a 6 meses entre "
                            f"{lo6:.0%} y {hi6:.0%}.")
            st.markdown("<div class='pg-note'>Incidencia acumulada con riesgos competitivos (el fallecimiento compite "
                        "con ambos eventos). Línea punteada: pronóstico de la visita anterior." + band_txt + "</div>",
                        unsafe_allow_html=True)

    with t_evo:
        with st.container(border=True):
            a2 = a.assign(months=a["day"] / DPM)
            fv = frames["fvc"].assign(months=frames["fvc"]["day"] / DPM)
            wt = frames["weight"].assign(months=frames["weight"]["day"] / DPM)
            n_rows = a2[(a2["q3"] <= config.N_SWALLOW_MAX) | a2["has_q5b"]]
            r_rows = a2[a2["r3"] <= config.R_RESP_INSUF_MAX]
            evs = {"N": n_rows["months"].min() if len(n_rows) else None,
                   "R": r_rows["months"].min() if len(r_rows) else None}
            for _, o in hist["outcomes"].iterrows():
                key = {"PEG": "N", "NIV": "R", "death": "D"}[o["event_type"]]
                evs[key] = (pd.to_datetime(o["event_date"]) - frames["t0"]).days / DPM
            fig = viz.plot_trajectory(a2, fv, wt, evs)
            cone = res.get("fvc_cone")
            if cone:   # #34 · cono de la FVC desde la visita seleccionada
                x0 = a2["months"].iloc[idx]
                xm = [x0 + m for m in cone["months"]]
                fig.add_trace(pgo.Scatter(x=xm + xm[::-1], y=cone["hi"] + cone["lo"][::-1], fill="toself",
                                         fillcolor="rgba(30,58,138,0.12)", line=dict(width=0), hoverinfo="skip",
                                         name="Cono FVC (80 %)"), row=2, col=1)
                fig.add_trace(pgo.Scatter(x=xm, y=cone["mean"], mode="lines", name="FVC prevista",
                                         line=dict(color="#1E3A8A", dash="dash", width=2)), row=2, col=1)
            if not is_last:
                fig.add_vline(x=a2["months"].iloc[idx], line=dict(color="#0F172A", width=2),
                              annotation_text="hoy", annotation_position="top left")
            st.plotly_chart(ui.style_fig(fig), config={"displayModeBar": False})
            if cone:
                st.markdown(f"<div class='pg-note'><b>Cono de la FVC:</b> {cone['text']} Banda del 80 %: "
                            "combina sus medidas con lo que hacen pacientes con su misma velocidad de progresión."
                            "</div>", unsafe_allow_html=True)

    with t_why:
        c1, c2 = st.columns(2)
        for col, (ev_key, name, color) in zip((c1, c2), [("N", "Nutrición", ui.C_N), ("R", "Respiración", ui.C_R)]):
            with col:
                with st.container(border=True):
                    st.markdown(f"<div class='pg-kpi-label'><span class='pg-dot' style='background:{color}'></span>"
                                f"{name}</div>", unsafe_allow_html=True)
                    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
                    items = res["top_factors"][ev_key]
                    if items:
                        st.markdown("".join(ui.factor_rich(tf, explain.factor_text(tf)) for tf in items),
                                    unsafe_allow_html=True)
                    else:
                        st.markdown("<div class='pg-note'>Ningún factor destaca para este paciente.</div>",
                                    unsafe_allow_html=True)
        st.markdown("<div class='pg-note' style='margin-top:10px'>Factores con más peso en el modelo de Cox "
                    "(LASSO) para este paciente, comparado con un paciente típico.</div>", unsafe_allow_html=True)

        # #28 · «Pacientes como este»: evidencia de casos, sin pasar por el modelo
        sim_p = res.get("similar")
        with st.container(border=True):
            st.markdown("<div class='pg-kpi-label'>Pacientes como este</div>", unsafe_allow_html=True)
            if sim_p:
                st.markdown(sim_p["text"])
                pm, pc = res["prediction"]["p_n_6m"], sim_p.get("p_N_6m")
                if pc is not None and abs(pm - pc) >= 0.20:
                    st.warning(f"El modelo ({pm:.0%}) y lo que les pasó a pacientes parecidos ({pc:.0%}) se separan "
                               "bastante: conviene revisar el caso con calma.")
                else:
                    st.caption(f"Coincide con el modelo ({pm:.0%} de sonda a 6 meses). Cifras agregadas de grupos de "
                               "al menos 30 pacientes; no se guarda ningún paciente.")
            else:
                st.caption("No hay suficientes pacientes parecidos en los datos de entrenamiento para dar una cifra.")

    with t_exp:
        with st.container(border=True):
            e1, e2 = st.columns([1, 1])
            audience = e1.segmented_control("Para", config.AUDIENCES, default=config.AUDIENCES[0],
                                            format_func=lambda x: {"medico": "Médico", "paciente": "Paciente",
                                                                   "familia": "Familia"}[x])
            language = e2.segmented_control("Idioma", config.LANGUAGES, default=config.LANGUAGES[0],
                                            format_func=lambda x: {"es": "Castellano", "ca": "Català"}[x])
            payload = explain.build_payload(pt, res, audience or "medico", language or "es")
            key = ("narr", pid, idx, audience, language, meta["version"])
            if key not in st.session_state:
                with st.spinner("Redactando…"):
                    st.session_state[key] = narrator.narrate(payload)
            text, used = st.session_state[key]
            st.markdown(text)
            st.markdown(f"<div class='pg-note'>Redactado con: {used}. El narrador solo recibe la salida del modelo "
                        "(sin datos identificativos) y no puede añadir cifras: si lo hace, se usan las plantillas."
                        "</div>", unsafe_allow_html=True)
            d1, d2 = st.columns([1, 3])
            d1.download_button("Descargar informe", data=f"Atempo · {pt['alias']} · visita {dates[idx]}\n\n{text}\n",
                               file_name=f"pegasus_{pt['alias']}_{dates[idx]}.md")
            with d2.expander("Ver lo que recibe el narrador"):
                st.json(payload)

    with t_sim:
        with st.container(border=True):
            st.markdown("### ¿Y si…? Simulador de la próxima visita")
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
                                + pd.Timedelta(days=round(ahead * DPM))).strftime("%Y-%m-%d"))], ignore_index=True)}),
                safe_risk=safe_risk, harm_ratio=harm_ratio)
            sp = sim["prediction"]
            m = st.columns(4)
            m[0].metric("Sonda a 6 m", f"{100 * sp['p_n_6m']:.0f} %", f"{100 * (sp['p_n_6m'] - pr['p_n_6m']):+.0f} pp", delta_color="inverse")
            m[1].metric("VNI a 6 m", f"{100 * sp['p_r_6m']:.0f} %", f"{100 * (sp['p_r_6m'] - pr['p_r_6m']):+.0f} pp", delta_color="inverse")
            m[2].metric("Semáforo", ui.LIGHT_LABEL[sp["traffic_light"]])
            m[3].metric("Ventana segura", fmt_window(sp["safe_window_months"], sp["has_r"]))
            st.caption("Visita hipotética: no se guarda nada.")


# ── Nueva visita ───────────────────────────────────────────────────
elif page == "Nueva visita":
    DECISIONS = {"no_planteada": "No planteada todavía", "planteada": "Planteada (en conversación)",
                 "aceptada": "Aceptada · pendiente de fecha", "pospuesta": "Pospuesta", "rechazada": "Rechazada por la persona",
                 "realizada": "Gastrostomía realizada"}
    REFERRALS = ["Nutrición", "Neumología", "Digestivo / endoscopia", "Logopedia", "Fisioterapia respiratoria",
                 "Trabajo social", "Psicología", "Cuidados paliativos"]
    h1, h2 = st.columns([3, 1.3])
    with h2:
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        pid = patient_selector()
    hist = db.get_patient_history(conn, pid)
    pt = hist["patient"]
    v = hist["visits"]
    last = v.iloc[-1] if len(v) else None
    with h1:
        ui.page_header("Consulta de la unidad", f"Nueva visita · {pt['alias']}",
                       (f"Precargada con la última visita ({last['visit_date']}): cambia solo lo que haya cambiado."
                        if last is not None else "Primera visita del paciente."))
    dflt = lambda k, d=4: int(last[k]) if last is not None and pd.notna(last[k]) else d  # noqa: E731

    def section(n, title, sub=None):
        st.markdown(f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:4px'>"
                    f"<span style='width:26px;height:26px;border-radius:8px;background:#FBEFEE;color:#A6322D;"
                    f"font-weight:700;display:flex;align-items:center;justify-content:center;font-size:.85rem'>{n}</span>"
                    f"<span style='font-weight:700;font-size:1.05rem;color:#0F172A'>{title}</span></div>"
                    + (f"<div class='pg-note' style='margin:0 0 10px 36px'>{sub}</div>" if sub else ""),
                    unsafe_allow_html=True)

    peg = st.toggle("Ya lleva gastrostomía (se puntúa el ítem 5b en lugar del 5a)",
                    value=bool(last is not None and pd.notna(last["q5b"])))
    with st.form("nueva_visita", border=False):
        with st.container(border=True):
            section(1, "Escala funcional ALSFRS-R", "0 = sin función · 4 = normal. Los 12 ítems cuentan: suman el total y la velocidad de progresión (ΔFS), las variables que más pesan")
            vdate = st.date_input("Fecha de la visita", value=date.today())
            g = st.columns(4, gap="medium")
            sel = lambda col, label, k: col.select_slider(label, options=[0, 1, 2, 3, 4], value=dflt(k))  # noqa: E731
            g[0].markdown("**Bulbar**")
            g[0].markdown('<div style="color:#94A3B8;font-size:.76rem;margin:-6px 0 8px">En el modelo: subescala bulbar e ítem 3; el 3 define la sonda</div>', unsafe_allow_html=True)
            q1 = sel(g[0], "1 · Habla", "q1")
            q2 = sel(g[0], "2 · Salivación", "q2")
            q3 = sel(g[0], "3 · Deglución", "q3")
            g[1].markdown("**Motor fino**")
            g[1].markdown('<div style="color:#94A3B8;font-size:.76rem;margin:-6px 0 8px">En el modelo: subescala motora fina</div>', unsafe_allow_html=True)
            q4 = sel(g[1], "4 · Escritura", "q4")
            q5 = sel(g[1], "5b · Manejo de utensilios (con PEG)" if peg else "5a · Cortar comida",
                     "q5b" if peg and last is not None and pd.notna(last["q5b"]) else "q5a")
            q6 = sel(g[1], "6 · Vestido e higiene", "q6")
            g[2].markdown("**Motor grueso**")
            g[2].markdown('<div style="color:#94A3B8;font-size:.76rem;margin:-6px 0 8px">En el modelo: subescala motora gruesa</div>', unsafe_allow_html=True)
            q7 = sel(g[2], "7 · Girarse en la cama", "q7")
            q8 = sel(g[2], "8 · Caminar", "q8")
            q9 = sel(g[2], "9 · Subir escaleras", "q9")
            g[3].markdown("**Respiratorio**")
            g[3].markdown('<div style="color:#94A3B8;font-size:.76rem;margin:-6px 0 8px">En el modelo: disnea y ortopnea; el 12 define la VNI</div>', unsafe_allow_html=True)
            r1 = sel(g[3], "10 · Disnea", "r1_dyspnea")
            r2 = sel(g[3], "11 · Ortopnea", "r2_orthopnea")
            r3 = sel(g[3], "12 · Insuficiencia respiratoria", "r3_resp_insufficiency")
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        c2, c3 = st.columns(2, gap="medium")
        with c2:
            with st.container(border=True):
                section(2, "Función respiratoria", "Por debajo del 50 %, criterio de VNI y más riesgo para la gastrostomía")
                fvc = st.number_input("FVC (% del teórico)", 0.0, 150.0,
                                      float(last["fvc_pct"]) if last is not None and pd.notna(last["fvc_pct"]) else 80.0, 1.0)
        with c3:
            with st.container(border=True):
                section(3, "Nutrición", "Se calculan el IMC y el cambio de peso al guardar")
                wkg = st.number_input("Peso (kg)", 20.0, 200.0,
                                      float(last["weight_kg"]) if last is not None and pd.notna(last["weight_kg"]) else 70.0, 0.1)
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            section(4, "Plan", "Decisión compartida, derivaciones y próxima revisión")
            p1, p2c, p3 = st.columns([1.2, 1.4, 1.2], gap="medium")
            decision = p1.selectbox("Gastrostomía", list(DECISIONS), format_func=lambda k: DECISIONS[k])
            referrals = p2c.multiselect("Derivar a", REFERRALS)
            review = p3.selectbox("Próxima revisión", ["auto", 4, 6, 8, 12],
                                  format_func=lambda x: "La que recomiende Atempo" if x == "auto" else f"En {x} semanas")
            book = st.checkbox("Crear la cita en la agenda", value=True)
            notes = st.text_input("Notas (opcional, sin datos identificativos)")
        submitted = st.form_submit_button("Guardar visita y citar", type="primary")

    if submitted:
        warn = []
        if last is not None and pd.notna(last["fvc_pct"]) and last["fvc_pct"] - fvc > 10:
            warn.append(f"La FVC ha caído {last['fvc_pct'] - fvc:.0f} puntos desde la última visita.")
        if peg and last is not None and pd.isna(last["q5b"]):
            warn.append("Paso de 5a a 5b: se registra que ya lleva gastrostomía.")
        if q3 <= config.N_SWALLOW_MAX:
            warn.append("Ítem 3 ≤ 1: ya necesita sonda para alimentarse.")
        before = None if hist["predictions"].empty else hist["predictions"].iloc[-1]
        extra = []
        if decision != "no_planteada":
            extra.append(f"[Gastrostomía: {DECISIONS[decision]}]")
        if referrals:
            extra.append(f"[Derivar a: {', '.join(referrals)}]")
        full_notes = " ".join([notes] + extra).strip() or None
        try:
            vid = db.add_visit(conn, pid, visit_date=vdate, q1=q1, q2=q2, q3=q3, q4=q4,
                               q5a=None if peg else q5, q5b=q5 if peg else None, q6=q6, q7=q7, q8=q8, q9=q9,
                               r1_dyspnea=r1, r2_orthopnea=r2, r3_resp_insufficiency=r3,
                               fvc_pct=fvc, weight_kg=wkg, notes=full_notes)
        except ValueError as e:
            st.error(str(e))
            st.stop()
        if decision != "no_planteada" and hasattr(db, "add_decision"):   # tabla de decisiones de Guillem (#25)
            try:
                db.add_decision(conn, pid, decision, vdate, notes or None)
            except Exception:  # noqa: BLE001
                pass
        out = predict.predict_patient(conn, pid, model_bundle=bundle, safe_risk=safe_risk, harm_ratio=harm_ratio)
        p2 = out["prediction"]
        weeks = ui.next_review_weeks(p2["traffic_light"], p2.get("safe_window_months")) if review == "auto" else int(review)
        booked = agenda.book_next(conn, pid, vdate + timedelta(weeks=weeks), "Revisión") if book else None

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        ui.hero(p2["traffic_light"], p2["message"], [f"Visita del {vdate.day} de {MESES[vdate.month - 1]} guardada",
                                                     "pronóstico recalculado con toda la historia"])
        for w in warn:
            st.warning(w)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        h_cm = pt.get("height_cm")
        bmi = wkg / (h_cm / 100) ** 2 if h_cm else None
        w0 = v["weight_kg"].dropna().iloc[0] if len(v) and v["weight_kg"].notna().any() else None
        wchg = 100 * (wkg - w0) / w0 if w0 else None
        d6 = None if before is None else f"{100 * (p2['p_n_6m'] - before['p_n_6m']):+.0f} pp"
        r6 = None if before is None else f"{100 * (p2['p_r_6m'] - before['p_r_6m']):+.0f} pp"
        nxt_txt = (f"{booked[0].day} de {MESES[booked[0].month - 1]} · {booked[1]}" if booked
                   else f"en {weeks} semanas")
        ui.kpi_row([
            ui.kpi("Necesitar sonda · 6 meses", f"{100 * p2['p_n_6m']:.0f}%", d6, color=ui.C_N),
            ui.kpi("Criterios de VNI · 6 meses", f"{100 * p2['p_r_6m']:.0f}%", r6, color=ui.C_R),
            ui.kpi("IMC", f"{bmi:.1f}" if bmi else "—",
                   (f"peso {wchg:+.1f} % desde la 1.ª visita" if wchg is not None else "sin peso previo")
                   + (" · < 18,5: criterio de guía" if bmi and bmi < 18.5 else "")),
            ui.kpi("Próxima revisión", f"{weeks} semanas", nxt_txt + (" · en la agenda" if booked else "")),
        ])
        st.session_state["patient_id"] = pid
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        b1, b2, _ = st.columns([1, 1, 3])
        b1.button("Ver la ficha →", type="primary", on_click=lambda: st.session_state.update(nav_to="Ficha"))
        if booked:
            b2.button("Ver en la agenda", on_click=lambda: st.session_state.update(nav_to="Agenda", agenda_day=booked[0]))

# ── Nuevo paciente ─────────────────────────────────────────────────
elif page == "Nuevo paciente":
    ui.page_header("Consulta", "Nuevo paciente", "Solo un alias: nunca el nombre ni el número de historia clínica.")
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
        go("Nueva visita", pid)

# ── Modelo (fuera del menú: ?vista=modelo) ─────────────────────────
elif page == "Modelo":
    ui.page_header("Transparencia", "Modelo", "El modelo es la parte que predice. El narrador (LLM) no sabe nada de medicina: solo redacta lo que sale de aquí.")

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
    thr_y = predict.yellow_threshold(metrics, config.threshold_from_harm(hr))
    thr_r = predict.threshold_r(metrics)
    st.markdown(
        "**Umbrales: de dónde sale cada número.** Avisar compensa si `p × beneficio ≥ (1 − p) × daño`, es decir, "
        "si **p ≥ 1 / (1 + N)**, donde N = cuántas veces peor es llegar tarde que actuar antes de tiempo "
        "(Pauker y Kassirer 1980; Vickers y Elkin 2006).  \n"
        f"🔴 **Sonda, rojo = plantearla**: {hr:g}:1 → **{config.threshold_from_harm(hr):.0%}** "
        f"(o ventana segura ≤ {config.RED_WINDOW_MONTHS} meses).  \n"
        f"🟡 **Sonda, amarillo = vigilar de cerca**: {1 / thr_y - 1:.0f}:1 → **{thr_y:.0%}** "
        f"(o ventana ≤ {config.YELLOW_WINDOW_MONTHS} meses); coincide con el equilibrio de Youden en entrenamiento.  \n"
        f"🫁 **VNI = adelantar la evaluación respiratoria**: {1 / thr_r - 1:.0f}:1 → **{thr_r:.0%}**; "
        "la acción es poco invasiva y llegar tarde resta supervivencia (Bourke 2006).")
    if metrics.get("umbrales"):
        with st.expander("Comparar con otras reglas (Youden, sensibilidad ≥ 90 %, otras relaciones de daños)"):
            for ev, name in [("N", "Sonda"), ("R", "VNI")]:
                st.caption(f"{name} a 6 meses · pacientes de prueba")
                st.dataframe(pd.DataFrame(metrics["umbrales"][ev]["reglas"]).round(3), hide_index=True)
    if metrics.get("semaforo", {}).get("test"):
        from pegasus import semaforo as S
        tab = S.table(metrics["semaforo"]["test"])
        st.caption("Semáforo completo en los pacientes de prueba (visitas sin sonda todavía):")
        st.dataframe(tab.round(3), hide_index=True)
    st.markdown("Solo el umbral rojo, medido en prueba:")
    st.dataframe(pd.DataFrame(metrics["at_threshold"]).T.round(3))
    if metrics.get("harm_ratio_table"):
        st.caption("Sonda (N) a 6 meses con otras relaciones de daños (más alta = avisa antes, más falsas alarmas):")
        st.dataframe(pd.DataFrame(metrics["harm_ratio_table"]["N"]).round(3), hide_index=True)

    if metrics.get("subgroups"):
        st.subheader("¿Funciona igual en todos? (equidad, #30)")
        st.dataframe(E.subgroup_table(metrics["subgroups"]).round(3), hide_index=True)
        st.caption("Pacientes de prueba por sexo, edad e inicio. Sin cifra si hay menos de "
                   f"{E.MIN_SUBGROUP_EVENTS} eventos. Si un subgrupo va peor, baja el nivel de confianza de la ficha.")

    ev_sel = st.radio("Evento", ["N", "R"], horizontal=True,
                                  format_func=lambda x: {"N": "Nutrición (sonda)", "R": "Respiración (VNI)"}[x]) or "N"
    h_sel = st.radio("Horizonte", config.HORIZONS_MONTHS, index=1, horizontal=True, format_func=lambda x: f"{x} meses")
    g1, g2 = st.columns(2)
    g1.plotly_chart(ui.style_fig(viz.plot_calibration(pd.DataFrame(metrics["calibration"][f"{ev_sel}_{h_sel}m"]),
                                         f"Calibración a {h_sel} meses")), config={"displayModeBar": False})
    g2.plotly_chart(ui.style_fig(viz.plot_decision_curve(pd.DataFrame(metrics["decision_curve"][f"{ev_sel}_6m"]),
                                            "Curva de decisión a 6 meses")), config={"displayModeBar": False})

    st.subheader("Variables que eligió el modelo (LASSO) y su efecto")
    summ = pd.DataFrame(metrics["summary"])
    st.plotly_chart(ui.style_fig(viz.plot_forest(summ, ev_sel)), config={"displayModeBar": False})
    st.dataframe(summ[summ["evento"] == ev_sel][["descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "p", "HR_por_DE"]]
                 .round(3), hide_index=True)

    st.subheader("🔄 Cómo aprende Atempo con los pacientes de este hospital")
    st.markdown(
        "1. **En cada visita** el pronóstico se recalcula con toda la historia (automático).  \n"
        "2. **Recalibrar** (no necesita PRO-ACT): con los resultados de aquí, se ajustan los números para que "
        "«20 %» sea 20 de cada 100 *en este hospital*. No cambia el orden de los pacientes ni las explicaciones.  \n"
        "3. **Reentrenar** (necesita PRO-ACT en este ordenador): un modelo candidato con la **misma receta** que el "
        "vigente, con los datos base + los de aquí.  \n"
        "Nada cambia solo: cada cambio pasa una **puerta de calidad** y necesita **aprobación humana**; siempre se "
        "puede volver atrás.")
    st.info("**Sin profecía autocumplida.** Si Atempo avisa y por eso se adelanta la gastrostomía, esa fecha refleja "
            "nuestra decisión, no cuándo la necesitaba el paciente. Para aprender, la sonda y la VNI se definen solo por "
            "**criterios clínicos** (escala de deglución, FVC, disnea); si la intervención llegó antes de cumplirlos, "
            "el paciente cuenta como «seguido hasta ese día», no como evento.")

    local = retrain.collect_training_data(conn)
    info = retrain.local_summary(local)
    early = info["decisiones_tempranas"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Pacientes con seguimiento", info["pacientes"])
    k2.metric("Con criterios de sonda", info["eventos_N"])
    k3.metric("Con criterios de VNI", info["eventos_R"])
    k4.metric("Intervenciones antes de criterios", sum(early.values()) if early else 0,
              help="Se censuran en esa fecha (no cuentan como evento).")
    drift = retrain.detect_drift(metrics.get("train_feature_stats", {}), retrain.app_landmarks(conn))
    if len(drift):
        with st.expander("¿Se parecen mis pacientes a los de entrenamiento?"):
            st.dataframe(drift.round(2), hide_index=True)
            st.caption("Diferencia de medias estandarizada; |d| > 0,5 = se parecen poco → recalibrar cobra importancia.")

    def _cal_table(rep):
        rows = []
        for ev, r in rep.items():
            if not isinstance(r, dict):
                continue
            row = {"evento": {"N": "Sonda", "R": "VNI"}.get(ev, ev), "¿se corrige?": r.get("aplicado"),
                   "motivo": r.get("motivo", "")}
            for when, key in [("antes", "antes"), ("después", "después (validación cruzada)")]:
                if key in r:
                    row[f"riesgo medio {when}"] = f"{100 * r[key]['predicho_6m']:.1f} %"
                    row[f"pendiente {when}"] = round(r[key]["pendiente"], 2)
                    row["observado"] = f"{100 * r[key]['observado_6m']:.1f} %"
            rows.append(row)
        return pd.DataFrame(rows)

    st.markdown("##### Paso 2 · Recalibrar con los resultados de aquí")
    c1, c2 = st.columns(2)
    if c1.button("📏 Calcular recalibración", disabled=info["pacientes"] < config.RECALIBRATION_MIN_OUTCOMES,
                 help=f"Hacen falta {config.RECALIBRATION_MIN_OUTCOMES} pacientes con seguimiento y 10 con el evento."):
        new_model, rep = retrain.recalibrate(model, local)
        st.session_state["recal"] = (new_model, rep)
    if "recal" in st.session_state:
        new_model, rep = st.session_state["recal"]
        if "motivo" in rep:
            st.warning(rep["motivo"])
        else:
            st.dataframe(_cal_table(rep), hide_index=True)
            st.caption("«Después» medido con validación cruzada por paciente: cada uno, recalibrado sin sus datos.")
        if new_model is not None and c2.button("✅ Aplicar recalibración (aprobación humana)"):
            m2 = {**metrics, "local_recalibration": {k: {kk: vv for kk, vv in v.items() if kk != "corrección"}
                                                    for k, v in rep.items() if isinstance(v, dict)}}
            v = registry.save_version(new_model, m2, {**meta, "origin": "app (recalibración local)",
                                                      "app_patients": info["pacientes"]})
            registry.promote(v)
            n = predict.predict_all(conn, get_bundle(v))
            del st.session_state["recal"]
            st.success(f"{v} es el modelo vigente (recalibrado). Recalculados {n} pacientes.")
            st.rerun()

    st.markdown("##### Paso 3 · Reentrenar un candidato")
    b1, b2, b3 = st.columns(3)
    if b1.button("🧪 Entrenar candidato con los datos nuevos"):
        with st.spinner("Reentrenando con la misma receta que el modelo vigente (puede tardar unos minutos)…"):
            src = metrics.get("data_source", "synthetic")
            base_lm = retrain.landmarks_for_source(src)
            cand, cm = retrain.train_candidate(base_lm, local, src, active_model=model, active_metrics=metrics,
                                               active_meta=meta, n_jobs=4)
            v = registry.save_version(cand, cm, {**meta, "data_source": src, "origin": "app (reentreno)",
                                                 "app_patients": info["pacientes"]})
        ok, msg = retrain.passes_quality_gate(cm, metrics)
        st.session_state["candidate"] = (v, ok, msg, cm.get("local", {}))
    if "candidate" in st.session_state:
        v, ok, msg, loc = st.session_state["candidate"]
        (st.success if ok else st.error)(f"Candidato {v}: {msg}")
        if "candidato" in loc:
            st.dataframe(pd.DataFrame([{"modelo": name, "pacientes del hospital apartados": loc["pacientes_prueba"],
                                        "C sonda": r["N"]["C"], "C VNI": r["R"]["C"],
                                        "IPA sonda": r["N"]["IPA"], "IPA VNI": r["R"]["IPA"]}
                                       for name, r in [("vigente", loc["vigente"]), ("candidato", loc["candidato"])]]).round(3),
                         hide_index=True)
        st.caption("La banda de incertidumbre (50 modelos) del candidato se recalcula fuera de la app.")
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
