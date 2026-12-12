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
from pegasus import config, db, explain, features, guidelines, narrator, predict, registry, retrain, viz  # noqa: E402
from pegasus import decisions as DEC  # noqa: E402
from pegasus import evaluate as E  # noqa: E402

# Streamlit no recarga los módulos importados: así los cambios de la interfaz se ven sin reiniciar
import importlib  # noqa: E402
from pegasus import events as _events  # noqa: E402
for _m in (config, _events, db, DEC, explain, guidelines, narrator, retrain, predict, ui, agenda, viz, vista_paciente, acceso):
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
    if st.session_state.get("page") != page:
        st.session_state["came_from"] = st.session_state.get("page")      # para la flecha de volver
    if patient_id is not None:
        st.session_state["patient_id"] = int(patient_id)
        if page == "Nueva visita":
            st.session_state.update(nv_mode="Paciente ya registrado", nv_pid=int(patient_id), nv_direct=True)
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
    st.session_state["came_from"] = st.session_state.get("page", "Pacientes")
    st.session_state.update(patient_id=int(_qp["pid"]), page="Ficha")
    del st.query_params["pid"]
if "nv" in _qp:       # tarjetas de «Nueva visita»: paciente ya registrado o nuevo
    st.session_state.update(page="Nueva visita", nv_direct=False,
                            nv_mode="Paciente nuevo" if _qp["nv"] == "nuevo" else "Paciente ya registrado")
    st.session_state.pop("nv_pid", None)
    del st.query_params["nv"]
if "nvp" in _qp:      # elegir paciente en «Nueva visita»
    st.session_state.update(page="Nueva visita", nv_mode="Paciente ya registrado", nv_pid=int(_qp["nvp"]),
                            patient_id=int(_qp["nvp"]), nv_direct=False)
    del st.query_params["nvp"]
if "visita" in _qp:   # pulsar una cita de hoy en la agenda: empezar la visita (volver = a la agenda)
    st.session_state["came_from"] = st.session_state.get("page", "Agenda")
    st.session_state.update(patient_id=int(_qp["visita"]), page="Nueva visita", nv_mode="Paciente ya registrado",
                            nv_pid=int(_qp["visita"]), nv_direct=True)
    del st.query_params["visita"]

# ── Barra superior (sustituye a la barra lateral) ─────────────────────
patients = db.list_patients(conn)
# la ventana segura de la última visita, contada desde HOY (si la visita fue hace 2 meses, quedan 2 meses menos)
patients["safe_window_months"] = [ui.window_left(w_, v_) for w_, v_ in
                                  zip(patients["safe_window_months"], patients["last_visit"])]
if "patient_id" not in st.session_state and len(patients):
    st.session_state["patient_id"] = int(patients["patient_id"].iloc[0])
IS_PATIENT = auth["role"] == "paciente"
iface = "paciente" if IS_PATIENT else st.session_state.setdefault("iface", "clinico")
if st.session_state.get("page") not in PAGES:
    st.session_state["page"] = "Pacientes"   # pantalla inicial
_nav = {"Ficha": "Pacientes", "Nuevo paciente": "Pacientes"}.get(st.session_state["page"], st.session_state["page"])
_modelo = st.query_params.get("vista") == "modelo"   # «Modelo» no está en el menú: no se marca nada
st.session_state["nav"] = _nav if _nav in NAV and not _modelo else None


def _on_nav():
    v = st.session_state.get("nav")
    if "vista" in st.query_params:      # salir de «Modelo» al pulsar el menú
        del st.query_params["vista"]
    if v:
        if st.session_state.get("page") != v:
            st.session_state["came_from"] = st.session_state.get("page")
        st.session_state["page"] = v
        if v == "Nueva visita":
            for k in ("nv_mode", "nv_pid", "nv_direct"):
                st.session_state.pop(k, None)
    elif st.session_state["page"] in ("Ficha", "Nuevo paciente"):   # volver a pulsar «Pacientes» = volver a la lista
        st.session_state["page"] = "Pacientes"


st.markdown(ui.TOPBAR_CSS, unsafe_allow_html=True)
with st.container(key="topbar"):
    tb = st.columns([1.2, 4, 1.2], vertical_alignment="center")
    tb[0].markdown(ui.brand_html(), unsafe_allow_html=True)
    if iface == "clinico":
        tb[1].segmented_control("Menú", NAV, key="nav", on_change=_on_nav, label_visibility="collapsed")
    safe_risk, harm_ratio = config.SAFE_WINDOW_R_RISK, HARM_DEFAULT   # supuestos clínicos por defecto
    with tb[2].container(horizontal=True, horizontal_alignment="right", vertical_alignment="center",
                         gap="small", key="tb_right"):
        if iface == "clinico":         # «Modelo»: métricas, umbrales y cómo aprende (para el equipo)
            if st.button("Modelo", icon=":material/insights:", type="tertiary",
                         key="tb_modelo_on" if _modelo else "tb_modelo",
                         help="Cómo funciona el modelo, sus métricas y cómo aprende con este hospital"):
                st.query_params["vista"] = "modelo"
                st.rerun()
            st.markdown("<span class='tb-sep'></span>", unsafe_allow_html=True)
        with st.popover(auth["user"].capitalize()):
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
        _demo = patients[patients["origen"].fillna("app") != "proact"].assign(_o=patients["traffic_light"].map({"amarillo": 0, "rojo": 1}).fillna(9)).sort_values(["_o", "alias"])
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
                st.session_state[key] = narrator.narrate(explain.build_payload(hist_p["patient"], res_p, audience, lang),
                                                         local_only=hist_p["patient"].get("origen") == "proact")
        return st.session_state[key][0]

    agenda.seed_demo(conn, patients)   # demo: que haya agenda aunque el equipo no la haya abierto hoy
    agenda.seed_specialists(conn, patients)
    _ap = agenda.between(conn, date.today(), date.today() + timedelta(days=365), patients, all_kinds=True)
    _ap = _ap[_ap["patient_id"] == int(pid_p)] if len(_ap) else _ap
    appts_p = _ap[["day", "time", "kind"]].to_dict("records") if len(_ap) else []
    vista_paciente.render(pt=hist_p["patient"], res=res_p, lang=lang_p, narrate=_narrate, appts=appts_p)
    st.stop()

# ── Interfaz del EQUIPO CLÍNICO ───────────────────────────────────────

def fdate(iso, year=True):
    """«2026-11-26» → «26 nov 2026» (o «26 nov»)."""
    if iso is None or (not isinstance(iso, str) and pd.isna(iso)):
        return "—"
    d_ = date.fromisoformat(str(iso)[:10])
    return f"{d_.day} {MESES[d_.month - 1][:3]}" + (f" {d_.year}" if year else "")


def fmt_window(w, has_r=False):
    return ui.window_text(0.0 if has_r else w)


# ── Pacientes: la lista de trabajo del médico ─────────────────────────
ACTION = {"rojo": "Plantear gastrostomía", "amarillo": "Hablarlo · revisar ≤ 3 meses",
          "verde": "Seguimiento habitual", "gris": "Ya con sonda"}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


@st.cache_data(show_spinner=False, max_entries=200)
def visit_lights(pid: int, n_visits: int, version: str, safe_risk_: float, harm_: float) -> list:
    """Recomendación de Atempo en cada visita del paciente (para la línea de tiempo de la ficha)."""
    fr = db.history_to_frames(db.get_patient_history(conn, pid))
    return [predict.predict_from_frames(model, metrics, fr, i, safe_risk_, harm_)["prediction"]["traffic_light"]
            for i in range(len(fr["dates"]))]


@st.cache_data(show_spinner=False, max_entries=500)
def prev_light(pid: int, n_visits: int, version: str, safe_risk_: float, harm_: float):
    """Recomendación de Atempo en la visita anterior a la última (para «Cambios de color», #27)."""
    if n_visits < 2:
        return None
    fr = db.history_to_frames(db.get_patient_history(conn, pid))
    return predict.predict_from_frames(model, metrics, fr, len(fr["dates"]) - 2, safe_risk_, harm_)["prediction"]["traffic_light"]


CHANGE_DAYS = 30            # «desde la última reunión»: cambios en las visitas del último mes
LIGHT_RANK = {"verde": 0, "amarillo": 1, "rojo": 2, "gris": 3}


def light_changes(act: pd.DataFrame) -> pd.DataFrame:
    """Pacientes cuya última visita (del último mes) cambió la recomendación respecto a la anterior."""
    since = (date.today() - timedelta(days=CHANGE_DAYS)).isoformat()
    rows = []
    for _, r in act[act["last_visit"].fillna("") >= since].iterrows():
        now_ = r["traffic_light"]
        before = prev_light(int(r["patient_id"]), int(r["n_visits"] or 0), meta["version"], safe_risk, harm_ratio)
        if before and now_ and before != now_ and before != "gris":   # «con sonda» → otro: un 5b aislado sin confirmar
            rows.append({"patient_id": r["patient_id"], "alias": r["alias"], "before": before, "now": now_,
                         "worse": LIGHT_RANK.get(now_, 0) > LIGHT_RANK.get(before, 0)})
    out = pd.DataFrame(rows, columns=["patient_id", "alias", "before", "now", "worse"])
    return out.sort_values(["worse", "alias"], ascending=[False, True])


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
        SELECT v.patient_id, v.visit_date AS _vd, p.p_n_3m, p.p_n_6m, p.p_n_12m, p.p_r_3m, p.p_r_6m, p.p_r_12m,
               p.safe_window_months, p.traffic_light,
               ROW_NUMBER() OVER (PARTITION BY v.patient_id ORDER BY v.visit_date DESC, p.pred_id DESC) AS rn
        FROM predictions p JOIN visits v USING (visit_id)""", conn)
    lp = lp[lp["rn"] == 1].merge(patients.loc[patients["origen"] != "proact", ["patient_id", "alias", "last_visit"]],
                                 on="patient_id")      # sin los de seguimiento cerrado (PRO-ACT)
    lp["safe_window_months"] = [ui.window_left(w_, v_, today) for w_, v_ in zip(lp["safe_window_months"], lp["_vd"])]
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
                            f"AND {agenda.NEURO_SQL} GROUP BY patient_id", conn, params=(today.isoformat(),))
    w = cand.merge(nxt, on="patient_id", how="left")

    def months_to_next(r):
        if pd.notna(r["next_visit"]):
            return (date.fromisoformat(r["next_visit"]) - today).days / 30.44
        last = pd.to_datetime(r["last_visit"]) if pd.notna(r["last_visit"]) else pd.Timestamp(today)
        due = last + pd.Timedelta(weeks=ui.next_review_weeks(r["traffic_light"], r["safe_window_months"]))
        return max(0.0, (due.date() - today).days / 30.44)

    if len(w):
        w["m_next"] = w.apply(months_to_next, axis=1)
        closing = w[w["safe_window_months"].notna() & (w["safe_window_months"] != 0)      # 0 = ya usa VNI
                    & (w["safe_window_months"] <= w["m_next"])].sort_values("safe_window_months")
    else:
        closing = w


    no_appt = (cand[(cand["traffic_light"] == "rojo") & ~cand["patient_id"].isin(nxt["patient_id"])]
               .sort_values("safe_window_months", na_position="last"))   # plantear gastrostomía y sin cita
    return {"closing": closing, "no_appt": no_appt, "n3": n3, "n3lo": n3lo, "n3hi": n3hi, "n6": n6,
            "r3": r3, "r3lo": r3lo, "r3hi": r3hi}


UNIT_SEGS = [("gris", "Gastrostomía hecha", "#334155"), ("rojo", "Plantear ahora", "#A6322D"),
             ("amarillo", "Vigilar", "#D99894"), ("verde", "Estable", "#E2E8F0")]


def unit_card(pl: dict) -> None:
    """«Próximos 3 meses»: a quién citar o adelantar, qué preparar y cómo están hoy los pacientes."""
    act = patients[patients["origen"].fillna("app") != "proact"]   # los de PRO-ACT están cerrados: no cuentan
    tl = act["traffic_light"]

    def who(df, why):
        out = []
        for _, r in df.head(4).iterrows():
            w = r["safe_window_months"]
            win = "ventana: " + ui.window_text(w).lower()
            out.append(f'<a class="u-who" href="?pid={int(r["patient_id"])}&s=clinico" target="_self">'
                       f'<b>{ui.esc(r["alias"])}</b><span>{ui.esc(why(r) or win)}</span><i>›</i></a>')
        more = f'<div class="u-more">y {len(df) - 4} más</div>' if len(df) > 4 else ""
        return "".join(out) + more

    todo = ""
    if len(pl["no_appt"]):
        todo += (f'<div class="u-t">Sin cita · plantear gastrostomía <em>{len(pl["no_appt"])}</em></div>'
                 + who(pl["no_appt"], lambda r: None))
    if len(pl["closing"]):
        todo += (f'<div class="u-t">Adelantar la cita <em>{len(pl["closing"])}</em></div>'
                 + who(pl["closing"], lambda r: ("la ventana ya se habrá cerrado" if r["safe_window_months"] < 0 else
                                                 f'la ventana se cierra en {ui.window_text(r["safe_window_months"]).lower()}, '
                                                 'antes de su cita')))
    if not todo:
        todo = ('<div class="u-ok">Todo al día: quien debe hablar de la gastrostomía ya tiene cita '
                'antes de que se le cierre la ventana.</div>')
    ch = light_changes(act)
    if len(ch):
        lab_ = {k: lab for k, lab, _ in UNIT_SEGS}
        col_ = {k: c for k, _, c in UNIT_SEGS}
        items = "".join(
            f'<a class="u-who" href="?pid={int(r["patient_id"])}&s=clinico" target="_self"><b>{ui.esc(r["alias"])}</b>'
            f'<span><i class="u-dot" style="background:{col_.get(r["before"], "#CBD5E1")}"></i>{ui.esc(lab_.get(r["before"], "—"))}'
            f' → <i class="u-dot" style="background:{col_.get(r["now"], "#CBD5E1")}"></i><b class="u-now">'
            f'{ui.esc(lab_.get(r["now"], "—"))}</b></span><i>›</i></a>' for _, r in ch.head(5).iterrows())
        more = f'<div class="u-more">y {len(ch) - 5} más</div>' if len(ch) > 5 else ""
        n_w = int(ch["worse"].sum())
        todo += (f'<div class="u-t">Cambios de color · último mes <em>{len(ch)}</em></div>'
                 f'<div class="u-sub">{n_w} {"empeora" if n_w == 1 else "empeoran"} y {len(ch) - n_w} '
                 f'{"mejora" if len(ch) - n_w == 1 else "mejoran"} respecto a su visita anterior: para la reunión del equipo.</div>'
                 + items + more)

    def rng(lo, hi):
        lo, hi = int(round(lo)), int(round(hi))
        return f"entre {lo} y {hi}" if hi > lo else ""

    g = [(lab, int((tl == key).sum()), col) for key, lab, col in UNIT_SEGS]
    parts = "".join(f'<span title="{lab}: {k}" style="flex:{k};background:{col}"></span>' for lab, k, col in g if k)
    legend = "".join(f'<span class="u-leg"><i style="background:{col}"></i>{lab} <b>{k}</b></span>' for lab, k, col in g)
    vni = int((act["safe_window_months"] == 0).sum())
    st.markdown(
        f'<div class="u-card"><div class="u-head"><span>Próximos 3 meses</span></div>'
        f'<div class="u-n">{len(act)} pacientes en seguimiento</div>{todo}'
        f'<div class="u-t">Qué preparar</div><div class="u-prep">'
        f'<div><b>≈ {pl["n3"]:.0f}</b><span>gastrostomías</span><small>{rng(pl["n3lo"], pl["n3hi"])}</small></div>'
        f'<div><b>≈ {pl["r3"]:.0f}</b><span>inicios de VNI</span><small>{rng(pl["r3lo"], pl["r3hi"])}</small></div></div>'
        f'<div class="u-t">Cómo están hoy</div><div class="u-bar">{parts}</div>'
        f'<div class="u-legend">{legend}<span class="u-leg"><i style="background:#2F5D8A"></i>Con VNI <b>{vni}</b></span></div>'
        f'</div>', unsafe_allow_html=True)


if page == "Agenda":
    agenda.ensure_table(conn)
    agenda.seed_demo(conn, patients)
    today = date.today()
    sel = st.session_state.setdefault("agenda_day", today)
    first = sel.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    last = nxt - timedelta(days=1)
    prv = (first - timedelta(days=1)).replace(day=1)
    g0 = first - timedelta(days=first.weekday())
    weeks = ((last - g0).days // 7) + 1
    g1 = g0 + timedelta(days=7 * weeks - 1)
    ev = agenda.month_events(conn, g0, g1, patients, today)
    snap = clinical_snapshot(conn)
    prio = {"rojo": 0, "amarillo": 1, "gris": 2, "verde": 3}

    # Cabecera: el día elegido manda (por defecto, hoy)
    h1, h2 = st.columns([2.3, 1], gap="medium")   # mismas columnas que el cuerpo: todo alineado
    with h1:
        day_title = "Hoy" if sel == today else f"{DIAS[sel.weekday()].capitalize()} {sel.day}"
        ui.page_header("Agenda", day_title, f"{DIAS[sel.weekday()].capitalize()}, {sel.day} de {MESES[sel.month - 1]} de {sel.year}")
    with h2:
        st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
        if st.button("＋  Nueva cita", width="stretch", type="primary", key="new_appt_btn"):
            for k in ("nv_mode", "nv_pid", "nv_direct"):    # que elija: paciente ya registrado o nuevo
                st.session_state.pop(k, None)
            go("Nueva visita")

    left, right = st.columns([2.3, 1], gap="medium")

    # ── Izquierda: las visitas del día, de la más urgente a la menos ──
    with left.container(key="dayleft"):
        day_ev = ev[ev["day"] == sel.isoformat()] if len(ev) else ev
        if day_ev.empty:
            st.markdown("<div class='plist'><div class='pg-note' style='padding:22px 12px'>Sin visitas este día. "
                        "Elige otro día en el calendario o crea una cita.</div></div>", unsafe_allow_html=True)
        else:
            future = day_ev[~day_ev["past"].astype(bool)]
            if len(future):     # resumen del día, visible arriba
                pl = agenda.day_payload(future.drop(columns=["alias", "traffic_light"])
                                        .merge(patients, on="patient_id", how="left"), snap)
                key = ("brief", sel.isoformat(), len(future), meta["version"])
                if key not in st.session_state:
                    _px = set(patients.loc[patients["origen"] == "proact", "patient_id"])
                    st.session_state[key] = agenda.briefing(pl, local_only=bool(set(future["patient_id"]) & _px))
                text, used = st.session_state[key]
                lead = text.split("\n- ")[0].split("\n\n")[0].strip()
                rest = text[len(lead):].strip()
                st.markdown(f"<div class='day-brief'>{ui.md_inline(lead)}</div>", unsafe_allow_html=True)
                if rest and not used.startswith("plantillas"):    # el LLM redacta más: se puede desplegar
                    with st.expander("Leer el resumen completo"):
                        st.markdown(rest)
                        st.markdown(f"<div class='pg-note'>Redactado con: {used}.</div>", unsafe_allow_html=True)

            d2 = day_ev.merge(snap, on="patient_id", how="left").merge(
                patients[["patient_id", "birth_year", "sex", "onset_site", "safe_window_months", "p_n_6m", "p_r_6m"]],
                on="patient_id", how="left")
            d2 = d2.assign(_p=d2["traffic_light"].map(prio).fillna(4)).sort_values(["past", "_p", "time"])

            def risk(lab, v, col):
                if v is None or pd.isna(v):
                    return ""
                return (f'<div class="dl-risk"><span class="dl-rl">{lab}</span><span class="pl-mb"><span style="width:'
                        f'{max(3, min(100, 100 * v)):.0f}%;background:{col}"></span></span><b>{100 * v:.0f} %</b></div>')

            rows = ['<div class="pl-row dl-row pl-head"><span></span><span>Hora</span><span>Paciente</span>'
                    '<span>Qué hacer</span><span>Ventana</span><span>Riesgo a 6 meses</span><span></span></div>']
            for _, r in d2.iterrows():
                past = bool(r["past"])
                tlc = r["traffic_light"]
                age = f"{today.year - int(r['birth_year'])} años" if pd.notna(r["birth_year"]) else ""
                bits = [age, {"F": "mujer", "M": "hombre"}.get(r["sex"], ""),
                        r["onset_site"] if pd.notna(r["onset_site"]) else ""]
                kind = r["kind"] or "Revisión"
                if kind not in ("Revisión", "Visita realizada"):
                    bits.append(kind)                     # el motivo solo si no es la revisión de siempre
                meta_ = " · ".join(x for x in bits if x)
                w = r["safe_window_months"]
                no_pred = tlc is None or (isinstance(tlc, float) and pd.isna(tlc))   # aún sin visitas
                vent = "" if past or no_pred or tlc == "gris" else ui.window_text(w)
                if past:
                    what = ('<span class="pl-s">Hecha · pronóstico actualizado</span>' if r.get("done") == True  # noqa: E712
                            else '<span class="pl-s">Visita realizada</span>')
                    rk = ""
                else:
                    what = ui.pill(tlc)
                    rk = ((f'<div class="dl-risk"><span class="dl-rl">Sonda</span><span class="dl-done">ya la lleva</span></div>'
                           if tlc == "gris" else risk("Sonda", r["p_n_6m"], ui.C_N))
                          + (f'<div class="dl-risk"><span class="dl-rl">VNI</span><span class="dl-done">en curso</span></div>'
                             if w == 0 else risk("VNI", r["p_r_6m"], ui.C_R)))   # lo que ya ha llegado no se predice
                pid_r = int(r["patient_id"])
                start = (not past) and sel == today          # cita de hoy pendiente: empezar la visita
                go_href = f"?visita={pid_r}&s=clinico" if start else f"?pid={pid_r}&s=clinico"
                tail = (f'<a class="dl-ficha" href="?pid={pid_r}&s=clinico" target="_self" title="Abrir la ficha">Ficha</a>'
                        if start else '<span class="row-chev">›</span>')
                rows.append(
                    f'<div class="pl-row dl-row{" dl-past" if past else ""}{" dl-start" if start else ""}">'
                    f'<a class="dl-go" href="{go_href}" target="_self" '
                    f'title="{"Empezar la visita" if start else "Abrir la ficha"}"></a>'
                    f'<span class="pl-bar" style="background:{"#E2E8F0" if past else ui.LIGHT_COLOR.get(tlc, "#E2E8F0")}"></span>'
                    f'<span class="row-time">{r["time"] or "—"}</span>'
                    f'<span class="dl-who"><div class="row-name">{ui.esc(r["alias"])}</div><div class="row-sub">{ui.esc(meta_)}</div></span>'
                    f'<span>{what}</span><span class="pl-v dl-win">{ui.esc(vent)}</span>'
                    f'<span>{rk}</span>{tail}</div>')
            st.markdown('<div class="plist">' + "".join(rows) + '<div class="dl-foot">Ordenadas por urgencia y hora. Pulsa una cita de hoy para empezar la visita '
                        '(ya rellena con la anterior); «Ficha» abre su historia.</div></div>', unsafe_allow_html=True)

    # ── Derecha: calendario pequeño para cambiar de día, y la unidad ──
    with right:
        with st.container(border=True, key="minical"):
            m1, m2, m3, m4 = st.columns([4, 1, 1.6, 1], vertical_alignment="center", gap=None)
            m1.markdown(f"<div class='mc-title'>{MESES[first.month - 1].capitalize()} {first.year}</div>",
                        unsafe_allow_html=True)
            if m2.button("‹", help="Mes anterior", type="tertiary"):
                st.session_state["agenda_day"] = prv
                st.rerun()
            if m3.button("Hoy", type="tertiary"):
                st.session_state["agenda_day"] = today
                st.rerun()
            if m4.button("›", help="Mes siguiente", type="tertiary"):
                st.session_state["agenda_day"] = nxt
                st.rerun()
            fut = ev[~ev["past"].astype(bool)] if len(ev) else ev
            rows_html = []
            for w in range(weeks):
                cells = []
                for k in range(7):
                    d = g0 + timedelta(days=7 * w + k)
                    de = fut[fut["day"] == d.isoformat()] if len(fut) else fut
                    mark = ""
                    if len(de):
                        hot = (de["traffic_light"] == "rojo").any()
                        mark = f'<span class="mc-n{" hot" if hot else ""}">{len(de)}</span>'
                    cls = " ".join(c for c in ["today" if d == today else "", "sel" if d == sel else "",
                                               "out" if d.month != first.month else ""] if c)
                    cells.append(f'<td class="{cls}"><a href="?d={d.isoformat()}&s=clinico" target="_self">'
                                 f'<span class="mc-d">{d.day}</span>{mark}</a></td>')
                rows_html.append("<tr>" + "".join(cells) + "</tr>")
            head = "".join(f"<th>{x}</th>" for x in ["L", "M", "X", "J", "V", "S", "D"])
            st.markdown(f'<table class="mcal"><thead><tr>{head}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>'
                        '<div class="mc-leg"><span class="mc-n">2</span> visitas &nbsp; <span class="mc-n hot">2</span> alguna prioritaria</div>',
                        unsafe_allow_html=True)
        unit_card(planning_data())


elif page == "Pacientes":
    today = date.today()
    p = patients.merge(clinical_snapshot(conn), on="patient_id", how="left")
    dec = db.last_decisions(conn).set_index("patient_id")
    p["dec"] = [dec.loc[i].to_dict() if i in dec.index else None for i in p["patient_id"]]
    p["grupo"] = [DEC.group(l_ if isinstance(l_, str) else None, d_, today) for l_, d_ in zip(p["traffic_light"], p["dec"])]
    closed = p["origen"].eq("proact")          # importados de PRO-ACT: seguimiento ya cerrado (sirven para aprender)
    act = p[~closed]
    n_talk = int((act["grupo"] == "hablar").sum())

    h1, h2 = st.columns([4, 1], vertical_alignment="bottom")
    with h1:
        ui.page_header(f"{DIAS[today.weekday()]}, {today.day} de {MESES[today.month - 1]}", "Pacientes",
                       f"{len(act)} en seguimiento" + (f" · {n_talk} para hablar de la gastrostomía"
                                                       if n_talk else ""))
    with h2:
        if st.button("Nuevo paciente", icon=":material/add:", type="primary", width="stretch", key="px_new"):
            st.session_state.update(nv_mode="Paciente nuevo", nv_direct=True)   # alta y primera visita a la vez
            st.session_state.pop("nv_pid", None)
            go("Nueva visita")

    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="px_tools"):
        q = st.text_input("Buscar", placeholder="Buscar por alias…", label_visibility="collapsed",
                          icon=":material/search:", key="px_q")
        scope = "activos"
        if closed.any():
            scope = st.segmented_control("Qué pacientes", ["activos", "cerrados"], default="activos", key="px_scope",
                                         label_visibility="collapsed",
                                         format_func=lambda x: {"activos": f"En seguimiento · {len(act)}",
                                                                "cerrados": f"Cerrados · {int(closed.sum())}"}[x]) \
                or "activos"

    rows_df = p[closed] if scope == "cerrados" else act
    if q:
        rows_df = p[p["alias"].str.contains(q, case=False, regex=False)]

    GROUPS = [("hablar", "Hablar de la gastrostomía", "rojo",
               "Riesgo alto de necesitar sonda o la ventana segura se cierra en menos de 3 meses."),
              ("vigilar", "Vigilar de cerca", "amarillo", "El riesgo sube: revisión antes de lo habitual."),
              ("decidido", "Decisión tomada", None, "Ya se ha decidido con la persona: Atempo no insiste salvo que "
                                                     "la situación empeore."),
              ("estable", "Estables", "verde", "Riesgo bajo por ahora."),
              ("sonda", "Con sonda", "gris", "Ya llevan gastrostomía."),
              ("sin", "Sin pronóstico", None, "Aún no tienen visitas.")]

    def ventana(w):
        return ui.window_text(w)

    def minibar(v, col):
        if v is None or pd.isna(v):
            return '<span class="px-na">—</span>'
        return (f'<span class="px-mb"><span style="width:{max(3, min(100, 100 * v)):.0f}%;background:{col}"></span>'
                f'</span><span class="px-pct">{100 * v:.0f} %</span>')

    def row(r, muted=False):
        tlc = r["traffic_light"] if isinstance(r["traffic_light"], str) else None
        age = f"{today.year - int(r['birth_year'])} años" if pd.notna(r["birth_year"]) else ""
        meta = " · ".join(x for x in [age, {"F": "mujer", "M": "hombre"}.get(r["sex"], ""),
                                       r["onset_site"] if pd.notna(r["onset_site"]) else ""] if x)
        d_ = r["dec"]
        tag = DEC.describe(d_)
        again = DEC.respected(d_, tlc, today)[1] if d_ else None
        tag_html = (f'<span class="px-tag{" px-tag-warn" if again else ""}">{ui.esc(tag)}</span>' if tag else "")
        delta = r["alsfrs_delta"]
        dtxt = "" if delta is None or pd.isna(delta) or delta == 0 else f'<span class="px-d">{delta:+.0f}</span>'
        als = "—" if pd.isna(r["alsfrs"]) else f"{r['alsfrs']:.0f}"
        fvc = "—" if pd.isna(r["fvc"]) else f"{r['fvc']:.0f} %"
        return (f'<a class="px-row{" px-muted" if muted else ""}" href="?pid={int(r["patient_id"])}&s=clinico" '
                f'target="_self"><span class="px-bar" style="background:{"#E2E8F0" if muted else ui.LIGHT_COLOR.get(tlc, "#E2E8F0")}"></span>'
                f'<span class="px-who"><b>{ui.esc(r["alias"])}</b>{tag_html}<small>{ui.esc(meta)}</small></span>'
                f'<span class="px-v">{ui.esc("—" if tlc is None or tlc == "gris" or muted else ventana(r["safe_window_months"]))}</span>'
                f'<span>{"<span class=px-na>Ya la lleva</span>" if tlc == "gris" else minibar(r["p_n_6m"], ui.C_N)}</span>'
                f'<span>{"<span class=px-na>En curso</span>" if r["safe_window_months"] == 0 else minibar(r["p_r_6m"], ui.C_R)}</span>'
                f'<span class="px-v">{als}{dtxt}</span><span class="px-v">{fvc}</span>'
                f'<span class="px-s">{fdate(r["last_visit"]) if r["last_visit"] else "—"}</span>'
                f'<span class="px-chev">›</span></a>')

    head = ('<div class="px-row px-head"><span></span><span>Paciente</span><span>Ventana segura</span>'
            '<span>Sonda · 6 m</span><span>VNI · 6 m</span><span>ALSFRS-R</span><span>FVC</span>'
            '<span>Última visita</span><span></span></div>')
    html = []
    if scope == "cerrados" and not q:
        st.markdown("<div class='px-note'><b>Seguimiento cerrado.</b> Pacientes reales de PRO-ACT que el modelo no vio "
                    "al entrenar, con su evolución completa, como si este hospital ya los hubiera seguido. No reciben "
                    "avisos: sirven para que Atempo aprenda y se compruebe (Modelo › Cómo aprende). Nunca se envían a "
                    "un LLM externo.</div>", unsafe_allow_html=True)
        html.append(head + "".join(row(r, muted=True) for _, r in rows_df.sort_values("alias").iterrows()))
    else:
        rows_df = rows_df.sort_values(["safe_window_months", "p_n_6m"], ascending=[True, False], na_position="last")
        for key, title, light_, desc in GROUPS:
            g = rows_df[rows_df["grupo"] == key]
            if g.empty:
                continue
            dot_ = ui.dot(light_) if light_ else "<span class='px-dot0'></span>"
            html.append(f"<div class='px-group'><div class='px-gh'>{dot_}<b>{title}</b><span class='px-n'>{len(g)}</span>"
                        f"<span class='px-gd'>{desc}</span></div>"
                        + head + "".join(row(r, muted=r["origen"] == "proact") for _, r in g.iterrows()) + "</div>")
        if not html:
            html.append("<div class='px-group'><div class='px-empty'>Ningún paciente coincide.</div></div>")
    st.markdown("".join(html), unsafe_allow_html=True)

# ── Ficha ─────────────────────────────────────────────────────────────
elif page == "Ficha":
    pid = st.session_state.get("patient_id")
    if pid not in set(patients["patient_id"]):
        go("Pacientes")
    pid = int(pid)
    src = "Agenda" if st.session_state.get("came_from") == "Agenda" else "Pacientes"
    if st.button(f"Volver {'a la agenda' if src == 'Agenda' else 'a pacientes'}", type="tertiary", key="fi_back",
                 icon=":material/arrow_back:"):
        go(src)
    hist = db.get_patient_history(conn, pid)
    pt = hist["patient"]
    frames = db.history_to_frames(hist)
    sexo = "mujer" if pt["sex"] == "F" else "hombre"
    age_ = f"{date.today().year - int(pt['birth_year'])} años · " if pt.get("birth_year") else ""
    hd1, hd2 = st.columns([2.2, 1.3], vertical_alignment="bottom")
    with hd1:
        ui.page_header("Ficha del paciente", pt["alias"],
                       f"{age_}{sexo} · inicio {pt['onset_site'] or '—'} · {'con' if pt['riluzole'] else 'sin'} riluzol")
    with hd2.container(horizontal=True, horizontal_alignment="right", gap="small", key="fi_actions"):
        if st.button("Nueva visita", icon=":material/add:", type="primary", key="fi_new",
                     disabled=pt.get("origen") == "proact"):
            go("Nueva visita", pid)
    if pt.get("origen") == "proact":
        st.markdown("<div class='md-note' style='margin:0 0 14px'><b>Seguimiento cerrado · paciente de PRO-ACT.</b> "
                    "Su evolución ya es conocida: sirve para que Atempo aprenda y se compruebe, no para decidir. "
                    "Las explicaciones se redactan con plantillas: nada de este paciente sale del ordenador.</div>",
                    unsafe_allow_html=True)
    saved = st.session_state.get("visit_saved")
    if saved and saved["pid"] == pid:          # venimos de guardar una visita: qué ha pasado, en una tarjeta
        st.session_state.pop("visit_saved")
        vd = date.fromisoformat(saved["date"])

        def move(lab, pair):
            b, a = pair
            if b is None:
                return f"<li>{lab} a 6 meses: <b>{100 * a:.0f} %</b></li>"
            dd = round(100 * a) - round(100 * b)       # lo mismo que se lee en pantalla
            trend = "sin cambios" if dd == 0 else f"{'sube' if dd > 0 else 'baja'} {abs(dd)} {'punto' if abs(dd) == 1 else 'puntos'}"
            return f"<li>{lab} a 6 meses: {100 * b:.0f} % → <b>{100 * a:.0f} %</b> ({trend})</li>"

        lb, la = saved["light"]
        if saved["first"]:
            head = "Primera visita guardada: ya tiene su primer pronóstico."
        elif lb != la:
            head = f"Visita guardada: la recomendación cambia a «{ui.LIGHT_LABEL.get(la, '—')}»."
        else:
            head = "Visita guardada: pronóstico recalculado con toda su historia."
        bk = saved["booked"]
        nxt = (f"<li>Próxima revisión: <b>{date.fromisoformat(bk[0]).day} de {MESES[date.fromisoformat(bk[0]).month - 1]}"
               f" a las {bk[1]}</b>, ya en la agenda.</li>" if bk else
               f"<li>Próxima revisión recomendada: en <b>{saved['weeks']} semanas</b> (sin cita creada).</li>")
        warns = "".join(f"<li class='vs-w'>{ui.esc(w)}</li>" for w in saved["warn"])
        st.markdown(
            f"<div class='vs-card'><div class='vs-h'>✓ {ui.esc(head)}</div>"
            f"<div class='vs-sub'>Visita del {vd.day} de {MESES[vd.month - 1]}. Abajo tienes la ficha completa: "
            f"qué recomienda Atempo, qué ha cambiado y por qué.</div>"
            f"<ul>{move('Riesgo de necesitar sonda', saved['n'])}{move('Riesgo de criterios de VNI', saved['r'])}"
            f"{nxt}{warns}</ul></div>", unsafe_allow_html=True)

    if frames["alsfrs"].empty:
        st.info("Este paciente aún no tiene visitas.")
        if st.button("Añadir la primera visita", type="primary"):
            go("Nueva visita", pid)
        st.stop()

    dates = frames["dates"]
    idx = len(dates) - 1
    if len(dates) > 1:   # línea de tiempo: un punto por visita, del color de lo que recomendó Atempo entonces
        cols_ = [ui.LIGHT_COLOR.get(l_, "#CBD5E1")
                 for l_ in visit_lights(pid, len(dates), meta["version"], safe_risk, harm_ratio)]
        yr = len({pd.to_datetime(d_).year for d_ in dates}) > 1
        mes = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
        lab = lambda i: (f"{pd.to_datetime(dates[i]).day} {mes[pd.to_datetime(dates[i]).month - 1]}"  # noqa: E731
                         + (f" {str(pd.to_datetime(dates[i]).year)[2:]}" if yr else ""))
        kt = f"fi_tl_{pid}"
        cur = st.session_state.get(kt)
        cur = len(dates) - 1 if cur is None else cur
        st.markdown(
            "<style>" + "".join(f".st-key-fi_tl [data-testid='stButtonGroup'] button:nth-of-type({i + 1})::before"
                                f"{{background:{c_}}}" for i, c_ in enumerate(cols_)) + "</style>"
            f"<div class='tl-head'><span class='dc-k' style='margin:0'>Visitas</span>"
            f"<span class='tl-now'>{'Estás viendo la visita ' + str(cur + 1) + ' de ' + str(len(dates)) + ': el pronóstico tal como salió ese día' if cur != len(dates) - 1 else 'Pulsa una visita para ver el pronóstico tal como salió ese día'}</span></div>",
            unsafe_allow_html=True)
        with st.container(key="fi_tl"):
            idx = st.segmented_control("Ver el pronóstico tal como salió en una visita anterior",
                                       list(range(len(dates))), default=len(dates) - 1, key=kt, format_func=lab,
                                       label_visibility="collapsed")
        idx = len(dates) - 1 if idx is None else idx
    is_last = idx == len(dates) - 1
    res = predict.predict_from_frames(model, metrics, frames, idx, safe_risk, harm_ratio)
    res["model"] = {"version": meta["version"], "c_index_N": metrics["models"]["main"]["N"]["c_index"]}
    prev = predict.predict_from_frames(model, metrics, frames, idx - 1, safe_risk, harm_ratio) if idx > 0 else None
    pr, f = res["prediction"], res["features"]
    a = frames["alsfrs"]
    light = pr["traffic_light"]

    if not is_last:
        st.markdown(f"<div class='px-note' style='margin:0 0 14px'><b>Visita del {fdate(dates[idx])}.</b> En «Evolución», "
                    "lo que queda a la derecha de la línea «hoy» es lo que pasó después: compáralo con lo que predecía "
                    "el modelo.</div>", unsafe_allow_html=True)

    # ── La decisión: qué recomienda Atempo y qué se ha decidido con la persona (#25) ──────────
    weeks = ui.next_review_weeks(light, pr.get("safe_window_months"))
    nxt_day = pd.to_datetime(dates[idx]) + pd.Timedelta(weeks=weeks)
    fv_now = ui._nearest(frames["fvc"], "fvc_pct", a["day"].iloc[idx])
    fv_now = fv_now[0] if fv_now else None
    decs = hist["decisions"]
    last_dec = decs.iloc[-1].to_dict() if len(decs) else None
    ok_dec, again = DEC.respected(last_dec, light) if last_dec else (False, None)

    def pp(key):
        if prev is None:
            return ""
        d = round(100 * pr[key]) - round(100 * prev["prediction"][key])
        return "" if d == 0 else f" <span class='dc-d'>({d:+d} {'punto' if abs(d) == 1 else 'puntos'} desde la anterior)</span>"

    win = pr.get("safe_window_months")                   # contada desde la visita que se mira
    v_day = date.fromisoformat(str(dates[idx])[:10])
    from_today = is_last and pt.get("origen") != "proact"     # seguimiento cerrado: se queda en su última visita
    left = ui.window_left(win, dates[idx]) if from_today else win   # la última visita: contada desde hoy
    why = []
    if light == "gris":
        pass                                              # ya lleva sonda: la ventana no aplica
    elif win == 0:
        why.append(("resp", "<b>Ya usa VNI</b>: la respiración ya está afectada; si la gastrostomía está indicada, "
                            "cuanto antes, más segura."))
    elif left is not None and left < 0:
        why.append(("resp", f"<b>La ventana segura ya se habrá cerrado</b>: en la visita del {fdate(dates[idx])} "
                            f"quedaban ≈ {win:.0f} meses. Conviene verle pronto."))
    elif win is not None and win == win:
        end = v_day + timedelta(days=round(win * 30.44))
        why.append(("resp", f"<b>Ventana segura de {ui.window_text(left)}</b> "
                            f"(hasta {ui.month_year(end)}): después, la respiración hará el procedimiento más "
                            "arriesgado."))
    else:
        why.append(("resp", "<b>Ventana segura de más de 12 meses</b>: el riesgo de necesitar VNI es bajo durante el próximo año."))
    why.append(("n", f"<b>{100 * pr['p_n_6m']:.0f} %</b> de probabilidad de necesitar sonda en 6 meses{pp('p_n_6m')}"))
    for tf in res["top_factors"]["N"][:2]:
        txt = explain.factor_text(tf)
        main_, _, ref = txt.partition(" (lo típico")
        name_, _, val_ = main_.partition(" = ")
        why.append(("up" if tf.get("direction") == "+" else "down",
                    f"{ui.esc(name_)}{': <b>' + ui.esc(val_) + '</b>' if val_ else ''}"
                    + (f" <span class='dc-ref'>(lo típico{ui.esc(ref)}</span>" if ref else "")))
    lvl, lvl_txt, _ = ui.peg_risk_by_fvc(fv_now)
    if fv_now is not None:
        why.append(("fvc", f"<b>Riesgo del procedimiento hoy: {lvl.lower()}</b> · {ui.esc(lvl_txt)}"))
    ico = {"resp": "air", "n": "restaurant", "up": "arrow_upward", "down": "arrow_downward", "fvc": "monitor_heart"}

    with st.container(key="fi_dec"):
        d1, d2 = st.columns([1.35, 1], gap="large")
        with d1:
            st.markdown(
                "<div class='dc-k'>Lo que recomienda Atempo</div>"
                f"<div class='dc-rec'>{ui.pill(light)}</div>"
                f"<div class='dc-msg'>{ui.esc(pr['message'])}</div>"
                "<div class='dc-k' style='margin-top:16px'>Por qué</div><ul class='dc-why'>"
                + "".join(f"<li><span class='material-symbols-rounded dc-i dc-{k}'>{ico[k]}</span><span>{t}</span></li>"
                          for k, t in why)
                + "</ul>"
                f"<div class='dc-next'>Próxima revisión recomendada: <b>en {weeks} semanas</b>, hacia el "
                f"{nxt_day.day} de {MESES[nxt_day.month - 1]}.</div>", unsafe_allow_html=True)
        with d2:
            st.markdown("<div class='dc-k'>Lo que se ha decidido con la persona</div>", unsafe_allow_html=True)
            if last_dec:
                head_ = DEC.describe(last_dec)
                note_ = last_dec.get("note")
                st.markdown(
                    f"<div class='dc-state'>{ui.esc(head_)}</div>"
                    + (f"<div class='dc-note'>«{ui.esc(note_)}»</div>" if note_ else "")
                    + (f"<div class='dc-again'>Atempo vuelve a avisar: {ui.esc(again)}.</div>" if again else
                       ("<div class='dc-ok'>Respetada: la lista no insiste salvo que la situación empeore.</div>"
                        if ok_dec and last_dec["status"] in ("rechazada", "pospuesta") else "")),
                    unsafe_allow_html=True)
            else:
                st.markdown("<div class='dc-state dc-none'>Aún no se ha registrado nada</div>"
                            "<div class='dc-note'>Atempo recomienda; decidís el equipo y la persona. Lo que decidáis "
                            "queda aquí y en la lista de pacientes.</div>", unsafe_allow_html=True)
            if pt.get("origen") != "proact":
                kd = f"fi_dec_{pid}"
                choice = st.segmented_control("Registrar", list(DEC.STATUS), key=kd, label_visibility="collapsed",
                                              format_func=lambda k: DEC.STATUS[k][0])
                if choice:
                    with st.container(key="fi_dec_form"):
                        c1_, c2_ = st.columns(2)
                        when = c1_.date_input("Fecha", value=date.today(), format="DD/MM/YYYY", key=f"{kd}_d")
                        until = (c2_.date_input("¿Hasta cuándo?", value=date.today() + timedelta(days=90),
                                                format="DD/MM/YYYY", key=f"{kd}_u") if choice == "pospuesta" else None)
                        note = st.text_input("Nota (opcional)", key=f"{kd}_n",
                                             placeholder="p. ej. quiere hablarlo con su familia")
                        if st.button("Guardar decisión", type="primary", icon=":material/check:", key=f"{kd}_save",
                                     width="stretch"):
                            light_now = (light if is_last else      # la recomendación de HOY, no la de la visita que se mira
                                         visit_lights(pid, len(dates), meta["version"], safe_risk, harm_ratio)[-1])
                            db.add_decision(conn, pid, choice, when, until, light=light_now, note=note)
                            for k_ in (kd, f"{kd}_d", f"{kd}_u", f"{kd}_n"):
                                st.session_state.pop(k_, None)
                            st.toast("Decisión guardada")
                            st.rerun()
            if len(decs) > 1:
                st.markdown("<div class='dc-k' style='margin-top:14px'>Historial</div><ul class='dc-hist'>"
                            + "".join(f"<li><span>{fdate(r_['decision_date'])}</span>"
                                      f"{ui.esc(DEC.STATUS[r_['status']][1])}"
                                      + (f" <em>«{ui.esc(r_['note'])}»</em>" if r_.get('note') else "") + "</li>"
                                      for r_ in decs.iloc[::-1].iloc[1:].to_dict("records")) + "</ul>",
                            unsafe_allow_html=True)

            @st.dialog("VNI o fallecimiento")
            def outcome_dialog():
                st.markdown("<div class='pg-note' style='margin-bottom:10px'>Lo que ha pasado de verdad: sirve para "
                            "comprobar el modelo y para que aprenda (Modelo › Cómo aprende). La gastrostomía se "
                            "registra arriba, en la decisión.</div>", unsafe_allow_html=True)
                with st.form("outcome"):
                    o1, o2 = st.columns(2)
                    et = o1.selectbox("Qué ha pasado", ["NIV", "death"],
                                      format_func=lambda x: {"NIV": "Inicio de VNI", "death": "Fallecimiento"}[x])
                    ed = o2.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
                    if st.form_submit_button("Guardar", type="primary"):
                        db.add_outcome(conn, pid, et, ed)
                        st.rerun()
                prev_out = db.get_patient_history(conn, pid)["outcomes"]
                if len(prev_out):
                    st.dataframe(prev_out[["event_type", "event_date"]].assign(event_type=lambda d_: d_["event_type"].map(
                        {"PEG": "Gastrostomía", "NIV": "Inicio de VNI", "death": "Fallecimiento"})).rename(
                        columns={"event_type": "Evento", "event_date": "Fecha"}), hide_index=True)

            if pt.get("origen") != "proact" and st.button("Registrar inicio de VNI o fallecimiento", type="tertiary",
                                                          icon=":material/event_note:", key="fi_outcome"):
                outcome_dialog()

    # ── cifras clave, en una tira ────────────────────────────────────
    def dpp(key):
        if prev is None:
            return ""
        d = round(100 * pr[key]) - round(100 * prev["prediction"][key])
        return "igual que la anterior" if d == 0 else f"{d:+d} desde la anterior"

    show_rf, rf_text = ui.r_first(pr)
    tot = a["total48"].iloc[idx]
    first_word = ("Respiración" if (pr.get("p_r_before_n") or 0) >= 0.5 else "Deglución") if show_rf else "—"
    has_n, has_r = bool(pr.get("has_n")), bool(pr.get("has_r"))   # un evento que ya ha llegado no se predice
    if has_n or has_r:
        first_word, rf_text, show_rf = ("Ya han llegado los dos" if has_n and has_r else
                                        "Ya llegó la deglución" if has_n else "Ya llegó la respiración"), "", True
    stats = [("Necesitar sonda · 6 meses", "Ya cumple" if has_n else f"{100 * pr['p_n_6m']:.0f} %",
              "deglución ítem 3 ≤ 1 o ya con sonda" if has_n else dpp("p_n_6m"), ui.C_N),
             ("Criterios de VNI · 6 meses", "Ya usa VNI" if has_r else f"{100 * pr['p_r_6m']:.0f} %",
              "ítem 12 ≤ 3" if has_r else dpp("p_r_6m"), ui.C_R),
             ("Si llega uno, ¿cuál antes?", first_word, rf_text if show_rf else "riesgo bajo a 12 meses", None),
             ("ALSFRS-R", f"{tot:.0f}/48", (f"{tot - a['total48'].iloc[idx - 1]:+.0f} desde la anterior" if idx else "")
              + (f" · ΔFS {f['dfs']:.2f}/mes".replace(".", ",") if pd.notna(f["dfs"]) else ""), None)]
    st.markdown("<div class='fs-strip'>" + "".join(
        f"<div><span class='fs-l'>{'<i style=background:' + c_ + '></i>' if c_ else ''}{ui.esc(l_)}</span>"
        f"<b>{ui.esc(v_)}</b><small>{ui.esc(s_)}</small></div>" for l_, v_, s_, c_ in stats) + "</div>",
        unsafe_allow_html=True)

    # ── doble llave: los criterios de las guías al lado de lo que dice el modelo (#20) ──
    guide = guidelines.check(f, {**pr, "safe_window_months": left})   # la ventana, contada como en el «por qué»
    if light != "gris":                                   # ya lleva sonda: las guías de indicación no aplican
        with st.container(key="fc_guias"):
            st.markdown(ui.guides_card(guide), unsafe_allow_html=True)

    # ── qué ha cambiado y fiabilidad ────────────────────────────────
    changes = res.get("changes")
    if changes is None:
        changes = ui.changes_fallback(frames, idx)
    dq = res.get("data_quality") or ui.quality_fallback(frames, idx)
    r1, r2 = st.columns([1.6, 1], gap="medium")
    with r1.container(key="fc_changes"):
        st.markdown("<div class='fc-h'>Qué ha cambiado desde la última visita</div>"
                    + ui.change_rows(changes, first=idx == 0), unsafe_allow_html=True)
    with r2.container(key="fc_quality"):
        q_lines = [m_["text"] if isinstance(m_, dict) else str(m_) for m_ in dq.get("missing", [])] + \
            [x for x in dq.get("reasons", []) if not x.startswith("Falta")]
        if not q_lines:
            q_lines = ["Tiene todos los datos que usa el modelo y se parece a los pacientes con los que se entrenó."]
        st.markdown("<div class='fc-h'>¿Cuánto fiarse de este pronóstico?</div>"
                    f"<div style='margin:2px 0 10px'>{ui.quality_badge(dq)}</div>"
                    + "".join(f"<div class='fc-li'>{ui.esc(x)}</div>" for x in q_lines), unsafe_allow_html=True)

    # ── secciones (se recuerdan al mover el simulador o pulsar algo) ─
    SECS = ["Pronóstico", "Evolución", "¿Por qué?", "Explicar", "¿Y si…?"]
    sec = st.segmented_control("Sección", SECS, default="Pronóstico", key="fi_sec",
                               label_visibility="collapsed") or "Pronóstico"

    if sec == "Pronóstico":
        with st.container(key="fc_curves"):
            done_txt = (" Ya cumple los dos criterios: no hay nada que predecir." if has_n and has_r else
                        " Ya usa VNI: solo se muestra la sonda." if has_r else
                        " Ya cumple el criterio de sonda: solo se muestra la VNI." if has_n else "")
            st.markdown("<div class='fc-h'>Probabilidad en los próximos 12 meses</div>"
                        "<div class='fc-sub'>Sonda y VNI, teniendo en cuenta que el fallecimiento compite con ambos. "
                        "Línea punteada: lo que decía la visita anterior." + done_txt + "</div>", unsafe_allow_html=True)
            cv = res["curves"]
            fig = viz.plot_risk_curves(cv["months"], cv["N"], cv["R"],
                                       None if prev is None else prev["curves"]["N"],
                                       None if prev is None else prev["curves"]["R"], has_n=has_n, has_r=has_r)
            unc = res.get("uncertainty")
            if unc:   # banda 10-90 % de los modelos bootstrap (incertidumbre del propio modelo)
                for ev_key, rgba in [(k_, c_) for k_, c_, done_ in [("N", "rgba(166,50,45,0.12)", has_n),
                                                                     ("R", "rgba(47,93,138,0.12)", has_r)] if not done_]:
                    mm = unc["months"]
                    fig.add_trace(pgo.Scatter(x=mm + mm[::-1], y=[100 * v for v in unc[ev_key]["hi"]]
                                             + [100 * v for v in unc[ev_key]["lo"][::-1]],
                                             fill="toself", fillcolor=rgba, line=dict(width=0), hoverinfo="skip",
                                             showlegend=ev_key == ("R" if has_n else "N"),
                                             name="Incertidumbre del modelo (10-90 %)"))
            st.plotly_chart(ui.style_fig(fig, 360), config={"displayModeBar": False})
            if unc:
                lo6, hi6 = unc["N"]["6m"]
                st.markdown(f"<div class='fc-sub'>Banda: lo que dirían {unc['B']} modelos entrenados con muestras "
                            f"distintas. Sonda a 6 meses entre {lo6:.0%} y {hi6:.0%}.</div>", unsafe_allow_html=True)

    elif sec == "Evolución":
        with st.container(key="fc_evo"):
            st.markdown("<div class='fc-h'>Cómo ha evolucionado</div>"
                        "<div class='fc-sub'>ALSFRS-R, FVC y peso en cada visita; las marcas, cuándo cumplió criterios "
                        "de sonda o de VNI.</div>", unsafe_allow_html=True)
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
                                         fillcolor="rgba(47,93,138,0.12)", line=dict(width=0), hoverinfo="skip",
                                         name="Cono FVC (80 %)"), row=2, col=1)
                fig.add_trace(pgo.Scatter(x=xm, y=cone["mean"], mode="lines", name="FVC prevista",
                                         line=dict(color="#2F5D8A", dash="dash", width=2)), row=2, col=1)
            if not is_last:
                fig.add_vline(x=a2["months"].iloc[idx], line=dict(color="#0F172A", width=2),
                              annotation_text="hoy", annotation_position="top left")
            st.plotly_chart(ui.style_fig(fig), config={"displayModeBar": False})
            if cone:
                st.markdown(f"<div class='fc-sub'><b>FVC prevista:</b> {cone['text']} La banda (80 %) combina sus "
                            "medidas con lo que hacen pacientes con su misma velocidad de progresión.</div>",
                            unsafe_allow_html=True)

    elif sec == "¿Por qué?":
        c1, c2 = st.columns(2, gap="medium")
        for col, (ev_key, name, color) in zip((c1, c2), [("N", "Sonda (deglución y nutrición)", ui.C_N),
                                                          ("R", "VNI (respiración)", ui.C_R)]):
            with col.container(key=f"fc_why_{ev_key}"):
                st.markdown(f"<div class='fc-h'><span class='pg-dot' style='background:{color}'></span> {name}</div>"
                            "<div class='fc-sub'>Lo que más pesa en este paciente, frente a lo típico en su momento "
                            "de la enfermedad.</div>", unsafe_allow_html=True)
                items = res["top_factors"][ev_key]
                st.markdown("".join(ui.factor_rich(tf, explain.factor_text(tf)) for tf in items) if items else
                            "<div class='fc-sub'>Ningún factor destaca para este paciente.</div>", unsafe_allow_html=True)
        sim_p = res.get("similar")   # #28 · «Pacientes como este»: evidencia de casos, sin pasar por el modelo
        with st.container(key="fc_similar"):
            st.markdown("<div class='fc-h'>Pacientes como este</div>", unsafe_allow_html=True)
            if sim_p:
                st.markdown(sim_p["text"])
                pm, pc = pr["p_n_6m"], sim_p.get("p_N_6m")
                if pc is not None and abs(pm - pc) >= 0.20:
                    st.warning(f"El modelo ({pm:.0%}) y lo que les pasó a pacientes parecidos ({pc:.0%}) se separan "
                               "bastante: conviene revisar el caso con calma.")
                else:
                    st.markdown(f"<div class='fc-sub'>Coincide con el modelo ({pm:.0%} de sonda a 6 meses). Grupos de "
                                "al menos 30 pacientes; no se guarda ningún paciente.</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='fc-sub'>No hay suficientes pacientes parecidos para dar una cifra.</div>",
                            unsafe_allow_html=True)

    elif sec == "Explicar":
        with st.container(key="fc_explain"):
            st.markdown("<div class='fc-h'>Explicarlo con palabras</div>"
                        "<div class='fc-sub'>El mismo pronóstico redactado para quien lo va a leer.</div>",
                        unsafe_allow_html=True)
            e1, e2 = st.columns([1, 1])
            audience = e1.segmented_control("Para", config.AUDIENCES, default=config.AUDIENCES[0], key="fi_aud",
                                            format_func=lambda x: {"medico": "Equipo médico", "paciente": "Paciente",
                                                                   "familia": "Familia"}[x])
            language = e2.segmented_control("Idioma", config.LANGUAGES, default=config.LANGUAGES[0], key="fi_lang",
                                            format_func=lambda x: {"es": "Castellano", "ca": "Català"}[x])
            payload = explain.build_payload(pt, res, audience or "medico", language or "es")
            key = ("narr", pid, idx, audience, language, meta["version"])
            if key not in st.session_state:
                with st.spinner("Redactando…"):
                    st.session_state[key] = narrator.narrate(payload, local_only=pt.get("origen") == "proact")
            text, used = st.session_state[key]
            st.markdown(f"<div class='fc-text'>{ui.md_inline(text)}</div>",
                        unsafe_allow_html=True)
            st.markdown(f"<div class='fc-sub'>Redactado con: {ui.esc(used)}. El narrador solo recibe la salida del "
                        "modelo (sin datos identificativos) y no puede añadir cifras.</div>", unsafe_allow_html=True)
            d1, d2 = st.columns([1, 3])
            report = f"Atempo · {pt['alias']} · visita {dates[idx]}\n\n{text}\n"
            if (audience or "medico") == "medico" and light != "gris":   # el informe del médico lleva la doble llave
                report += "\nCriterios de las guías\n" + "".join(
                    f"- {c_['label']}: {'sí' if c_['met'] else 'no' if c_['met'] is False else 'sin dato'} "
                    f"({c_['value_text']}; {c_['source']})\n" for c_ in guide["criteria"]) + f"\n{guide['summary']}\n"
            d1.download_button("Descargar", data=report,
                               file_name=f"atempo_{pt['alias']}_{dates[idx]}.md", icon=":material/download:")
            with d2.expander("Ver lo que recibe el narrador"):
                st.json(payload)

    else:   # ¿Y si…?
        with st.container(key="fc_sim"):
            st.markdown("<div class='fc-h'>¿Y si en la próxima visita…?</div>"
                        "<div class='fc-sub'>Mueve los valores y mira cómo cambiaría el pronóstico. No se guarda nada."
                        "</div>", unsafe_allow_html=True)
            last = hist["visits"].iloc[idx]
            s1, s2, s3, s4 = st.columns(4, gap="medium")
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

            def chg(k):
                d = round(100 * sp[k]) - round(100 * pr[k])
                return "igual que ahora" if d == 0 else f"{d:+d} frente a ahora"

            st.markdown("<div class='fs-strip fs-in'>" + "".join(
                f"<div><span class='fs-l'>{l_}</span><b>{ui.esc(v_)}</b><small>{ui.esc(s_)}</small></div>"
                for l_, v_, s_ in [("Sonda · 6 meses", f"{100 * sp['p_n_6m']:.0f} %", chg("p_n_6m")),
                                   ("VNI · 6 meses", f"{100 * sp['p_r_6m']:.0f} %", chg("p_r_6m")),
                                   ("Recomendación", ui.LIGHT_LABEL[sp["traffic_light"]], ""),
                                   ("Ventana segura", fmt_window(sp["safe_window_months"], sp["has_r"]), "")])
                + "</div>", unsafe_allow_html=True)


# ── Nueva visita ───────────────────────────────────────────────────
elif page == "Nueva visita":
    ITEMS_ALS = ["q1", "q2", "q3", "q4", "q6", "q7", "q8", "q9", "r1_dyspnea", "r2_orthopnea", "r3_resp_insufficiency"]
    MODES = ["Paciente ya registrado", "Paciente nuevo"]
    today = date.today()

    mode = st.session_state.get("nv_mode")
    nv_pid = st.session_state.get("nv_pid")
    if mode == MODES[0] and nv_pid is not None and nv_pid not in set(patients["patient_id"]):
        nv_pid = None
    BACK_NAME = {"Agenda": "a la agenda", "Pacientes": "a pacientes", "Ficha": "a la ficha"}

    def back_link():
        """Flecha de volver: al paso anterior o, si entraste directo, a la pantalla de la que vienes."""
        src = st.session_state.get("came_from")
        src = src if src in BACK_NAME else "Pacientes"
        to_source = mode not in MODES or st.session_state.get("nv_direct")
        if to_source:
            label = f"Volver {BACK_NAME[src]}"
        elif mode == MODES[0] and nv_pid is not None:
            label = "Elegir otro paciente"
        else:
            label = "Volver"
        if st.button(label, type="tertiary", key="nv_back", icon=":material/arrow_back:"):
            if to_source:
                for k in ("nv_mode", "nv_pid", "nv_direct"):
                    st.session_state.pop(k, None)
                go(src)
            elif mode == MODES[0] and nv_pid is not None:
                st.session_state.pop("nv_pid", None)
            else:
                st.session_state.pop("nv_mode", None)
            st.rerun()

    form_step = mode == MODES[1] or (mode == MODES[0] and nv_pid is not None)
    if not form_step:
        back_link()
    if mode not in MODES:                     # paso 1: quién viene (dos tarjetas enteras clicables)
        ui.page_header("Consulta", "Nueva visita", "¿Quién viene a la consulta?")
        st.markdown(ui.visit_choice_html(), unsafe_allow_html=True)
        st.stop()
    new_patient = mode == MODES[1]

    if not new_patient and nv_pid is None:    # paso 2: qué paciente (buscador y lista, hoy primero)
        ui.page_header("Nueva visita", "¿Qué paciente viene?", "Los citados hoy salen primero.")
        q = st.text_input("Buscar", placeholder="Escribe el alias del paciente…", label_visibility="collapsed", key="nv_search",
                          icon=":material/search:")
        agenda.ensure_table(conn)
        today_ids = [r[0] for r in conn.execute(f"SELECT patient_id FROM appointments WHERE day=? AND {agenda.NEURO_SQL} ORDER BY time",
                                                (today.isoformat(),))]
        times = {r[0]: r[1] for r in conn.execute(f"SELECT patient_id, time FROM appointments WHERE day=? AND {agenda.NEURO_SQL}",
                                                  (today.isoformat(),))}
        pl_ = patients[patients["origen"] != "proact"].copy()     # seguimiento cerrado: no vienen a consulta
        if q:
            pl_ = pl_[pl_["alias"].str.contains(q, case=False, regex=False)]

        def pick_rows(df):
            out = []
            for _, r in df.iterrows():
                age = f"{today.year - int(r['birth_year'])} años" if pd.notna(r["birth_year"]) else ""
                meta_ = " · ".join(x for x in [age, {"F": "mujer", "M": "hombre"}.get(r["sex"], ""),
                                               r["onset_site"] if pd.notna(r["onset_site"]) else ""] if x)
                lv = r["last_visit"]
                lv_txt = "Sin visitas" if lv is None or pd.isna(lv) else \
                    f"Última visita {int(str(lv)[8:10])} {MESES[int(str(lv)[5:7]) - 1][:3]}"
                tm = times.get(r["patient_id"])
                out.append(
                    f'<a class="pk-row" href="?nvp={int(r["patient_id"])}&s=clinico" target="_self">'
                    f'<span class="pk-time">{tm or ""}</span>'
                    f'<span><div class="row-name">{ui.esc(r["alias"])}</div><div class="row-sub">{ui.esc(meta_)}</div></span>'
                    f'<span>{ui.pill(r["traffic_light"]) if pd.notna(r["traffic_light"]) else ""}</span>'
                    f'<span class="pl-s">{lv_txt}</span><span class="row-chev">›</span></a>')
            return "".join(out)

        hoy = pl_[pl_["patient_id"].isin(today_ids)].assign(
            _o=lambda d: d["patient_id"].map({p_: i for i, p_ in enumerate(today_ids)})).sort_values("_o")
        resto = pl_[~pl_["patient_id"].isin(today_ids)].sort_values("alias")
        html_ = ""
        if len(hoy):
            html_ += f"<div class='pk-h'>Citados hoy · {len(hoy)}</div><div class='plist pk-list'>{pick_rows(hoy)}</div>"
        if len(resto):
            html_ += (f"<div class='pk-h'>{'Resultados' if q else 'Todos los pacientes'} · {len(resto)}</div>"
                      f"<div class='plist pk-list'>{pick_rows(resto)}</div>")
        if not html_:
            html_ = "<div class='plist'><div class='pg-note' style='padding:18px 12px'>Ningún paciente con ese alias.</div></div>"
        st.markdown(html_, unsafe_allow_html=True)
        st.stop()

    def visit_form():
        """El formulario: una columna centrada, tarjetas limpias y una barra fija abajo con el total y «Guardar»."""
        back_link()
        if new_patient:
            pid, pt, last, v, hist = None, None, None, pd.DataFrame(), None
            ui.page_header("Nueva visita", "Paciente nuevo", "Alta y primera visita en un solo paso.")
        else:
            pid = int(nv_pid)
            st.session_state["patient_id"] = pid
            hist = db.get_patient_history(conn, pid)
            pt = hist["patient"]
            v = hist["visits"]
            last = v.iloc[-1] if len(v) else None
            age_ = f"{today.year - int(pt['birth_year'])} años · " if pt.get("birth_year") else ""
            ui.page_header("Nueva visita", pt["alias"],
                           f"{age_}{'mujer' if pt['sex'] == 'F' else 'hombre'} · inicio {pt['onset_site'] or '—'} · "
                           f"{'con' if pt['riluzole'] else 'sin'} riluzol")
        first_visit = last is None
        K = lambda k: f"nv_{k}_{pid or 'nuevo'}"  # noqa: E731 — cada paciente con su propio formulario

        def prev(k):
            return None if first_visit or pd.isna(last[k]) else last[k]

        def last_total():
            if first_visit:
                return None
            q5 = last["q5a"] if pd.notna(last["q5a"]) else last["q5b"]
            vals_ = [last[k] for k in ITEMS_ALS] + [q5]
            return None if any(pd.isna(x) for x in vals_) else int(sum(vals_))

        def section(title, hint=""):
            st.markdown(f"<div class='nv-h'>{title}</div>" + (f"<div class='nv-sub'>{hint}</div>" if hint else ""),
                        unsafe_allow_html=True)

        # De dónde partimos: seguimiento (todo relleno con la última visita) o primera visita
        if not new_patient:
            if first_visit:
                st.markdown(f"<div class='nv-banner nv-new'><b>Primera visita.</b> {ui.esc(pt['alias'])} todavía no "
                            "tiene visitas: con esta, Atempo calcula su primer pronóstico.</div>", unsafe_allow_html=True)
            else:
                ld = date.fromisoformat(str(last["visit_date"])[:10])
                ago = (today - ld).days
                ago_txt = "hoy" if ago == 0 else f"hace {ago} días" if ago < 14 else f"hace {round(ago / 7)} semanas"
                lt = patients.loc[patients["patient_id"] == pid, "traffic_light"]
                lt = lt.iloc[0] if len(lt) else None
                chips = [f"ALSFRS-R {last_total()}" if last_total() is not None else None,
                         f"FVC {prev('fvc_pct'):.0f} %" if prev("fvc_pct") is not None else None,
                         f"{prev('weight_kg'):.1f} kg" if prev("weight_kg") is not None else None]
                chips_html = "".join(f"<span class='nv-chip'>{ui.esc(x)}</span>" for x in chips if x)
                st.markdown(
                    f"<div class='nv-banner'><div><b>Visita {len(v) + 1} · seguimiento.</b> La última fue el "
                    f"{ld.day} de {MESES[ld.month - 1]} ({ago_txt}). Todo viene relleno con aquella: "
                    f"cambia solo lo que haya cambiado.</div><div class='nv-chips'>{chips_html}"
                    f"{ui.pill(lt) if lt else ''}</div></div>", unsafe_allow_html=True)

        if new_patient:
            with st.container(key="nv_pac"):
                section("Datos del paciente", "Usa un alias, nunca el nombre ni el número de historia.")
                c = st.columns(4, gap="medium", vertical_alignment="top")    # la misma rejilla en todas las tarjetas
                alias = c[0].text_input("Alias", placeholder="p. ej. P-041", key="np_alias")
                by = c[1].number_input("Año de nacimiento", 1920, 2010, 1962, key="np_by")
                height = c[2].number_input("Talla (cm)", 120, 220, 168, key="np_h")
                sex = c[3].segmented_control("Sexo", ["F", "M"], default="F", key="np_sex",
                                             format_func=lambda x: {"F": "Mujer", "M": "Hombre"}[x]) or "F"
                c = st.columns(4, gap="medium", vertical_alignment="top")
                site = c[0].segmented_control("Forma de inicio", ["espinal", "bulbar"], default="espinal", key="np_site",
                                              format_func=str.capitalize) or "espinal"
                onset = c[1].date_input("Inicio de síntomas", value=date(today.year - 1, 1, 15), max_value=today,
                                        key="np_onset", format="DD/MM/YYYY")
                diag = c[2].date_input("Diagnóstico", value=date(today.year - 1, 7, 1), max_value=today,
                                       key="np_diag", format="DD/MM/YYYY")
                ril = (c[3].segmented_control("Toma riluzol", ["Sí", "No"], default="Sí", key="np_rilu") or "Sí") == "Sí"

        def changed(now, before, unit="", fmt="{:.0f}", dunit=None):
            if before is None or now == before:
                return ""
            d = now - before
            return (f"<div class='nv-d'>antes {fmt.format(before)}{unit} · {'+' if d > 0 else '−'}{fmt.format(abs(d))}"
                    f"{unit if dunit is None else dunit}</div>")

        with st.container(key="nv_datos"):
            section("Medidas de hoy", "Fecha de la visita, función respiratoria y peso."
                    + ("" if first_visit else " Vienen con los valores de la última visita."))
            c = st.columns(4, gap="medium", vertical_alignment="top")
            vdate = c[0].date_input("Fecha", value=today, max_value=today, key=K("date"), format="DD/MM/YYYY")
            fvc = c[1].number_input("FVC (% del teórico)", 0.0, 150.0, float(prev("fvc_pct") or 80.0), 1.0, key=K("fvc"))
            wkg = c[2].number_input("Peso (kg)", 20.0, 200.0, float(prev("weight_kg") or 70.0), 0.1, key=K("w"))
            had_peg = bool(not first_visit and pd.notna(last["q5b"]))
            peg = (c[3].segmented_control("Gastrostomía", ["No", "Sí"], default="Sí" if had_peg else "No", key=K("gas"),
                                          help="Si ya la lleva, el ítem 5 se puntúa como 5b (manejo con gastrostomía).")
                   or ("Sí" if had_peg else "No")) == "Sí"
            cf, cw = changed(fvc, prev("fvc_pct"), " %", dunit=" puntos"), changed(wkg, prev("weight_kg"), " kg", "{:.1f}")
            if cf or cw:
                d = st.columns(4, gap="medium")
                d[1].markdown(cf, unsafe_allow_html=True)
                d[2].markdown(cw, unsafe_allow_html=True)

        # ALSFRS-R: una pregunta por fila; debajo, lo que significa la respuesta marcada
        DOMAINS = [("Bulbar", ["q1", "q2", "q3"]), ("Motor fino", ["q4", "q5", "q6"]),
                   ("Motor grueso", ["q7", "q8", "q9"]),
                   ("Respiratorio", ["r1_dyspnea", "r2_orthopnea", "r3_resp_insufficiency"])]
        vals = {}
        with st.container(key="nv_als"):
            section("Escala funcional ALSFRS-R",
                    "Pulsa la respuesta que mejor describe a la persona ahora: 4 es normal y 0, sin función.")
            for dom, items in DOMAINS:
                st.markdown(f"<div class='nv-dom'>{dom}</div>", unsafe_allow_html=True)
                for k in items:
                    key_ = ("q5b" if peg else "q5a") if k == "q5" else k
                    label, answers = ui.ALS_ITEMS[key_]
                    if k == "q5":
                        before = (prev("q5b") if peg and prev("q5b") is not None else
                                  prev("q5a") if prev("q5a") is not None else prev("q5b"))
                    else:
                        before = prev(k)
                    default = int(before) if before is not None else 4
                    a, b = st.columns([1.5, 1], vertical_alignment="center")
                    txt = a.empty()
                    x = b.segmented_control(label, [4, 3, 2, 1, 0], default=default, key=K(k),
                                            label_visibility="collapsed")
                    vals[k] = default if x is None else int(x)
                    was = (f"<em>antes {int(before)}</em>" if before is not None and vals[k] != int(before) else "")
                    sev = "" if vals[k] >= 3 else " nv-low"
                    txt.markdown(f"<div class='nv-item'><b>{ui.esc(label)}</b>"
                                 f"<span class='{sev.strip()}'>{ui.esc(answers[vals[k]])}{was}</span></div>",
                                 unsafe_allow_html=True)

        total = sum(vals.values())
        lt_ = last_total()
        delta = "" if lt_ is None else ("igual que la última" if total == lt_ else
                                        f"<b class='{'nv-down' if total < lt_ else 'nv-up'}'>{total - lt_:+d}</b> desde la última")
        label_save = ("Crear paciente y guardar visita" if new_patient else
                      "Guardar primera visita" if first_visit else "Guardar visita")
        with st.container(key="nv_bar"):
            f1, f2 = st.columns([2, 1], gap="medium", vertical_alignment="center")
            f1.markdown(f"<div class='nv-tot'><span>ALSFRS-R</span><b>{total}</b><small>/ 48</small>"
                        f"<em>{delta}</em></div>", unsafe_allow_html=True)
            submitted = f2.button(label_save, type="primary", width="stretch", key="nv_save")
        st.markdown("<div class='nv-foot'>Al guardar, Atempo recalcula el pronóstico, cita la próxima revisión en la "
                    "agenda y abre la ficha con lo que ha cambiado.</div>", unsafe_allow_html=True)

        if submitted:
            created = False
            if new_patient:
                try:
                    if diag < onset:
                        raise ValueError("el diagnóstico no puede ser anterior al inicio de síntomas")
                    pid = db.add_patient(conn, alias, sex, int(by), onset, diag, site, ril, float(height))
                    created = True
                except Exception as e:  # noqa: BLE001 — alias vacío o repetido, fechas…
                    st.error(f"No se ha podido crear el paciente: {e}")
                    st.stop()
            q1, q2, q3, q4, q5, q6, q7, q8, q9 = (vals[k] for k in ["q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9"])
            r1, r2, r3 = vals["r1_dyspnea"], vals["r2_orthopnea"], vals["r3_resp_insufficiency"]
            warn = []
            if not first_visit and pd.notna(last["fvc_pct"]) and last["fvc_pct"] - fvc > 10:
                warn.append(f"La FVC ha caído {last['fvc_pct'] - fvc:.0f} puntos desde la última visita.")
            if peg and not first_visit and pd.isna(last["q5b"]):
                warn.append("Paso de 5a a 5b: queda registrado que ya lleva gastrostomía.")
            if q3 <= config.N_SWALLOW_MAX:
                warn.append("Ítem 3 ≤ 1: ya necesita sonda para alimentarse.")
            before = None if hist is None or hist["predictions"].empty else hist["predictions"].iloc[-1]
            try:
                db.add_visit(conn, pid, visit_date=vdate, q1=q1, q2=q2, q3=q3, q4=q4,
                             q5a=None if peg else q5, q5b=q5 if peg else None, q6=q6, q7=q7, q8=q8, q9=q9,
                             r1_dyspnea=r1, r2_orthopnea=r2, r3_resp_insufficiency=r3,
                             fvc_pct=fvc, weight_kg=wkg)
            except ValueError as e:
                if created:                      # sin visita no dejamos un paciente a medias
                    conn.execute("DELETE FROM patients WHERE patient_id=?", (pid,))
                    conn.commit()
                st.error(str(e))
                st.stop()
            out = predict.predict_patient(conn, pid, model_bundle=bundle, safe_risk=safe_risk, harm_ratio=harm_ratio)
            p2 = out["prediction"]
            weeks = ui.next_review_weeks(p2["traffic_light"], p2.get("safe_window_months"))   # 4, 6 o 12 semanas
            booked = agenda.book_next(conn, pid, vdate + timedelta(weeks=weeks), "Revisión")
            st.session_state["visit_saved"] = {
                "pid": pid, "date": vdate.isoformat(), "first": first_visit, "warn": warn, "weeks": weeks,
                "booked": (booked[0].isoformat(), booked[1]) if booked else None,
                "n": (None if before is None else float(before["p_n_6m"]), float(p2["p_n_6m"])),
                "r": (None if before is None else float(before["p_r_6m"]), float(p2["p_r_6m"])),
                "light": (None if before is None else before.get("traffic_light"), p2["traffic_light"])}
            for k in [k for k in st.session_state if isinstance(k, tuple) and k[0] == "brief"]:
                del st.session_state[k]
            for k in ("nv_mode", "nv_pid", "nv_direct"):
                st.session_state.pop(k, None)
            go("Ficha", pid)

    with st.container(key="nv_form"):   # todo el formulario en una columna centrada
        visit_form()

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

# ── Modelo (botón «Modelo» arriba a la derecha: ?vista=modelo) ─────
elif page == "Modelo":
    import json as _json
    REPORTS = Path(__file__).resolve().parents[1] / "reports"

    def _rep(name):
        p_ = REPORTS / name
        return _json.loads(p_.read_text()) if p_.exists() else None

    def n2(x):
        return f"{x:.2f}".replace(".", ",")

    def pct(x, d=0):
        return f"{100 * x:.{d}f} %".replace(".", ",")

    synth = metrics.get("data_source") == "synthetic"
    mm = metrics["models"]
    cN, cR = mm["main"]["N"]["c_index"], mm["main"]["R"]["c_index"]

    h1, h2 = st.columns([3, 1.3], gap="medium", vertical_alignment="bottom")
    with h1:
        ui.page_header("Transparencia", "El modelo",
                       "Qué predice Atempo, cómo de bien lo hace y de dónde sale cada número. "
                       "El narrador (LLM) no sabe medicina: solo redacta lo que sale de aquí.")
    h2.markdown(
        f"<div class='md-ver'><span class='md-ver-dot'></span><div><b>Versión {ui.esc(meta['version'])} · vigente</b>"
        f"<span>{'Datos sintéticos (demo)' if synth else 'Entrenado con PRO-ACT'} · "
        f"{metrics['n_train_patients']:,} pacientes</span></div></div>".replace(",", "."), unsafe_allow_html=True)
    if synth:
        st.markdown("<div class='md-warn'><b>Modelo de demostración.</b> Está entrenado con datos sintéticos, así que "
                    "sus cifras son optimistas. Las comparaciones marcadas «PRO-ACT» son las del modelo real.</div>",
                    unsafe_allow_html=True)

    t = st.columns(4, gap="medium")
    t[0].markdown(ui.md_tile("Sonda · ordena el riesgo", n2(cN),
                             f"Acierta quién la necesitará antes en {round(100 * cN)} de cada 100 parejas de pacientes.",
                             "C-index (concordancia), en pacientes que el modelo no vio. 0,5 = azar; 1 = perfecto."),
                  unsafe_allow_html=True)
    t[1].markdown(ui.md_tile("VNI · ordena el riesgo", n2(cR),
                             f"Acierta quién cumplirá antes criterios de VNI en {round(100 * cR)} de cada 100 parejas.",
                             "C-index para la ventilación no invasiva. La respiración es más difícil de anticipar."),
                  unsafe_allow_html=True)
    sl = mm["main"]["N"]["calib_slope_6m"]
    t[2].markdown(ui.md_tile("¿Los % son de fiar?", n2(sl),
                             "Pendiente de calibración a 6 meses (sonda): 1 = cuando dice 20 %, pasa en 20 de cada 100.",
                             "Mayor que 1: el modelo se queda corto en los extremos; menor que 1: exagera. "
                             "Cada hospital puede recalibrarlo con sus pacientes (pestaña «Cómo aprende»)."),
                  unsafe_allow_html=True)
    t[3].markdown(ui.md_tile("Pacientes de prueba", f"{metrics['n_test_patients']:,}".replace(",", "."),
                             f"Apartados desde el principio; el modelo se entrenó con otros "
                             f"{metrics['n_train_patients']:,}.".replace(",", "."),
                             "Ningún paciente está a la vez en entrenamiento y en prueba: así las cifras no se inflan."),
                  unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    # pestañas que se recuerdan (st.tabs vuelve a la primera al pulsar un botón dentro)
    md_tab = st.segmented_control("Sección", ["Comparaciones", "Umbrales", "Calibración", "Variables", "Equidad",
                                              "Cómo aprende"], default="Comparaciones", key="md_tab",
                                  label_visibility="collapsed") or "Comparaciones"

    # ── Comparaciones: ¿mejor que lo publicado? ¿gana la IA compleja? ¿y elastic net?
    if md_tab == "Comparaciones":
        c1, c2 = st.columns(2, gap="medium")
        liz, base = mm["lizio"]["N"]["c_index"], mm["baseline"]["N"]["c_index"]
        fv = mm.get("first_visit", {})
        c1.markdown(ui.md_card(
            "¿Mejor que lo publicado?",
            "<div class='md-sub'>Sonda · C-index en los mismos pacientes de prueba</div>"
            + ui.md_bars([("Atempo", cN, True), ("Lizio 2026 (publicado)", liz, False),
                          ("Línea base: ΔFS + inicio bulbar", base, False)])
            + "<div class='md-sub' style='margin-top:12px'>VNI · C-index</div>"
            + ui.md_bars([("Atempo", cR, True), ("Línea base", mm["baseline"]["R"]["c_index"], False)]),
            tip="Lizio 2026 (AF-PM) es el modelo publicado más reciente para la gastrostomía en ELA y solo predice "
                "la sonda. La línea base usa lo que se haría a mano: velocidad de progresión (ΔFS) e inicio bulbar. "
                "Todos se miden igual, en pacientes que ninguno vio.",
            concl=(f"Atempo ordena mejor que el modelo publicado (<b>+{n2(cN - liz)}</b>) y que la regla a mano. "
                   + (f"Con solo la primera visita también: {n2(fv['main_N_c'])} frente a {n2(fv['lizio_N_c'])}."
                      if fv else "")),
            src="Modelo vigente" + (" · datos sintéticos" if synth else " · PRO-ACT")), unsafe_allow_html=True)

        ret = _rep("retadores_proact.json")
        if ret:
            rows = {r_["modelo"]: r_ for r_ in ret["test"]}
            short = {"Atempo (Cox por causa + LASSO)": "Atempo (explicable)",
                     "Gradient boosting (estilo XGBoost, evento a 6 m)": "Gradient boosting",
                     "Bosque aleatorio de supervivencia": "Bosque aleatorio"}
            items = [(short.get(k_, k_), r_) for k_, r_ in rows.items()]
            best_other = max(r_["C_N"] for k_, r_ in rows.items() if not k_.startswith("Atempo"))
            atc = next(r_["C_N"] for k_, r_ in rows.items() if k_.startswith("Atempo"))
            c2.markdown(ui.md_card(
                "¿Gana la IA compleja?",
                "<div class='md-sub'>Sonda · C-index</div>"
                + ui.md_bars([(n_, r_["C_N"], n_.startswith("Atempo")) for n_, r_ in items])
                + "<div class='md-sub' style='margin-top:12px'>VNI · C-index</div>"
                + ui.md_bars([(n_, r_["C_R"], n_.startswith("Atempo")) for n_, r_ in items]),
                tip="Dos modelos «caja negra» con cientos de árboles, con las mismas variables, la misma partición y las "
                    "mismas métricas. Si ganaran por mucho, a Atempo le faltaría algo; si empatan, mejor el que se "
                    "puede explicar variable a variable.",
                concl=(f"Prácticamente empate: en sonda la mejor caja negra gana por {abs(best_other - atc):.3f}".replace(".", ",")
                       + " (menos de una centésima) y en VNI el boosting pierde. No aportan lo bastante para renunciar "
                       "a poder explicar cada pronóstico."),
                src=f"PRO-ACT · {_rep('experimentos_proact.json')['n']['test_patients']:,} pacientes de prueba".replace(",", ".")
                if _rep("experimentos_proact.json") else "PRO-ACT"), unsafe_allow_html=True)

        c3, c4 = st.columns(2, gap="medium")
        en = _rep("experimentos_extra_proact.json")
        if en:
            lab = {"ref": "LASSO (el elegido)", "EN70": "Elastic net 70 %", "EN50": "Elastic net 50 %"}
            c3.markdown(ui.md_card(
                "¿Mejora con elastic net?",
                "<div class='md-sub'>Sonda · C-index (validación cruzada)</div>"
                + ui.md_bars([(lab.get(e_["candidato"], e_["candidato"]), e_["C_N"], e_["candidato"] == "ref")
                              for e_ in en], lo=0.8, hi=0.9, fmt="{:.3f}")
                + "<div class='md-sub' style='margin-top:12px'>Variables que usa (sonda)</div>"
                + ui.md_bars([(lab.get(e_["candidato"], e_["candidato"]), e_["variables_N"], e_["candidato"] == "ref")
                              for e_ in en], lo=0, hi=25, fmt="{:.0f}"),
                tip="Elastic net mezcla LASSO con otra penalización que conserva más variables parecidas entre sí. "
                    "Solo se cambiaría si mejorase de forma clara (umbral fijado antes de mirar).",
                concl="No mejora: misma precisión con más variables. Nos quedamos con el modelo más simple.",
                src="PRO-ACT · validación cruzada"), unsafe_allow_html=True)
        thr_tab = metrics.get("harm_ratio_table", {}).get("N")
        if thr_tab:
            th = pd.DataFrame(thr_tab)
            c4.markdown(ui.md_card(
                "¿Avisar antes o avisar menos?",
                "<div class='md-sub'>Sonda a 6 meses · según cuánto peor es llegar tarde</div>"
                + ui.md_bars([(f"{int(r_['relacion_danos'])}:1 → umbral {pct(r_['umbral'])}", r_["sensibilidad"],
                               int(r_["relacion_danos"]) == int(metrics.get("harm_ratio", config.HARM_RATIO)))
                              for _, r_ in th.iterrows()], lo=0, hi=1, fmt="{:.0%}", label_w=170),
                tip="Cada fila es una forma de poner el umbral: cuanto peor es llegar tarde, más bajo el umbral, más "
                    "pacientes se detectan a tiempo y más falsas alarmas. La barra es la sensibilidad (a cuántos de "
                    "los que la necesitarán se avisa).",
                concl=f"Por defecto {metrics.get('harm_ratio', config.HARM_RATIO):g}:1: llegar tarde a la gastrostomía "
                      "es 4 veces peor que plantearla antes de tiempo. Detalle en «Umbrales».",
                src="Modelo vigente" + (" · datos sintéticos" if synth else " · PRO-ACT")), unsafe_allow_html=True)

    # ── Umbrales
    if md_tab == "Umbrales":
        hr = metrics.get("harm_ratio", config.HARM_RATIO)
        thr_red = config.threshold_from_harm(hr)
        thr_y = predict.yellow_threshold(metrics, thr_red)
        thr_r = predict.threshold_r(metrics)
        st.markdown(
            "<div class='md-lead'>Avisar compensa si el riesgo <b>p ≥ 1 / (1 + N)</b>, donde <b>N</b> es cuántas veces "
            "peor es llegar tarde que actuar antes de tiempo. "
            + ui.info_tip("Pauker y Kassirer 1980; Vickers y Elkin 2006. Sale de comparar el beneficio de avisar a "
                          "quien lo necesitará con el daño de avisar a quien no.") + "</div>", unsafe_allow_html=True)
        u = st.columns(3, gap="medium")
        u[0].markdown(ui.md_thr("#A6322D", "Sonda · plantearla", pct(thr_red),
                                f"Llegar tarde es {hr:g} veces peor → {hr:g}:1. O ventana segura ≤ "
                                f"{config.RED_WINDOW_MONTHS} meses."), unsafe_allow_html=True)
        u[1].markdown(ui.md_thr("#D9A5A1", "Sonda · vigilar de cerca", pct(thr_y),
                                f"{1 / thr_y - 1:.0f}:1, el equilibrio de Youden. O ventana ≤ "
                                f"{config.YELLOW_WINDOW_MONTHS} meses: que no se escape nadie."), unsafe_allow_html=True)
        u[2].markdown(ui.md_thr("#2F5D8A", "VNI · adelantar la evaluación", pct(thr_r),
                                f"{1 / thr_r - 1:.0f}:1. Es poco invasivo y llegar tarde resta supervivencia "
                                "(Bourke 2006)."), unsafe_allow_html=True)
        st.markdown("<div class='md-h'>Con el umbral rojo, en los pacientes de prueba</div>", unsafe_allow_html=True)
        a = st.columns(2, gap="medium")
        for col, ev, name in [(a[0], "N", "Sonda a 6 meses"), (a[1], "R", "VNI a 6 meses")]:
            r_ = metrics["at_threshold"][ev]
            col.markdown(ui.md_stats(name, [
                ("Detecta", pct(r_["sensibilidad"]), "de los que la necesitarán reciben aviso a tiempo"),
                ("Aciertan", pct(r_["VPP"]), "de los avisos son de pacientes que la necesitarán"),
                ("Tranquilidad", pct(r_["VPN"]), "de los sin aviso, de verdad no la necesitarán"),
                ("Visitas con aviso", pct(r_["positivos_%"] / 100), "del total de visitas")]), unsafe_allow_html=True)
        with st.expander("Ver todas las reglas comparadas"):
            if metrics.get("umbrales"):
                for ev, name in [("N", "Sonda"), ("R", "VNI")]:
                    st.caption(f"{name} a 6 meses · pacientes de prueba")
                    st.dataframe(pd.DataFrame(metrics["umbrales"][ev]["reglas"]).round(3), hide_index=True)
            elif thr_tab:
                st.dataframe(pd.DataFrame(thr_tab).rename(columns={
                    "relacion_danos": "N (daños)", "umbral": "Umbral", "sensibilidad": "Detecta",
                    "especificidad": "Especificidad", "VPP": "Aciertan", "VPN": "Tranquilidad",
                    "positivos_%": "% visitas con aviso"}).round(3), hide_index=True)
            if metrics.get("semaforo", {}).get("test"):
                from pegasus import semaforo as S
                st.caption("Niveles de alerta en los pacientes de prueba (visitas sin sonda todavía)")
                st.dataframe(S.table(metrics["semaforo"]["test"]).round(3), hide_index=True)

    # ── Calibración y utilidad clínica
    if md_tab == "Calibración":
        s1, s2 = st.columns([1, 1], gap="medium")
        ev_sel = s1.segmented_control("Evento", ["N", "R"], default="N", key="md_ev",
                                      format_func=lambda x: {"N": "Sonda", "R": "VNI"}[x]) or "N"
        h_sel = s2.segmented_control("Horizonte", config.HORIZONS_MONTHS, default=6, key="md_h",
                                     format_func=lambda x: f"{x} meses") or 6
        g1, g2 = st.columns(2, gap="medium")
        with g1.container(key="md_g1"):
            st.markdown(ui.md_card_head("¿Los % se cumplen?", "Cada punto: lo que predijo frente a lo que pasó. "
                                        "Sobre la diagonal = bien calibrado."), unsafe_allow_html=True)
            st.plotly_chart(ui.style_fig(viz.plot_calibration(pd.DataFrame(metrics["calibration"][f"{ev_sel}_{h_sel}m"]),
                                                              "")), config={"displayModeBar": False})
        with g2.container(key="md_g2"):
            st.markdown(ui.md_card_head("¿Sirve para decidir?", "Beneficio neto de usar Atempo frente a avisar a "
                                        "todos o a nadie (curva de decisión, 6 meses)."), unsafe_allow_html=True)
            st.plotly_chart(ui.style_fig(viz.plot_decision_curve(pd.DataFrame(metrics["decision_curve"][f"{ev_sel}_6m"]),
                                                                 "")), config={"displayModeBar": False})

    # ── Variables
    if md_tab == "Variables":
        ev_v = st.segmented_control("Evento", ["N", "R"], default="N", key="md_ev_v",
                                    format_func=lambda x: {"N": "Sonda", "R": "VNI"}[x]) or "N"
        summ = pd.DataFrame(metrics["summary"])
        with st.container(key="md_g3"):
            st.markdown(ui.md_card_head("Qué variables usa y cuánto pesan",
                                        "Las eligió LASSO. A la derecha de 1 suben el riesgo; a la izquierda, lo bajan."),
                        unsafe_allow_html=True)
            st.plotly_chart(ui.style_fig(viz.plot_forest(summ, ev_v)), config={"displayModeBar": False})
        with st.expander("Ver la tabla (HR, intervalos y p)"):
            st.dataframe(summ[summ["evento"] == ev_v][["descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "p",
                                                         "HR_por_DE"]].round(3), hide_index=True)

    # ── Equidad
    if md_tab == "Equidad":
        if metrics.get("subgroups"):
            st.markdown("<div class='md-lead'>¿Funciona igual en todos? Mismas métricas por sexo, edad e inicio, en los "
                        f"pacientes de prueba. Sin cifra si hay menos de {E.MIN_SUBGROUP_EVENTS} eventos; si un "
                        "subgrupo va peor, baja el nivel de confianza de su ficha.</div>", unsafe_allow_html=True)
            sg = E.subgroup_table(metrics["subgroups"])
            q1, q2 = st.columns(2, gap="medium")
            for col, ev, name, overall in [(q1, "N", "Sonda", cN), (q2, "R", "VNI", cR)]:
                rows_ = [(r_["Subgrupo"], r_[f"C-index {ev}"], False) for _, r_ in sg.iterrows()
                         if pd.notna(r_[f"C-index {ev}"])]
                worst = min(rows_, key=lambda x: x[1]) if rows_ else None
                col.markdown(ui.md_card(
                    f"{name} · C-index por subgrupo",
                    ui.md_bars([("Todos", overall, True)] + rows_),
                    tip="Mismo C-index que arriba, calculado solo dentro de cada grupo. Lo importante es que ningún "
                        "grupo quede muy por debajo del total.",
                    concl=(f"El más bajo: <b>{ui.esc(worst[0])}</b> ({n2(worst[1])}). "
                           + ("Diferencia pequeña con el total." if overall - worst[1] < 0.05 else
                              "Se nota: en ese grupo la ficha muestra menos confianza.")) if worst else None,
                    src="Pacientes de prueba"), unsafe_allow_html=True)
            with st.expander("Ver la tabla completa (pacientes, eventos y calibración)"):
                st.dataframe(sg, hide_index=True, width="stretch", column_config={
                    c_: st.column_config.NumberColumn(c_, format="%.2f") for c_ in sg.columns
                    if c_.startswith(("C-index", "Pendiente"))})
        else:
            st.info("Este modelo no trae el análisis por subgrupos.")

    # ── Cómo aprende
    if md_tab == "Cómo aprende":
        l = st.columns(3, gap="medium")
        l[0].markdown(ui.md_step("1", "En cada visita", "Automático",
                                 "El pronóstico se recalcula con toda la historia del paciente."), unsafe_allow_html=True)
        l[1].markdown(ui.md_step("2", "Recalibrar", "Con los resultados de aquí",
                                 "Ajusta los números para que «20 %» sea 20 de cada 100 en este hospital. No cambia el "
                                 "orden de los pacientes ni las explicaciones."), unsafe_allow_html=True)
        l[2].markdown(ui.md_step("3", "Reentrenar", "Con PRO-ACT aquí",
                                 "Un candidato con la misma receta que el vigente, con los datos base y los de aquí."),
                      unsafe_allow_html=True)
        st.markdown("<div class='md-note'><b>Nada cambia solo.</b> Cada cambio pasa una puerta de calidad y necesita "
                    "aprobación humana; siempre se puede volver atrás. <b>Sin profecía autocumplida:</b> si Atempo avisa "
                    "y por eso se adelanta la gastrostomía, esa fecha refleja nuestra decisión, no cuándo la necesitaba "
                    "el paciente. Para aprender, la sonda y la VNI se definen por criterios clínicos; si la intervención "
                    "llegó antes, el paciente cuenta como «seguido hasta ese día».</div>", unsafe_allow_html=True)

        local = retrain.collect_training_data(conn, real_only=not synth)
        info = retrain.local_summary(local)
        early = info["decisiones_tempranas"]
        st.markdown("<div class='md-h'>Pacientes de este hospital</div>", unsafe_allow_html=True)
        k = st.columns(4, gap="medium")
        k[0].markdown(ui.md_tile("Con seguimiento", str(info["pacientes"]), None, None), unsafe_allow_html=True)
        k[1].markdown(ui.md_tile("Con criterios de sonda", str(info["eventos_N"]), None, None), unsafe_allow_html=True)
        k[2].markdown(ui.md_tile("Con criterios de VNI", str(info["eventos_R"]), None, None), unsafe_allow_html=True)
        k[3].markdown(ui.md_tile("Intervenciones tempranas", str(sum(early.values()) if early else 0), None,
                                 "Sonda o VNI puestas antes de cumplir criterios clínicos. Se censuran en esa fecha: "
                                 "no cuentan como evento."), unsafe_allow_html=True)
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

        p1, p2 = st.columns(2, gap="medium")
        with p1.container(key="md_recal"):
            st.markdown(ui.md_card_head("Recalibrar", f"Con {config.RECALIBRATION_MIN_OUTCOMES} pacientes seguidos y 10 "
                                        "con el evento."), unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            if c1.button("Calcular recalibración", icon=":material/tune:", width="stretch",
                         disabled=info["pacientes"] < config.RECALIBRATION_MIN_OUTCOMES):
                new_model, rep = retrain.recalibrate(model, local)
                st.session_state["recal"] = (new_model, rep)
            if "recal" in st.session_state:
                new_model, rep = st.session_state["recal"]
                if "motivo" in rep:
                    st.warning(rep["motivo"])
                else:
                    if new_model is None:
                        st.markdown("<div class='md-note' style='margin:10px 0'><b>No hace falta tocar nada.</b> "
                                    "Medido sin hacer trampa, ajustar los números con estos pacientes no mejora el "
                                    "modelo (o no hay bastantes casos). Se volverá a comprobar con más seguimiento."
                                    "</div>", unsafe_allow_html=True)
                    st.dataframe(_cal_table(rep), hide_index=True, width="stretch")
                    st.caption("«Después» medido con validación cruzada por paciente: cada uno, recalibrado sin sus datos.")
                if new_model is not None and c2.button("Aplicar (aprobación humana)", icon=":material/check:",
                                                       type="primary", width="stretch"):
                    m2 = {**metrics, "local_recalibration": {k_: {kk: vv for kk, vv in v_.items() if kk != "corrección"}
                                                            for k_, v_ in rep.items() if isinstance(v_, dict)}}
                    v = registry.save_version(new_model, m2, {**meta, "origin": "app (recalibración local)",
                                                              "app_patients": info["pacientes"]})
                    registry.promote(v)
                    n = predict.predict_all(conn, get_bundle(v))
                    del st.session_state["recal"]
                    st.success(f"{v} es el modelo vigente (recalibrado). Recalculados {n} pacientes.")
                    st.rerun()
        with p2.container(key="md_retrain"):
            st.markdown(ui.md_card_head("Reentrenar", "Tarda unos minutos; se compara con el vigente."),
                        unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if b1.button("Entrenar candidato", icon=":material/model_training:", width="stretch"):
                with st.spinner("Reentrenando con la misma receta que el modelo vigente…"):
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
                                               for name, r in [("vigente", loc["vigente"]), ("candidato", loc["candidato"])]]
                                              ).round(3), hide_index=True)
                st.caption("La banda de incertidumbre (50 modelos) del candidato se recalcula fuera de la app.")
                if ok and b2.button(f"Promover {v}", icon=":material/check:", type="primary", width="stretch"):
                    registry.promote(v)
                    n = predict.predict_all(conn, get_bundle(v))
                    del st.session_state["candidate"]
                    st.success(f"{v} es el modelo vigente. Recalculados {n} pacientes.")
                    st.rerun()

        st.markdown("<div class='md-h'>Versiones</div>", unsafe_allow_html=True)
        vers = pd.DataFrame(registry.list_versions())
        vt = vers[["version", "status", "created_at", "data_source", "origin", "c_index_N", "c_index_R"]].rename(columns={
            "version": "Versión", "status": "Estado", "created_at": "Creada", "data_source": "Datos", "origin": "Origen",
            "c_index_N": "C-index sonda", "c_index_R": "C-index VNI"})
        vt["Estado"] = vt["Estado"].map({"active": "Vigente", "candidate": "Candidata", "retired": "Retirada"}).fillna(vt["Estado"])
        vt["Creada"] = vt["Creada"].astype(str).str.replace("T", " ").str[:16]
        vt["Datos"] = vt["Datos"].map({"synthetic": "Sintéticos", "proact": "PRO-ACT", "raw": "PRO-ACT"}).fillna(vt["Datos"])
        st.dataframe(vt, hide_index=True, width="stretch", column_config={
            "C-index sonda": st.column_config.NumberColumn(format="%.3f"),
            "C-index VNI": st.column_config.NumberColumn(format="%.3f")})
        if st.button("Volver a la versión anterior", icon=":material/undo:", type="tertiary", key="md_rollback"):
            r = registry.rollback()
            if r:
                predict.predict_all(conn, get_bundle(r))
                st.rerun()
            else:
                st.info("No hay ninguna versión anterior.")
