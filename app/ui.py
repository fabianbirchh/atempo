"""
Capa visual de Atempo: estilos, componentes HTML y tema de las gráficas.

Solo presentación: no calcula nada clínico. Todo lo que se muestra sale de
predict.py / explain.py tal cual.
"""
from __future__ import annotations

import html
import re
from datetime import date, timedelta

import plotly.graph_objects as go
import streamlit as st

# Paleta
INK = "#0F172A"
MUTED = "#64748B"
LINE = "#E8EBF0"
ACCENT = "#A6322D"
MARK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="Atempo"><g transform="rotate(45 32 32)"><path d="M44.62 13.98 A22 22 0 0 1 33.92 53.92" fill="none" stroke="#A6322D" stroke-width="7" stroke-linecap="round"/><path d="M30.08 53.92 A22 22 0 0 1 19.38 13.98" fill="none" stroke="#2F5D8A" stroke-width="7" stroke-linecap="round"/><circle cx="32" cy="9.5" r="4.8" fill="#7E2420"/></g></svg>'  # símbolo Atempo (assets/brand/atempo-mark.svg)
C_N = "#A6322D"   # comer (rojo IDIBELL), igual que viz.py
C_R = "#2F5D8A"   # respiración, igual que viz.py
# Un solo color de acento: cuanto más intenso, más prioridad
LIGHT_COLOR = {"rojo": "#A6322D", "amarillo": "#D99894", "verde": "#CBD5E1", "gris": "#94A3B8", None: "#E2E8F0"}
LIGHT_SOFT = {"rojo": "#FBEFEE", "amarillo": "#FDF7F6", "verde": "#FFFFFF", "gris": "#FFFFFF", None: "#FFFFFF"}
LIGHT_LABEL = {"rojo": "Plantear gastrostomía", "amarillo": "Vigilar de cerca",
               "verde": "Estable", "gris": "Con sonda", None: "Sin pronóstico"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
[data-testid="InputInstructions"] { display: none !important; }
.stApp { background: #F6F7F9; }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1280px; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stDecoration"], #MainMenu, footer, .stAppDeployButton, [data-testid="stAppDeployButton"],
[data-testid="stMainMenu"], [data-testid="stToolbarActions"] { display: none !important; }
[data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { visibility: visible !important; }

h1, h2, h3, .pg-title, .pg-brand-name, .gate-h { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important; }
h1, h2, h3 { letter-spacing: -0.02em; color: #0F172A; font-weight: 700 !important; }
h1 { font-size: 2rem !important; }
h3 { font-size: 1.05rem !important; }

/* Barra lateral */
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E8EBF0; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
section[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
section[data-testid="stSidebar"] [role="radiogroup"] label {
  padding: 9px 12px; border-radius: 10px; width: 100%; transition: background .15s ease; cursor: pointer;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #F1F5F9; }
section[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #FBEFEE; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #A6322D; font-weight: 600; }
section[data-testid="stSidebar"] [role="radiogroup"] p { font-size: 0.95rem; font-weight: 500; color: #334155; }

/* Contenedores con borde = tarjetas */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) {
  border-radius: 16px;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF; border: 1px solid #E8EBF0 !important; border-radius: 16px !important;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04);
}

/* Métricas nativas */
div[data-testid="stMetric"] { background: transparent; }
div[data-testid="stMetricLabel"] p { color: #64748B; font-size: .8rem; font-weight: 500; }
div[data-testid="stMetricValue"] { font-weight: 700; letter-spacing: -0.02em; }

/* Pestañas */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid #E8EBF0; }
.stTabs [data-baseweb="tab"] { padding: 10px 14px; font-weight: 500; color: #64748B; }
.stTabs [aria-selected="true"] { color: #0F172A !important; }
.stTabs [data-baseweb="tab-highlight"] { background: #A6322D; height: 2px; }

/* Botones */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 10px; font-weight: 600; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(15,23,42,.05);
}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] { border: none; }

/* Inputs */
.stTextInput input, .stNumberInput input, .stDateInput input, div[data-baseweb="select"] > div {
  border-radius: 10px !important;
}
.stDataFrame { border-radius: 12px; overflow: hidden; }

/* Componentes propios */
.pg-kicker { font-size: .75rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #64748B; margin-bottom: 4px; }
.pg-title { font-size: 2rem; font-weight: 800; letter-spacing: -0.03em; color: #0F172A; line-height: 1.15; margin: 0 0 4px 0; }
.pg-sub { color: #64748B; font-size: .95rem; margin-bottom: 18px; }
.pg-card { background: #FFFFFF; border: 1px solid #E8EBF0; border-radius: 16px; padding: 18px 20px;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04); height: 100%; }
.pg-kpi-label { display: flex; align-items: center; gap: 8px; color: #64748B; font-size: .82rem; font-weight: 500; }
.pg-kpi-value { font-size: clamp(1.35rem, 2.1vw, 2.1rem); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 800; letter-spacing: -0.03em; color: #0F172A; margin-top: 6px; line-height: 1; }
.pg-kpi-sub { color: #94A3B8; font-size: .78rem; margin-top: 6px; }
.pg-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; flex: none; }
.pg-pill { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
  font-size: .78rem; font-weight: 600; }
.pg-hero { border-radius: 20px; padding: 22px 24px; border: 1px solid; }
.pg-hero-msg { font-size: 1.25rem; font-weight: 700; letter-spacing: -0.015em; line-height: 1.35; color: #0F172A; margin-top: 10px; }
.pg-meta { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.pg-chip { background: #F1F5F9; color: #334155; border-radius: 8px; padding: 4px 10px; font-size: .8rem; font-weight: 500; }
.pg-factor { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 12px;
  border-radius: 12px; background: #F8FAFC; margin-bottom: 8px; font-size: .9rem; color: #1E293B; }
.pg-factor-tag { font-size: .75rem; font-weight: 600; padding: 3px 8px; border-radius: 999px; white-space: nowrap; }
.pg-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 18px; }
.pg-logo { width: 38px; height: 38px; display: flex; align-items: center; justify-content: center; }
.pg-logo svg { width: 38px; height: 38px; }
.pg-logo-old { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #A6322D 0%, #2F5D8A 100%); color: white; font-weight: 800; font-size: 1.05rem;
  box-shadow: 0 6px 16px rgba(166,50,45,.35); }
.pg-brand-name { font-weight: 800; font-size: 1.15rem; letter-spacing: -0.02em; color: #0F172A; line-height: 1.1; }
.pg-brand-sub { color: #94A3B8; font-size: .72rem; font-weight: 500; }
.pg-side-card { background: #F8FAFC; border: 1px solid #E8EBF0; border-radius: 12px; padding: 12px 14px; font-size: .78rem; color: #475569; line-height: 1.5; }
.pg-note { color: #94A3B8; font-size: .78rem; line-height: 1.5; }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS + CAL_CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def dot(light, size: int = 9) -> str:
    c = LIGHT_COLOR.get(light, LIGHT_COLOR[None])
    return f'<span class="pg-dot" style="background:{c};width:{size}px;height:{size}px;"></span>'



# ── ALSFRS-R: qué significa cada respuesta (resumen en lenguaje llano) ──
ALS_ITEMS = {
    "q1": ("1 · Habla", {4: "Normal", 3: "Alteración que se nota", 2: "Se entiende si repite",
                         1: "Necesita apoyo no verbal", 0: "Sin habla útil"}),
    "q2": ("2 · Salivación", {4: "Normal", 3: "Algo de exceso, babeo nocturno", 2: "Exceso moderado, algo de babeo",
                              1: "Exceso claro con babeo", 0: "Babeo constante"}),
    "q3": ("3 · Deglución", {4: "Normal", 3: "Se atraganta a veces", 2: "Ha cambiado la textura de la dieta",
                             1: "Necesita complemento por sonda", 0: "Nada por boca: solo sonda"}),
    "q4": ("4 · Escritura", {4: "Normal", 3: "Lenta o irregular, legible", 2: "No todas las palabras se leen",
                             1: "Coge el bolígrafo, no escribe", 0: "No puede coger el bolígrafo"}),
    "q5a": ("5a · Cortar la comida", {4: "Normal", 3: "Lento y torpe, sin ayuda", 2: "Corta casi todo, a veces con ayuda",
                                      1: "Se la cortan, come solo", 0: "Necesita que le den de comer"}),
    "q5b": ("5b · Manejo con gastrostomía", {4: "Normal", 3: "Torpe, pero lo hace todo", 2: "Necesita algo de ayuda",
                                             1: "Ayuda mínima del cuidador", 0: "No puede hacer nada"}),
    "q6": ("6 · Vestido e higiene", {4: "Normal", 3: "Solo, con esfuerzo", 2: "Ayuda a ratos o adaptaciones",
                                     1: "Necesita ayuda de otra persona", 0: "Dependiente total"}),
    "q7": ("7 · Girarse en la cama", {4: "Normal", 3: "Lento y torpe, sin ayuda", 2: "Solo, con mucha dificultad",
                                      1: "Empieza, pero no lo completa", 0: "No puede"}),
    "q8": ("8 · Caminar", {4: "Normal", 3: "Algo de dificultad", 2: "Camina con ayuda",
                           1: "Se mueve, pero no camina", 0: "Sin movimiento útil de piernas"}),
    "q9": ("9 · Subir escaleras", {4: "Normal", 3: "Lento", 2: "Inestable o se cansa",
                                   1: "Necesita ayuda", 0: "No puede"}),
    "r1_dyspnea": ("10 · Disnea", {4: "Ninguna", 3: "Al caminar", 2: "Al comer, vestirse o asearse",
                                   1: "En reposo", 0: "Dificultad importante"}),
    "r2_orthopnea": ("11 · Ortopnea", {4: "Ninguna", 3: "Algo al dormir, sin más almohadas", 2: "Necesita más de 2 almohadas",
                                       1: "Solo duerme incorporado", 0: "No puede dormir"}),
    "r3_resp_insufficiency": ("12 · Insuficiencia respiratoria", {4: "Ninguna", 3: "VNI a ratos",
                                                                   2: "VNI continua por la noche", 1: "VNI día y noche",
                                                                   0: "Ventilación invasiva"}),
}


_ICO_PERSON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
               'stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>')
_ICO_PLUS = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
             'stroke-linejoin="round"><circle cx="10" cy="8" r="4"/><path d="M2 21c0-4.4 3.6-7 8-7 1.4 0 2.7.3 3.8.8"/>'
             '<path d="M19 14v6M16 17h6"/></svg>')


def visit_choice_html() -> str:
    """Las dos tarjetas de «Nueva visita»: paciente ya registrado o paciente nuevo."""
    def card(href, cls, ico, title, text):
        return (f'<a class="nv-card {cls}" href="{href}" target="_self"><div class="nv-ico">{ico}</div>'
                f'<div class="nv-ct">{title}</div><div class="nv-cs">{text}</div>'
                f'<div class="nv-go">Empezar <i>→</i></div></a>')
    return ('<div class="nv-choice">'
            + card("?nv=registrado&s=clinico", "", _ICO_PERSON, "Paciente ya registrado",
                   "Viene a revisión. Todo llega relleno con su última visita.")
            + card("?nv=nuevo&s=clinico", "nv-card-new", _ICO_PLUS, "Paciente nuevo",
                   "Primera vez en la unidad. Alta y primera visita en un solo paso.")
            + '</div>')


def md_inline(text: str) -> str:
    """Markdown mínimo (solo **negrita**) a HTML seguro."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(text))


def page_header(kicker: str, title: str, sub: str | None = None) -> None:
    s = f'<div class="pg-kicker">{esc(kicker)}</div><div class="pg-title">{esc(title)}</div>'
    if sub:
        s += f'<div class="pg-sub">{esc(sub)}</div>'
    st.markdown(s, unsafe_allow_html=True)


def kpi(label: str, value, sub: str | None = None, light=None, color: str | None = None) -> str:
    lead = dot(light) if light is not None else (
        f'<span class="pg-dot" style="background:{color}"></span>' if color else "")
    sub_html = f'<div class="pg-kpi-sub">{esc(sub)}</div>' if sub else ""
    return (f'<div class="pg-card"><div class="pg-kpi-label">{lead}{esc(label)}</div>'
            f'<div class="pg-kpi-value">{esc(value)}</div>{sub_html}</div>')


def kpi_row(items: list[str]) -> None:
    cols = st.columns(len(items))
    for c, h in zip(cols, items):
        c.markdown(h, unsafe_allow_html=True)


def pill(light) -> str:
    c, bg = LIGHT_COLOR.get(light, LIGHT_COLOR[None]), LIGHT_SOFT.get(light, LIGHT_SOFT[None])
    return f'<span class="pg-pill" style="background:{bg};color:{c}">{dot(light, 7)}{esc(LIGHT_LABEL.get(light, "—"))}</span>'


def hero(light, message: str, chips: list[str]) -> None:
    c, bg = LIGHT_COLOR.get(light, LIGHT_COLOR[None]), LIGHT_SOFT.get(light, LIGHT_SOFT[None])
    chips_html = "".join(f'<span class="pg-chip">{esc(x)}</span>' for x in chips)
    st.markdown(
        f'<div class="pg-hero" style="background:{bg};border-color:{c}33">'
        f'{pill(light)}<div class="pg-hero-msg">{esc(message)}</div>'
        f'<div class="pg-meta">{chips_html}</div></div>', unsafe_allow_html=True)


def factor(text: str, up: bool) -> str:
    if up:
        tag = '<span class="pg-factor-tag" style="background:#FBEFEE;color:#A6322D">↑ aumenta el riesgo</span>'
    else:
        tag = '<span class="pg-factor-tag" style="background:#F1F5F9;color:#64748B">↓ reduce el riesgo</span>'
    return f'<div class="pg-factor"><span>{esc(text)}</span>{tag}</div>'


def brand_html() -> str:
    return f'<div class="tb-brand">{MARK}<span>atempo</span></div>'



TOPBAR_CSS = """
<style>
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], header[data-testid="stHeader"] { display:none !important; }
/* Ocupa todo el ancho de la pantalla */
.block-container { max-width:100% !important; padding:0 2.25rem 1rem !important; }
/* Barra superior fina, estilo apple.com: translúcida, de lado a lado, sin tarjeta */
.st-key-topbar { position:sticky; top:0; z-index:999; margin-top:-2rem; padding:5px 0;
  background:#FAFAFC; box-shadow:0 0 0 100vmax #FAFAFC, 0 1px 0 100vmax rgba(0,0,0,.07); clip-path:inset(0 -100vmax -1px); }
.st-key-topbar [data-testid="stMarkdownContainer"], .st-key-topbar [data-testid="stMarkdownContainer"] > div,
.st-key-topbar [data-testid="stMarkdown"] { margin:0 !important; }   /* sin el -16px de Streamlit: el logo queda centrado */
.st-key-topbar [data-testid="stElementContainer"] { margin:0 !important; }
.st-key-topbar [data-testid="stHorizontalBlock"] { min-height:38px; align-items:center; }
.st-key-topbar .tb-brand { display:flex; align-items:center; gap:9px; height:34px; text-decoration:none; }
.st-key-topbar .tb-brand svg { width:26px; height:26px; flex:none; }
.st-key-topbar .tb-brand span { font:700 1.15rem/1 'Plus Jakarta Sans',Inter,sans-serif; letter-spacing:-.02em; color:#1D1D1F; }
.st-key-topbar .st-key-nav { align-self:center; }   /* menú centrado en la barra */
.st-key-topbar [data-testid="stButtonGroup"] { justify-content:center; gap:6px; }
.st-key-topbar [data-testid="stButtonGroup"] button { border:none !important; background:transparent !important;
  box-shadow:none !important; color:#1D1D1F; padding:4px 14px; min-height:0; border-radius:8px !important; opacity:.8; }
.st-key-topbar [data-testid="stButtonGroup"] button:hover { opacity:1; }
.st-key-topbar [data-testid="stButtonGroup"] button p { font-size:.86rem; font-weight:500; }
.st-key-topbar [data-testid="stButtonGroup"] button[kind$="Active"],
.st-key-topbar [data-testid="stButtonGroup"] button[aria-checked="true"],
.st-key-topbar [data-testid="stButtonGroup"] button[aria-pressed="true"] { opacity:1; color:#A6322D !important; }
.st-key-topbar [data-testid="stButtonGroup"] button[kind$="Active"] p { font-weight:600; }
.st-key-topbar [data-testid="stPopover"] button { border:none !important; background:transparent !important;
  box-shadow:none !important; color:#1D1D1F; min-height:0; padding:4px 6px; opacity:.8; }
.st-key-topbar [data-testid="stPopover"] button:hover { opacity:1; }
.st-key-topbar [data-testid="stPopover"] button p { font-size:.86rem; }
.st-key-topbar [data-testid="stColumn"]:last-child [data-testid="stVerticalBlock"] { align-items:flex-end; }
/* derecha de la barra: «Modelo» · usuario */
.st-key-tb_right { gap:4px !important; flex-wrap:nowrap !important; }
.st-key-tb_right [data-testid="stElementContainer"] { width:auto !important; }
.st-key-tb_modelo button, .st-key-tb_modelo_on button { border:none !important; background:transparent !important;
  box-shadow:none !important; color:#1D1D1F !important; min-height:0 !important; padding:5px 12px 5px 10px !important;
  border-radius:999px !important; opacity:.8; gap:6px; transition:background .15s ease, opacity .15s ease; }
.st-key-tb_modelo button:hover { opacity:1; background:#EEF1F5 !important; }
.st-key-tb_modelo button p, .st-key-tb_modelo_on button p { font-size:.86rem; font-weight:500; }
.st-key-tb_modelo button [data-testid="stIconMaterial"], .st-key-tb_modelo_on button [data-testid="stIconMaterial"] {
  font-size:17px !important; }
.st-key-tb_modelo_on button { opacity:1; color:#A6322D !important; background:#FBEFEE !important; }
.st-key-tb_modelo_on button p { font-weight:600; }
.st-key-topbar .tb-sep { display:block; width:1px; height:18px; background:#E2E8F0; margin:0 4px; }
</style>
"""


def brand() -> None:
    st.sidebar.markdown(
        f'<div class="pg-brand"><div class="pg-logo">{MARK}</div><div>'
        '<div class="pg-brand-name">atempo</div>'
        '<div class="pg-brand-sub">Comer y respirar, a tiempo</div></div></div>',
        unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int | None = None) -> go.Figure:
    """Tema común para todas las gráficas: limpio, sin ruido, tipografía Inter."""
    fig.update_layout(
        font=dict(family="Inter, -apple-system, sans-serif", size=12, color="#334155"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", bordercolor=LINE, font=dict(family="Inter", size=12, color=INK)),
        legend=dict(font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
    )
    if fig.layout.title and fig.layout.title.text:
        fig.update_layout(title_font=dict(size=13, color=INK))
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=LINE, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor="#EEF1F5", zeroline=False, linecolor=LINE, tickfont=dict(color=MUTED))
    fig.update_annotations(font=dict(size=11, color=MUTED))
    if height:
        fig.update_layout(height=height)
    return fig


DPM_ = 30.44
_MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def window_left(w, visit_date, today: date | None = None):
    """Ventana segura contada desde HOY: la que dio la visita menos el tiempo que ha pasado desde entonces.

    0 = ya usa VNI · None = más de 12 meses · negativa = según esa visita, ya se habrá cerrado."""
    if w is None or w != w:
        return None
    if w == 0:
        return 0.0
    if visit_date is None or (not isinstance(visit_date, str) and visit_date != visit_date):
        return float(w)
    left = float(w) - ((today or date.today()) - date.fromisoformat(str(visit_date)[:10])).days / DPM_
    return left if left != 0 else -0.01


def window_text(left) -> str:
    """Texto corto de la ventana (ya contada desde hoy) para listas y tarjetas."""
    if left is None or left != left:
        return "> 12 meses"
    if left == 0:
        return "Ya usa VNI"
    if left < 0:
        return "Cerrada"
    if left < 1:
        return "< 1 mes"
    return f"≈ {left:.0f} meses"


def month_year(d) -> str:
    return f"{_MES[d.month - 1]} {d.year}"


def window_bar(w, light=None, has_niv: bool = False, start: date | None = None, today: date | None = None) -> str:
    """Ventana segura en HTML. Arriba, la frase (cuándo se cierra y cuánto queda); debajo, una barra de 12 meses
    desde la visita: azul = más segura, rosa = más arriesgada, marca negra = hoy. Solo dos etiquetas fijas
    (inicio y 12 m), para que nada se pise a ningún ancho. Si ya usa VNI no hay barra: solo la frase."""
    today = today or date.today()
    start = start or today
    el = max(0.0, (today - start).days / DPM_)
    pct = lambda m: f"{100 * max(0.0, min(m, 12.0)) / 12:.1f}%"
    start_lab = "Hoy" if (date.today() - start).days < 15 else (
        f"Visita del {start.day} {_MES[start.month - 1]}" + (f" {start.year}" if start.year != date.today().year else ""))
    if has_niv:
        return ('<div class="ws ws-closed"><i class="ws-ic">air</i><div>'
                '<b>Ventana cerrada: ya usa VNI</b><span>Si la gastrostomía está indicada, cuanto antes mejor: la '
                'respiración seguirá empeorando.</span></div></div>')
    if w is None or w != w:
        head, sub, m = "Más de 12 meses", "El riesgo de necesitar VNI es bajo durante el próximo año.", 12.0
    else:
        m = min(float(w), 12.0)
        end = start + timedelta(days=round(m * DPM_))
        left = m - el
        if today != date.today():                     # se mira tal como estaba en una visita pasada
            head, sub = f"Se cierra hacia {month_year(end)}", f"{window_text(m)} desde la visita."
        elif end >= today:
            head = f"Se cierra hacia {month_year(end)}"
            sub = (f"Quedan {window_text(left)}." if left >= 1 else "Queda menos de un mes.")
        else:
            head, sub = f"Se cerró hacia {month_year(end)}", "Conviene verle pronto."
    now = f'<i class="ws-now" style="left:{pct(el)}" title="Hoy"></i>' if 0.5 <= el <= 12 else ""
    dot = "" if m >= 12 else f'<i class="ws-dot" style="left:{pct(m)}"></i>'
    leg = ('<span class="ws-lg"><i style="background:#2F5D8A"></i>más segura</span>'
           + ("" if m >= 12 else '<span class="ws-lg"><i style="background:#EBD3D1"></i>más arriesgada</span>')
           + ('<span class="ws-lg"><i class="ws-lg-now"></i>hoy</span>' if now else ""))
    return (f'<div class="ws"><div class="ws-h"><b>{esc(head)}</b><span>{esc(sub)}</span></div>'
            f'<div class="ws-tr"><span class="ws-safe" style="width:{pct(m)}"></span>{dot}{now}</div>'
            f'<div class="ws-ax"><span>{esc(start_lab)}</span><span class="ws-lgs">{leg}</span><span>12 meses</span></div></div>')


# ── Modo paciente ─────────────────────────────────────────────────────
PATIENT_TITLE = {
    "es": {"rojo": "Es un buen momento para hablar de la gastrostomía",
           "amarillo": "Empezar a hablarlo, sin prisas",
           "verde": "Por ahora, todo tranquilo",
           "gris": "Ya te alimentas por sonda"},
    "ca": {"rojo": "És un bon moment per parlar de la gastrostomia",
           "amarillo": "Començar a parlar-ne, sense presses",
           "verde": "De moment, tot tranquil",
           "gris": "Ja t'alimentes per sonda"},
}
PATIENT_STEPS = {
    "es": ["Ahora", "Próximas visitas", "Más adelante"],
    "ca": ["Ara", "Properes visites", "Més endavant"],
}
PATIENT_QUESTIONS = {
    "es": ["¿Qué es exactamente la gastrostomía y cómo se coloca?",
           "¿Por qué es más segura cuando aún respiro bien?",
           "¿Podré seguir comiendo por la boca si quiero?",
           "¿Cómo es la recuperación y quién me ayudará en casa?"],
    "ca": ["Què és exactament la gastrostomia i com es col·loca?",
           "Per què és més segura quan encara respiro bé?",
           "Podré continuar menjant per la boca si vull?",
           "Com és la recuperació i qui m'ajudarà a casa?"],
}


def patient_card(light, title: str, text_html: str) -> None:
    c = LIGHT_COLOR.get(light, LIGHT_COLOR[None])
    st.markdown(
        f'<div style="background:linear-gradient(180deg,#FFFFFF 0%,#FFFBFA 100%);border:1px solid #E8EBF0;'
        f'border-radius:24px;padding:30px 32px;box-shadow:0 8px 30px rgba(15,23,42,.06)">'
        f'<div style="display:flex;align-items:center;gap:10px">{dot(light, 12)}</div>'
        f'<div style="font-size:1.7rem;font-weight:800;letter-spacing:-0.025em;color:#0F172A;margin:12px 0 14px;'
        f'line-height:1.2">{esc(title)}</div>'
        f'<div style="font-size:1.08rem;line-height:1.65;color:#334155">{text_html}</div></div>',
        unsafe_allow_html=True)


def patient_steps(light, lang: str = "es") -> None:
    active = {"rojo": 0, "amarillo": 1, "verde": 2}.get(light)
    cells = []
    for i, name in enumerate(PATIENT_STEPS[lang]):
        on = i == active
        cells.append(
            f'<div style="flex:1;text-align:center;padding:16px 8px;border-radius:14px;'
            f'background:{"#FBEFEE" if on else "#F8FAFC"};border:1px solid {"#EFCFCC" if on else "#EEF1F5"}">'
            f'<div style="font-weight:{700 if on else 500};color:{"#A6322D" if on else "#94A3B8"};font-size:.98rem">'
            f'{esc(name)}</div></div>')
    st.markdown(f'<div style="display:flex;gap:10px">{"".join(cells)}</div>', unsafe_allow_html=True)


def questions(lang: str = "es") -> str:
    return "".join(
        f'<div class="pg-factor"><span>{esc(q)}</span></div>' for q in PATIENT_QUESTIONS[lang])


AGENDA_CSS = """
<style>
.st-key-agenda .stButton > button {
  justify-content: flex-start; text-align: left; font-size: .78rem; font-weight: 600; padding: 6px 9px;
  min-height: 0; background: #F8FAFC; border: 1px solid #EEF1F5; box-shadow: none; color: #1E293B;
}
.st-key-agenda .stButton > button:hover { background: #FBEFEE; border-color: #EFCFCC; color: #A6322D; }
.st-key-agenda .stButton > button[kind="tertiary"] { background: transparent; border: none; color: #94A3B8;
  font-size: .72rem; justify-content: center; padding: 0; }
.st-key-agenda .stButton > button p { font-size: .78rem; }
.st-key-agenda [data-testid="stVerticalBlock"] { gap: .35rem; }
</style>
"""


# ── Calendario mensual ────────────────────────────────────────────────
CAL_CSS = """
<style>
.cal { width:100% !important; border-collapse:separate !important; border-spacing:0; table-layout:fixed; border:none !important; margin:0 !important; }
.cal tr, .cal thead tr { background:transparent !important; border:none !important; }
.cal th, .cal td { border:none !important; background:transparent !important; }
.cal th { font-size:.7rem; font-weight:600; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em;
  text-align:left; padding:0 10px 10px; }
.cal td { vertical-align:top; height:76px; padding:5px 6px 4px !important; border-top:1px solid #EEF1F5 !important; }
.cal td:not(:last-child) { border-right:1px solid #EEF1F5 !important; }
.cal th { padding:0 10px 10px !important; }
.cal a.cell { display:block; height:100%; text-decoration:none !important; color:inherit; border-radius:12px;
  margin:-4px; padding:4px; transition:background .15s ease; }
.cal a.cell:hover { background:#F8FAFC; }
.cal .sel a.cell { background:#FDF7F6; }
.cal .num { font-size:.85rem; font-weight:600; color:#0F172A; width:26px; height:26px; display:flex;
  align-items:center; justify-content:center; border-radius:50%; margin-bottom:2px; }
.cal .out .num { color:#CBD5E1; }
.cal .today .num { background:#A6322D; color:#fff; }
.cal .ev { font-size:.72rem; color:#334155; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  padding:2px 6px; border-radius:6px; margin-bottom:2px; display:flex; gap:6px; align-items:center; }
.cal .ev i { width:3px; height:12px; border-radius:2px; flex:none; }
.cal .ev.hi { background:#FBEFEE; color:#7E2420; font-weight:600; }
.cal .ev.past { color:#94A3B8; }
.cal .more { font-size:.68rem; color:#94A3B8; padding-left:6px; }
.row-link { display:flex; align-items:center; gap:14px; padding:12px 6px; border-bottom:1px solid #F1F5F9;
  text-decoration:none !important; color:inherit; border-radius:10px; transition:background .15s ease; }
.row-link:hover { background:#F8FAFC; }
.row-time { font-variant-numeric:tabular-nums; font-weight:600; color:#0F172A; width:46px; font-size:.9rem; }
.row-main { flex:1; min-width:0; }
.row-name { font-weight:600; color:#0F172A; font-size:.92rem; }
.row-sub { color:#64748B; font-size:.8rem; margin-top:2px; }
.row-chev { color:#CBD5E1; font-size:1.1rem; }
.u-card { background:#fff; border:1px solid #E8EBF0; border-radius:16px; padding:12px 16px 10px; margin-bottom:16px;
  box-shadow:0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04); }
.u-head { display:flex; justify-content:space-between; align-items:baseline; font-weight:700; color:#0F172A;
  font-family:'Plus Jakarta Sans',Inter,sans-serif; font-size:1.02rem; }
.u-n { font-family:Inter,sans-serif; font-weight:500; font-size:.78rem; color:#94A3B8; margin-top:1px; }
.u-t { font-size:.72rem; font-weight:600; color:#64748B; text-transform:uppercase; letter-spacing:.05em; margin:10px 0 5px; }
.u-bar { display:flex; height:12px; border-radius:6px; overflow:hidden; gap:2px; background:#F1F5F9; }
.u-bar span { display:block; min-width:4px; }
.u-legend { display:flex; flex-wrap:wrap; gap:4px 12px; margin-top:6px; }
.u-leg { font-size:.74rem; color:#64748B; display:inline-flex; align-items:center; gap:5px; }
.u-leg i { width:8px; height:8px; border-radius:2px; display:inline-block; }
.u-leg b { color:#0F172A; font-weight:600; }
.u-prep { display:flex; gap:8px; margin-top:10px; }
.u-prep > div { flex:1; background:#F8FAFC; border-radius:10px; padding:7px 9px; }
.u-prep b { display:block; font-size:1.05rem; color:#0F172A; }
.u-prep span { font-size:.7rem; color:#64748B; line-height:1.2; display:block; }
.u-t em { font-style:normal; color:#A6322D; margin-left:4px; }
.u-who { display:flex; align-items:center; gap:10px; padding:7px 8px; margin:0 -8px; border-radius:8px;
  text-decoration:none !important; color:inherit; transition:background .15s ease; }
.u-who:hover { background:#F8FAFC; }
.u-who b { font-size:.86rem; color:#0F172A; width:48px; flex:none; }
.u-who span { font-size:.76rem; color:#64748B; flex:1; min-width:0; }
.u-who i { font-style:normal; color:#CBD5E1; }
.u-more { font-size:.72rem; color:#94A3B8; padding:2px 0 0; }
.u-ok { font-size:.8rem; color:#475569; background:#F8FAFC; border-radius:10px; padding:9px 11px; margin-top:10px; }
.u-prep small { display:block; font-size:.66rem; color:#94A3B8; margin-top:2px; }
.u-alert { margin-top:10px; background:#FBEFEE; border-radius:10px; padding:8px 10px; font-size:.78rem; color:#7E2420; }
.u-alert b { display:block; margin-bottom:2px; }
.u-alert a { color:#A6322D !important; font-weight:600; text-decoration:none; margin-right:4px; }
.st-key-daybox { padding-top:4px; }
.plist { background:#fff; border:1px solid #E8EBF0; border-radius:16px; padding:6px 10px;
  box-shadow:0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04); }
.pl-row { display:grid; grid-template-columns: 4px 1.5fr 1.9fr 1fr 1.1fr 1.1fr .7fr .6fr .9fr 14px; gap:12px;
  align-items:center; padding:11px 8px; border-bottom:1px solid #F1F5F9; text-decoration:none !important;
  color:inherit; border-radius:10px; transition:background .15s ease; }
a.pl-row:hover { background:#F8FAFC; }
.pl-row:last-child { border-bottom:none; }
.pl-row .pg-pill { white-space:nowrap; font-size:.76rem; }
.pl-row .row-sub { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pl-head { font-size:.68rem; font-weight:600; color:#94A3B8; text-transform:uppercase; letter-spacing:.05em; padding:8px; }
.pl-bar { width:4px; height:34px; border-radius:2px; }
.pl-v { font-variant-numeric:tabular-nums; color:#0F172A; font-weight:600; font-size:.88rem; }
.pl-s { color:#64748B; font-size:.82rem; font-variant-numeric:tabular-nums; }
.pl-d { color:#A6322D; font-size:.75rem; font-weight:600; margin-left:2px; }
.pl-mb { display:inline-block; width:56px; height:6px; border-radius:3px; background:#EEF1F5; overflow:hidden;
  vertical-align:middle; margin-right:8px; }
.pl-mb span { display:block; height:100%; border-radius:3px; }
.pl-pct, .pl-na { font-size:.8rem; color:#334155; font-variant-numeric:tabular-nums; }
/* Agenda: visitas del día */
.dl-row { grid-template-columns: 4px 44px minmax(150px,1.5fr) minmax(160px,1.2fr) minmax(80px,.7fr) minmax(140px,1.1fr) 40px;
  position:relative;
  padding:12px 8px; }
.dl-row > span { min-width:0; }
div.dl-row:not(.pl-head):hover { background:#F8FAFC; }
.dl-row .dl-go { position:absolute; inset:0; border-radius:10px; z-index:1; }
.dl-row .dl-ficha { position:relative; z-index:2; font-size:.74rem; font-weight:600; color:#94A3B8 !important;
  text-decoration:none !important; padding:4px 6px; border-radius:6px; justify-self:end; }
.dl-row .dl-ficha:hover { color:#A6322D !important; background:#FBEFEE; }
.dl-row .row-chev { justify-self:end; padding-right:6px; }
.dl-row.pl-head > span { white-space:nowrap; }
.dl-row .row-time { width:auto; }
.dl-row .row-sub, .dl-row .pl-s, .dl-win { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.dl-row .pl-s { font-size:.8rem; }
.dl-past .row-name, .dl-past .row-time { color:#94A3B8; }
.dl-risk { display:flex; align-items:center; gap:8px; font-size:.76rem; color:#64748B; line-height:1.5; }
.dl-risk .dl-rl { width:38px; flex:none; }
.dl-risk .pl-mb { width:auto; flex:1; max-width:90px; margin:0; }
.dl-risk b { font-weight:600; color:#334155; width:34px; text-align:right; font-variant-numeric:tabular-nums; flex:none; }
/* La lista del día llega hasta abajo, igual que la columna de la derecha */
[data-testid="stLayoutWrapper"]:has(> .st-key-dayleft) { flex:1 1 auto; }
.st-key-dayleft { height:100%; }
.st-key-dayleft > [data-testid="stElementContainer"]:has(.plist) { flex:1; }
.st-key-dayleft [data-testid="stMarkdown"]:has(.plist), .st-key-dayleft [data-testid="stMarkdownContainer"]:has(.plist) { height:100%; margin:0; }
.st-key-dayleft .plist { height:100%; display:flex; flex-direction:column; }
.dl-foot { margin-top:auto; padding:12px 8px 6px; font-size:.76rem; color:#94A3B8; }
.day-brief { background:#fff; border:1px solid #E8EBF0; border-left:4px solid #A6322D; border-radius:12px;
  padding:12px 16px; margin-bottom:12px; font-size:.92rem; color:#334155; line-height:1.45; }
.day-brief b { color:#0F172A; }
/* Agenda: calendario pequeño para cambiar de día */
.mc-title { font:700 1rem 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; white-space:nowrap; }
.st-key-minical [data-testid="stColumn"]:not(:first-child) { display:flex; justify-content:center; }
.st-key-minical .stButton > button { min-height:0; padding:2px 6px; color:#475569; border:none !important; background:transparent !important; box-shadow:none !important; }
.st-key-minical .stButton > button:hover { color:#A6322D; }
.mcal { width:100% !important; border-collapse:separate !important; border-spacing:0 2px; table-layout:fixed;
  border:none !important; margin:2px 0 0 !important; }
.mcal tr, .mcal th, .mcal td { border:none !important; background:transparent !important; }
.mcal th { font-size:.66rem; font-weight:600; color:#94A3B8; text-align:center; padding:0 0 4px !important; }
.mcal td { padding:0 !important; text-align:center; }
.mcal a { display:flex; flex-direction:column; align-items:center; justify-content:flex-start; height:40px; padding-top:3px;
  border-radius:10px; text-decoration:none !important; color:#0F172A; transition:background .15s ease; }
.mcal a:hover { background:#F1F5F9; }
.mcal .mc-d { font-size:.8rem; font-weight:600; width:24px; height:24px; line-height:24px; border-radius:50%; }
.mcal .out a { color:#CBD5E1; }
.mcal .sel a { background:#FBEFEE; }
.mcal .today .mc-d { background:#A6322D; color:#fff; }
.mc-n { font-size:.62rem; font-weight:600; color:#64748B; line-height:1; margin-top:1px; }
.mc-n.hot { color:#A6322D; }
.mc-n.hot::before { content:""; display:inline-block; width:5px; height:5px; border-radius:50%; background:#A6322D;
  margin-right:3px; vertical-align:1px; }
.mc-leg { font-size:.7rem; color:#94A3B8; margin-top:6px; }
/* Nueva visita */
/* Página «Modelo» */
.md-ver { display:flex; gap:10px; align-items:flex-start; background:#fff; border:1px solid #E8EBF0; border-radius:14px;
  padding:12px 16px; margin-bottom:6px; }
.md-ver-dot { width:8px; height:8px; border-radius:50%; background:#2E9E6B; margin-top:6px; flex:none;
  box-shadow:0 0 0 4px rgba(46,158,107,.15); }
.md-ver b { display:block; font-size:.88rem; color:#0F172A; }
.md-ver span { font-size:.78rem; color:#64748B; }
.md-warn { background:#FBF6EC; border-radius:14px; padding:11px 16px; font-size:.86rem; color:#7A5A1E; margin:4px 0 14px; }
.md-warn b { color:#5C4313; }
.md-tile { background:#fff; border:1px solid #E8EBF0; border-radius:18px; padding:18px 20px; height:100%; }
.md-tl { display:flex; align-items:center; gap:6px; font-size:.8rem; font-weight:600; color:#475569; }
.md-tv { font:700 2rem/1.1 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.02em; margin:8px 0 6px; }
.md-ts { font-size:.82rem; color:#64748B; line-height:1.45; }
.md-card { background:#fff; border:1px solid #E8EBF0; border-radius:18px; padding:20px 22px; margin-bottom:16px;
  display:flex; flex-direction:column; height:calc(100% - 16px); box-sizing:border-box; }
.md-card .md-concl { margin-top:auto; }
.md-card .md-sub + .md-bar, .md-card .md-ch + .md-sub { margin-top:0; }
/* tarjetas de una misma fila, igual de altas */
[data-testid="stColumn"]:has(.md-card, .md-tile) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.md-card, .md-tile) [data-testid="stElementContainer"]:has(.md-card, .md-tile),
[data-testid="stColumn"]:has(.md-card, .md-tile) [data-testid="stMarkdown"]:has(.md-card, .md-tile),
[data-testid="stColumn"]:has(.md-card, .md-tile) [data-testid="stMarkdownContainer"]:has(.md-card, .md-tile) { height:100%; }
.md-tile { box-sizing:border-box; }
.md-ch { display:flex; flex-wrap:wrap; align-items:baseline; justify-content:space-between; gap:4px 10px; margin-bottom:10px; }
.md-ch .md-t { display:flex; align-items:center; gap:6px; margin:0; padding:0;
  font:650 1.02rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; }
.md-src { font-size:.72rem; color:#94A3B8; white-space:nowrap; }
.md-sub { font-size:.74rem; font-weight:600; color:#94A3B8; text-transform:uppercase; letter-spacing:.05em; margin-bottom:6px; }
.md-bar { display:grid; grid-template-columns:minmax(120px, 42%) 1fr 52px; gap:12px; align-items:center; padding:5px 0;
  font-size:.86rem; color:#475569; }
.md-bar i { display:block; height:8px; border-radius:999px; background:#F1F5F9; overflow:hidden; }
.md-bar i b { display:block; height:100%; border-radius:999px; background:#CBD5E1; }
.md-bar em { font-style:normal; font-variant-numeric:tabular-nums; text-align:right; font-weight:600; color:#475569; }
.md-bar.hl span, .md-bar.hl em { color:#0F172A; font-weight:650; }
.md-bar.hl i b { background:#A6322D; }
.md-concl { font-size:.86rem; color:#334155; line-height:1.5; padding-top:12px; border-top:1px solid #F1F5F9; }
.md-card .md-concl { margin-top:auto; } .md-card > .md-bar:last-of-type { margin-bottom:14px; }
.md-desc { font-size:.84rem; color:#64748B; line-height:1.45; margin:-4px 0 8px; }
.md-lead { font-size:.92rem; color:#475569; line-height:1.55; margin:4px 0 14px; }
.md-h { font:650 1rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; margin:22px 0 10px; }
.md-stats { display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; }
.md-stats b { display:block; font:700 1.35rem/1.1 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; }
.md-stats span { display:block; font-size:.8rem; font-weight:600; color:#475569; margin-top:4px; }
.md-stats small { display:block; font-size:.74rem; color:#94A3B8; line-height:1.35; margin-top:2px; }
.md-step { position:relative; }
.md-stn { width:26px; height:26px; border-radius:8px; background:#FBEFEE; color:#A6322D; font-weight:700; font-size:.82rem;
  display:flex; align-items:center; justify-content:center; margin-bottom:10px; }
.md-tag { margin-left:auto; font-size:.68rem; font-weight:600; color:#2F5D8A; background:#EEF3F8; border-radius:999px; padding:2px 8px; }
.md-step .md-tl { font-size:.95rem; color:#0F172A; margin-bottom:6px; }
.md-note { background:#F3F6FA; border-radius:14px; padding:13px 18px; font-size:.86rem; color:#475569; line-height:1.55; margin:16px 0 4px; }
.md-note b { color:#0F172A; }
.st-key-md_g1, .st-key-md_g2, .st-key-md_g3, .st-key-md_recal, .st-key-md_retrain { background:#fff; border:1px solid #E8EBF0;
  border-radius:18px; padding:20px 22px; }
/* selector de secciones con aspecto de pestañas */
.st-key-md_tab { border-bottom:1px solid #E2E8F0; margin:4px 0 18px; }
.st-key-md_tab [data-testid="stButtonGroup"] > div { gap:4px !important; }
.st-key-md_tab button { background:transparent !important; border:none !important; border-radius:0 !important;
  box-shadow:none !important; color:#64748B !important; padding:10px 12px 12px !important; margin-bottom:-1px;
  border-bottom:2px solid transparent !important; font-weight:500; }
.st-key-md_tab button:hover { color:#0F172A !important; }
.st-key-md_tab [data-testid="stBaseButton-segmented_controlActive"] { color:#0F172A !important;
  border-bottom-color:#A6322D !important; font-weight:600; }
.pl-closed { display:inline-block; font-size:.74rem; font-weight:600; color:#64748B; background:#F1F5F9;
  border-radius:999px; padding:3px 10px; white-space:nowrap; }
/* Pacientes: lista agrupada por lo que toca hacer */
.st-key-px_tools { margin:6px 0 18px; flex-wrap:nowrap !important; }
.st-key-px_tools > [data-testid="stElementContainer"] { width:auto !important; flex:0 0 auto; }
.st-key-px_tools > [data-testid="stElementContainer"]:has([data-testid="stTextInput"]) { flex:1 1 auto !important; }
.st-key-px_tools [data-testid="stTextInput"] > div, .st-key-px_tools [data-baseweb="input"] { height:42px; }
.st-key-px_tools [data-testid="stButtonGroup"] { margin:0; }
.st-key-px_tools [data-testid="stButtonGroup"] button { height:42px; }
.px-group { background:#fff; border:1px solid #E8EBF0; border-radius:18px; padding:16px 14px 6px; margin-bottom:16px; }
.px-gh { display:flex; align-items:center; gap:8px; padding:0 8px 10px; }
.px-gh b { font:650 1rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; }
.px-n { font-size:.76rem; font-weight:600; color:#64748B; background:#F1F5F9; border-radius:999px; padding:1px 8px; }
.px-gd { font-size:.82rem; color:#94A3B8; margin-left:6px; }
.px-dot0 { display:inline-block; width:9px; height:9px; border-radius:50%; border:2px solid #94A3B8; box-sizing:border-box; }
.px-row { display:grid; grid-template-columns:4px minmax(190px,2.2fr) 1fr 1.15fr 1.15fr .75fr .6fr .9fr 12px; gap:14px;
  align-items:center; padding:8px 8px; border-top:1px solid #F1F5F9; text-decoration:none !important; color:inherit; }
a.px-row:hover { background:#F8FAFC; border-radius:12px; }
a.px-row:hover .px-chev { color:#A6322D; transform:translateX(2px); }
.px-head { font-size:.68rem; font-weight:600; color:#94A3B8; text-transform:uppercase; letter-spacing:.05em;
  padding:6px 8px; border-top:none; }
.px-bar { width:4px; height:30px; border-radius:2px; }
.px-who { display:flex; flex-wrap:wrap; align-items:center; gap:2px 8px; min-width:0; }
.px-who b { font-weight:650; color:#0F172A; font-size:.92rem; }
.px-who small { flex-basis:100%; color:#64748B; font-size:.8rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.px-tag { font-size:.7rem; font-weight:600; color:#2F5D8A; background:#EEF3F8; border-radius:999px; padding:2px 8px;
  white-space:nowrap; }
.px-tag-warn { color:#A6322D; background:#FBEFEE; }
.px-v { font-variant-numeric:tabular-nums; color:#0F172A; font-weight:600; font-size:.88rem; white-space:nowrap; }
.px-s { color:#64748B; font-size:.82rem; white-space:nowrap; }
.px-d { color:#A6322D; font-size:.74rem; font-weight:600; margin-left:4px; }
.px-mb { display:inline-block; width:52px; height:6px; border-radius:3px; background:#EEF1F5; overflow:hidden;
  vertical-align:middle; margin-right:8px; }
.px-mb span { display:block; height:100%; border-radius:3px; }
.px-pct, .px-na { font-size:.8rem; color:#334155; font-variant-numeric:tabular-nums; }
.px-chev { color:#CBD5E1; font-size:1.1rem; transition:transform .15s ease; }
.px-muted .px-who b { color:#475569; }
.px-note { background:#F3F6FA; border-radius:14px; padding:12px 16px; font-size:.86rem; color:#475569; line-height:1.5;
  margin:-4px 0 16px; }
.px-note b { color:#0F172A; }
.px-empty { padding:18px 8px 22px; color:#94A3B8; font-size:.9rem; }
/* Ficha: acciones y bloque de la decisión */
.st-key-fi_actions { flex-wrap:nowrap !important; margin-bottom:8px; }
.st-key-fi_actions > [data-testid="stElementContainer"] { width:auto !important; }
.st-key-fi_actions button { height:42px; padding:0 16px; white-space:nowrap; }
.st-key-fi_dec { background:#fff; border:1px solid #E8EBF0; border-radius:20px; padding:24px 28px 20px; }
.st-key-fi_dec [data-testid="stColumn"]:last-child { border-left:1px solid #F1F5F9; padding-left:28px; }
.dc-k { font-size:.7rem; font-weight:700; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em; margin-bottom:8px; }
.dc-rec .pg-pill { font-size:.82rem; padding:5px 12px; }
.dc-msg { font:650 1.12rem/1.45 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; margin:10px 0 2px; }
.dc-why { list-style:none; padding:0; margin:0; }
.dc-why li { display:flex; gap:10px; align-items:flex-start; font-size:.88rem; color:#334155; line-height:1.45; padding:5px 0; }
.dc-why b { color:#0F172A; }
.dc-i { font-family:'Material Symbols Rounded'; font-size:18px; line-height:1.2; width:26px; height:26px; flex:none;
  display:inline-flex; align-items:center; justify-content:center; border-radius:8px; background:#F1F5F9; color:#64748B;
  font-weight:400; font-style:normal; }
.dc-resp, .dc-up { background:#FBEFEE; color:#A6322D; }
.dc-n { background:#FBEFEE; color:#A6322D; }
.dc-fvc { background:#EEF3F8; color:#2F5D8A; }
.dc-ref { color:#94A3B8; font-size:.8rem; }
.dc-d { color:#94A3B8; font-size:.8rem; }
.dc-next { margin-top:14px; padding-top:12px; border-top:1px solid #F1F5F9; font-size:.86rem; color:#475569; }
.dc-state { font:650 1.12rem/1.4 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; margin:2px 0 4px; }
.dc-none { color:#64748B; }
.dc-note { font-size:.86rem; color:#64748B; line-height:1.5; margin-bottom:12px; }
.dc-again { font-size:.84rem; color:#A6322D; background:#FBEFEE; border-radius:10px; padding:8px 12px; margin:6px 0 12px; }
.dc-ok { font-size:.84rem; color:#2F5D8A; background:#EEF3F8; border-radius:10px; padding:8px 12px; margin:6px 0 12px; }
[class*="st-key-fi_dec_"] [data-testid="stButtonGroup"] > div { display:flex; flex-wrap:wrap; gap:6px; }
[class*="st-key-fi_dec_"] [data-testid="stButtonGroup"] button { border-radius:999px !important; border:1px solid #E2E8F0 !important;
  font-size:.82rem; padding:4px 12px; min-height:34px; }
[class*="st-key-fi_dec_"] [data-testid="stBaseButton-segmented_controlActive"] { background:#A6322D !important;
  color:#fff !important; border-color:#A6322D !important; }
.st-key-fi_dec_form { background:#F8FAFC; border-radius:14px; padding:14px 16px; margin-top:8px; }
.st-key-fi_dec_form input { background:#fff; }
.dc-hist { list-style:none; padding:0; margin:0; }
.dc-hist li { font-size:.82rem; color:#475569; padding:4px 0; }
.dc-hist li span { display:inline-block; width:92px; color:#94A3B8; font-variant-numeric:tabular-nums; }
.dc-hist em { color:#94A3B8; }
.st-key-fi_outcome button { color:#64748B !important; font-size:.84rem; padding-left:0; border:none !important;
  background:transparent !important; box-shadow:none !important; margin-top:6px; }
.st-key-fi_outcome button:hover { color:#0F172A !important; }
/* Ficha: línea de tiempo de las visitas */
.tl-head { display:flex; align-items:baseline; gap:12px; margin:6px 0 2px; }
.tl-now { font-size:.8rem; color:#94A3B8; }
.st-key-fi_tl { margin-bottom:14px; }
.st-key-fi_tl [data-testid="stButtonGroup"] { width:100%; }
.st-key-fi_tl [data-testid="stElementContainer"] { width:100% !important; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div { display:flex !important; flex-wrap:nowrap !important; gap:0 !important;
  position:relative; width:100%; overflow-x:auto; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div::before { content:""; display:block; position:absolute; left:16px; right:16px;
  top:15px; height:2px; background:#E2E8F0; border-radius:1px; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div::after { display:none !important; }
.st-key-fi_tl button { flex:1 1 0; min-width:54px; position:relative; background:transparent !important; border:none !important;
  box-shadow:none !important; border-radius:10px !important; padding:34px 2px 6px !important; color:#94A3B8 !important;
  font-size:.76rem !important; white-space:nowrap; height:auto !important; min-height:0 !important;
  display:flex !important; align-items:flex-end; justify-content:center; }
.st-key-fi_tl button p { font-size:.76rem !important; }
.st-key-fi_tl button::before { content:""; position:absolute; top:9px; left:50%; transform:translateX(-50%); width:14px;
  height:14px; border-radius:50%; background:#CBD5E1; border:3px solid #F6F7F9; box-sizing:content-box;
  transition:transform .15s ease; }
.st-key-fi_tl button:hover { color:#0F172A !important; }
.st-key-fi_tl button:hover::before { transform:translateX(-50%) scale(1.15); }
.st-key-fi_tl [data-testid="stBaseButton-segmented_controlActive"] { color:#0F172A !important; font-weight:700; }
.st-key-fi_tl [data-testid="stBaseButton-segmented_controlActive"]::before { box-shadow:0 0 0 2px #0F172A; }
.st-key-fi_sec { border-bottom:1px solid #E2E8F0; margin:4px 0 18px; }
.st-key-fi_sec [data-testid="stButtonGroup"] > div { gap:4px !important; }
.st-key-fi_sec button { background:transparent !important; border:none !important; border-radius:0 !important;
  box-shadow:none !important; color:#64748B !important; padding:10px 12px 12px !important; margin-bottom:-1px;
  border-bottom:2px solid transparent !important; font-weight:500; }
.st-key-fi_sec button:hover { color:#0F172A !important; }
.st-key-fi_sec [data-testid="stBaseButton-segmented_controlActive"] { color:#0F172A !important;
  border-bottom-color:#A6322D !important; font-weight:600; }
.pl-closed { display:inline-block; font-size:.74rem; font-weight:600; color:#64748B; background:#F1F5F9;
  border-radius:999px; padding:3px 10px; white-space:nowrap; }
/* Pacientes: lista agrupada por lo que toca hacer */
.st-key-px_tools { margin:6px 0 18px; flex-wrap:nowrap !important; }
.st-key-px_tools > [data-testid="stElementContainer"] { width:auto !important; flex:0 0 auto; }
.st-key-px_tools > [data-testid="stElementContainer"]:has([data-testid="stTextInput"]) { flex:1 1 auto !important; }
.st-key-px_tools [data-testid="stTextInput"] > div, .st-key-px_tools [data-baseweb="input"] { height:42px; }
.st-key-px_tools [data-testid="stButtonGroup"] { margin:0; }
.st-key-px_tools [data-testid="stButtonGroup"] button { height:42px; }
.px-group { background:#fff; border:1px solid #E8EBF0; border-radius:18px; padding:16px 14px 6px; margin-bottom:16px; }
.px-gh { display:flex; align-items:center; gap:8px; padding:0 8px 10px; }
.px-gh b { font:650 1rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; }
.px-n { font-size:.76rem; font-weight:600; color:#64748B; background:#F1F5F9; border-radius:999px; padding:1px 8px; }
.px-gd { font-size:.82rem; color:#94A3B8; margin-left:6px; }
.px-dot0 { display:inline-block; width:9px; height:9px; border-radius:50%; border:2px solid #94A3B8; box-sizing:border-box; }
.px-row { display:grid; grid-template-columns:4px minmax(190px,2.2fr) 1fr 1.15fr 1.15fr .75fr .6fr .9fr 12px; gap:14px;
  align-items:center; padding:8px 8px; border-top:1px solid #F1F5F9; text-decoration:none !important; color:inherit; }
a.px-row:hover { background:#F8FAFC; border-radius:12px; }
a.px-row:hover .px-chev { color:#A6322D; transform:translateX(2px); }
.px-head { font-size:.68rem; font-weight:600; color:#94A3B8; text-transform:uppercase; letter-spacing:.05em;
  padding:6px 8px; border-top:none; }
.px-bar { width:4px; height:30px; border-radius:2px; }
.px-who { display:flex; flex-wrap:wrap; align-items:center; gap:2px 8px; min-width:0; }
.px-who b { font-weight:650; color:#0F172A; font-size:.92rem; }
.px-who small { flex-basis:100%; color:#64748B; font-size:.8rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.px-tag { font-size:.7rem; font-weight:600; color:#2F5D8A; background:#EEF3F8; border-radius:999px; padding:2px 8px;
  white-space:nowrap; }
.px-tag-warn { color:#A6322D; background:#FBEFEE; }
.px-v { font-variant-numeric:tabular-nums; color:#0F172A; font-weight:600; font-size:.88rem; white-space:nowrap; }
.px-s { color:#64748B; font-size:.82rem; white-space:nowrap; }
.px-d { color:#A6322D; font-size:.74rem; font-weight:600; margin-left:4px; }
.px-mb { display:inline-block; width:52px; height:6px; border-radius:3px; background:#EEF1F5; overflow:hidden;
  vertical-align:middle; margin-right:8px; }
.px-mb span { display:block; height:100%; border-radius:3px; }
.px-pct, .px-na { font-size:.8rem; color:#334155; font-variant-numeric:tabular-nums; }
.px-chev { color:#CBD5E1; font-size:1.1rem; transition:transform .15s ease; }
.px-muted .px-who b { color:#475569; }
.px-note { background:#F3F6FA; border-radius:14px; padding:12px 16px; font-size:.86rem; color:#475569; line-height:1.5;
  margin:-4px 0 16px; }
.px-note b { color:#0F172A; }
.px-empty { padding:18px 8px 22px; color:#94A3B8; font-size:.9rem; }
/* Ficha: acciones y bloque de la decisión */
.st-key-fi_actions { flex-wrap:nowrap !important; margin-bottom:8px; }
.st-key-fi_actions > [data-testid="stElementContainer"] { width:auto !important; }
.st-key-fi_actions button { height:42px; padding:0 16px; white-space:nowrap; }
.st-key-fi_dec { background:#fff; border:1px solid #E8EBF0; border-radius:20px; padding:24px 28px 20px; }
.st-key-fi_dec [data-testid="stColumn"]:last-child { border-left:1px solid #F1F5F9; padding-left:28px; }
.dc-k { font-size:.7rem; font-weight:700; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em; margin-bottom:8px; }
.dc-rec .pg-pill { font-size:.82rem; padding:5px 12px; }
.dc-msg { font:650 1.12rem/1.45 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; margin:10px 0 2px; }
.dc-why { list-style:none; padding:0; margin:0; }
.dc-why li { display:flex; gap:10px; align-items:flex-start; font-size:.88rem; color:#334155; line-height:1.45; padding:5px 0; }
.dc-why b { color:#0F172A; }
.dc-i { font-family:'Material Symbols Rounded'; font-size:18px; line-height:1.2; width:26px; height:26px; flex:none;
  display:inline-flex; align-items:center; justify-content:center; border-radius:8px; background:#F1F5F9; color:#64748B;
  font-weight:400; font-style:normal; }
.dc-resp, .dc-up { background:#FBEFEE; color:#A6322D; }
.dc-n { background:#FBEFEE; color:#A6322D; }
.dc-fvc { background:#EEF3F8; color:#2F5D8A; }
.dc-ref { color:#94A3B8; font-size:.8rem; }
.dc-d { color:#94A3B8; font-size:.8rem; }
.dc-next { margin-top:14px; padding-top:12px; border-top:1px solid #F1F5F9; font-size:.86rem; color:#475569; }
.dc-state { font:650 1.12rem/1.4 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; margin:2px 0 4px; }
.dc-none { color:#64748B; }
.dc-note { font-size:.86rem; color:#64748B; line-height:1.5; margin-bottom:12px; }
.dc-again { font-size:.84rem; color:#A6322D; background:#FBEFEE; border-radius:10px; padding:8px 12px; margin:6px 0 12px; }
.dc-ok { font-size:.84rem; color:#2F5D8A; background:#EEF3F8; border-radius:10px; padding:8px 12px; margin:6px 0 12px; }
[class*="st-key-fi_dec_"] [data-testid="stButtonGroup"] > div { display:flex; flex-wrap:wrap; gap:6px; }
[class*="st-key-fi_dec_"] [data-testid="stButtonGroup"] button { border-radius:999px !important; border:1px solid #E2E8F0 !important;
  font-size:.82rem; padding:4px 12px; min-height:34px; }
[class*="st-key-fi_dec_"] [data-testid="stBaseButton-segmented_controlActive"] { background:#A6322D !important;
  color:#fff !important; border-color:#A6322D !important; }
.st-key-fi_dec_form { background:#F8FAFC; border-radius:14px; padding:14px 16px; margin-top:8px; }
.st-key-fi_dec_form input { background:#fff; }
.dc-hist { list-style:none; padding:0; margin:0; }
.dc-hist li { font-size:.82rem; color:#475569; padding:4px 0; }
.dc-hist li span { display:inline-block; width:92px; color:#94A3B8; font-variant-numeric:tabular-nums; }
.dc-hist em { color:#94A3B8; }
.st-key-fi_outcome button { color:#64748B !important; font-size:.84rem; padding-left:0; border:none !important;
  background:transparent !important; box-shadow:none !important; margin-top:6px; }
.st-key-fi_outcome button:hover { color:#0F172A !important; }
/* Ficha: línea de tiempo de las visitas */
.tl-head { display:flex; align-items:baseline; gap:12px; margin:6px 0 2px; }
.tl-now { font-size:.8rem; color:#94A3B8; }
.st-key-fi_tl { margin-bottom:14px; }
.st-key-fi_tl [data-testid="stButtonGroup"] { width:100%; }
.st-key-fi_tl [data-testid="stElementContainer"] { width:100% !important; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div { display:flex !important; flex-wrap:nowrap !important; gap:0 !important;
  position:relative; width:100%; overflow-x:auto; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div::before { content:""; display:block; position:absolute; left:16px; right:16px;
  top:15px; height:2px; background:#E2E8F0; border-radius:1px; }
.st-key-fi_tl [data-testid="stButtonGroup"] > div::after { display:none !important; }
.st-key-fi_tl button { flex:1 1 0; min-width:54px; position:relative; background:transparent !important; border:none !important;
  box-shadow:none !important; border-radius:10px !important; padding:34px 2px 6px !important; color:#94A3B8 !important;
  font-size:.76rem !important; white-space:nowrap; height:auto !important; min-height:0 !important;
  display:flex !important; align-items:flex-end; justify-content:center; }
.st-key-fi_tl button p { font-size:.76rem !important; }
.st-key-fi_tl button::before { content:""; position:absolute; top:9px; left:50%; transform:translateX(-50%); width:14px;
  height:14px; border-radius:50%; background:#CBD5E1; border:3px solid #F6F7F9; box-sizing:content-box;
  transition:transform .15s ease; }
.st-key-fi_tl button:hover { color:#0F172A !important; }
.st-key-fi_tl button:hover::before { transform:translateX(-50%) scale(1.15); }
.st-key-fi_tl [data-testid="stBaseButton-segmented_controlActive"] { color:#0F172A !important; font-weight:700; }
.st-key-fi_tl [data-testid="stBaseButton-segmented_controlActive"]::before { box-shadow:0 0 0 2px #0F172A; }
/* Ventana segura (HTML) */
.ws { padding:4px 0 0; }
.ws-h { display:flex; align-items:baseline; flex-wrap:wrap; gap:2px 10px; margin-bottom:14px; }
.ws-h b { font:650 1.1rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; }
.ws-h span { font-size:.85rem; color:#64748B; }
.ws-tr { position:relative; height:10px; border-radius:99px; background:#EBD3D1; }
.ws-safe { position:absolute; left:0; top:0; bottom:0; border-radius:99px; background:#2F5D8A; }
.ws-dot { position:absolute; top:50%; width:16px; height:16px; margin:-8px 0 0 -8px; border-radius:50%; background:#fff;
  border:3px solid #2F5D8A; box-sizing:border-box; }
.ws-now { position:absolute; top:-5px; bottom:-5px; width:3px; margin-left:-1.5px; background:#0F172A; border-radius:2px; }
.ws-ax { display:flex; justify-content:space-between; align-items:center; gap:12px; margin-top:8px; font-size:.75rem;
  color:#94A3B8; }
.ws-lgs { display:flex; flex-wrap:wrap; justify-content:center; gap:4px 14px; }
.ws-lg { display:inline-flex; align-items:center; gap:5px; color:#64748B; }
.ws-lg i { width:12px; height:6px; border-radius:3px; display:inline-block; }
.ws-lg i.ws-lg-now { width:3px; height:12px; background:#0F172A; border-radius:2px; }
.ws-closed { display:flex; gap:12px; align-items:flex-start; background:#FBF3F2; border-radius:14px; padding:14px 16px; }
.ws-closed .ws-ic { font-family:'Material Symbols Rounded'; font-style:normal; color:#A6322D; font-size:22px; line-height:1.3; }
.ws-closed b { display:block; font:650 1.02rem/1.35 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; }
.ws-closed span { font-size:.85rem; color:#64748B; }
@media (max-width: 640px) { .ws-lgs { display:none; } }
/* Ficha: tira de cifras y tarjetas */
.fs-strip { display:grid; grid-template-columns:repeat(4, 1fr); background:#fff; border:1px solid #E8EBF0; border-radius:18px;
  margin:16px 0; }
.fs-strip > div { padding:14px 20px; border-left:1px solid #F1F5F9; min-width:0; }
.fs-strip > div:first-child { border-left:none; }
.fs-l { display:flex; align-items:center; gap:6px; font-size:.74rem; font-weight:600; color:#64748B; }
.fs-l i { width:8px; height:8px; border-radius:50%; display:inline-block; }
.fs-strip b { display:block; font:700 1.35rem/1.2 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; margin:4px 0 2px; }
.fs-strip small { display:block; font-size:.76rem; color:#94A3B8; line-height:1.35; }
.fs-in { margin:14px 0 2px; background:#F8FAFC; border-color:#F1F5F9; }
.fs-in > div { border-left-color:#E8EBF0; }
[class*="st-key-fc_"] { background:#fff; border:1px solid #E8EBF0; border-radius:18px; padding:18px 22px; }
.st-key-fc_window, .st-key-fc_similar { margin-top:4px; }
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > .st-key-fc_changes) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > .st-key-fc_quality) > [data-testid="stVerticalBlock"] { height:100%; }
[data-testid="stLayoutWrapper"]:has(> .st-key-fc_changes), [data-testid="stLayoutWrapper"]:has(> .st-key-fc_quality),
.st-key-fc_changes, .st-key-fc_quality { height:100%; }
.fc-h { display:flex; align-items:center; gap:8px; font:650 1rem/1.35 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A;
  letter-spacing:-.01em; margin-bottom:4px; }
.fc-sub { font-size:.82rem; color:#64748B; line-height:1.45; margin-bottom:6px; }
.fc-li { font-size:.84rem; color:#475569; line-height:1.45; padding:3px 0 3px 12px; position:relative; }
.fc-li::before { content:""; position:absolute; left:0; top:11px; width:4px; height:4px; border-radius:50%; background:#CBD5E1; }
.fc-text { font-size:.95rem; color:#0F172A; line-height:1.65; white-space:pre-line; background:#F8FAFC; border-radius:14px;
  padding:16px 18px; margin:10px 0; }
/* la «i» con su explicación */
.mi { position:relative; display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px;
  border-radius:50%; border:1px solid #CBD5E1; color:#94A3B8; font:italic 600 .62rem/1 Georgia,serif; cursor:help;
  flex:none; vertical-align:middle; }
.mi:hover, .mi:focus { border-color:#A6322D; color:#A6322D; outline:none; }
.mi-t { visibility:hidden; opacity:0; position:absolute; z-index:50; left:50%; bottom:calc(100% + 8px); transform:translateX(-50%);
  width:260px; background:#0F172A; color:#F8FAFC; font:400 .78rem/1.45 Inter,sans-serif; font-style:normal; text-transform:none;
  letter-spacing:0; border-radius:10px; padding:10px 12px; box-shadow:0 12px 30px -12px rgba(15,23,42,.5);
  transition:opacity .15s ease; pointer-events:none; text-align:left; }
.mi:hover .mi-t, .mi:focus .mi-t { visibility:visible; opacity:1; }
[data-testid="stMarkdownContainer"]:has(.mi) { overflow:visible !important; }

/* Nueva visita: el formulario (una columna centrada, tarjetas limpias, barra fija abajo) */
.st-key-nv_form { max-width:860px; width:100%; margin:0 auto; }
.st-key-nv_pac, .st-key-nv_datos, .st-key-nv_als { background:#fff; border:1px solid #E8EBF0; border-radius:18px;
  padding:22px 26px 24px; gap:.7rem; }
.nv-h { font:650 1.06rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; }
.nv-sub { font-size:.84rem; color:#64748B; margin:2px 0 8px; }
.st-key-nv_form [data-testid="stWidgetLabel"] p { font-size:.8rem; color:#475569; font-weight:500; }
/* opciones (sexo, inicio, riluzol, gastrostomía): ocupan su columna entera, misma altura que las casillas */
.st-key-np_sex, .st-key-np_site, .st-key-np_rilu, [class*="st-key-nv_gas_"] { width:100% !important; }
.st-key-nv_pac [data-testid="stButtonGroup"], .st-key-nv_datos [data-testid="stButtonGroup"],
.st-key-nv_pac [data-testid="stButtonGroup"] > div, .st-key-nv_datos [data-testid="stButtonGroup"] > div { width:100%; }
.st-key-nv_pac [data-testid="stButtonGroup"] > div, .st-key-nv_datos [data-testid="stButtonGroup"] > div {
  display:grid !important; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:0 !important; }
.st-key-nv_pac [data-testid="stButtonGroup"] > div::before, .st-key-nv_pac [data-testid="stButtonGroup"] > div::after,
.st-key-nv_datos [data-testid="stButtonGroup"] > div::before, .st-key-nv_datos [data-testid="stButtonGroup"] > div::after {
  display:none !important; }
.st-key-nv_pac [data-testid="stButtonGroup"] button, .st-key-nv_datos [data-testid="stButtonGroup"] button {
  width:100% !important; max-width:none !important; height:42px; min-height:42px; padding:0 8px; }
/* todas las casillas, 42 px */
.st-key-nv_pac [data-baseweb="input"], .st-key-nv_datos [data-baseweb="input"],
.st-key-nv_pac [data-testid="stNumberInputContainer"], .st-key-nv_datos [data-testid="stNumberInputContainer"] {
  height:42px; min-height:42px; box-sizing:border-box; }
.nv-d { font-size:.76rem; color:#A6322D; font-weight:600; margin-top:-6px; }
.st-key-nv_pac [data-baseweb="input"], .st-key-nv_datos [data-baseweb="input"] { background:#F5F7FA !important;
  border:1px solid #E6E9EF !important; border-radius:10px !important; min-height:42px; }
.st-key-nv_pac [data-baseweb="input"]:focus-within, .st-key-nv_datos [data-baseweb="input"]:focus-within {
  border-color:#D9A5A1 !important; background:#fff !important; }
.st-key-nv_pac [data-baseweb="input"] > div, .st-key-nv_datos [data-baseweb="input"] > div,
.st-key-nv_pac input, .st-key-nv_datos input { background:transparent !important; }
.st-key-nv_pac [data-testid="stNumberInputContainer"], .st-key-nv_datos [data-testid="stNumberInputContainer"] {
  background:#F5F7FA; border:1px solid #E6E9EF; border-radius:10px; }
.st-key-nv_pac [data-testid="stNumberInputContainer"] [data-baseweb="input"],
.st-key-nv_datos [data-testid="stNumberInputContainer"] [data-baseweb="input"] { border:none !important; background:transparent !important; }
.st-key-nv_pac [data-testid="stNumberInputContainer"] button, .st-key-nv_datos [data-testid="stNumberInputContainer"] button {
  background:transparent !important; }
.nv-h { margin-bottom:2px; }
.nv-banner { background:#F3F6FA; border-radius:16px; padding:14px 26px; font-size:.9rem; color:#475569; line-height:1.5;
  display:flex; flex-wrap:wrap; gap:8px 16px; align-items:center; justify-content:space-between; }
.nv-banner b { color:#0F172A; }
.nv-banner.nv-new { background:#FBEFEE; }
.nv-chips { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.nv-chip { font-size:.76rem; color:#475569; background:#fff; border-radius:999px; padding:3px 10px; }
/* ALSFRS-R: una pregunta por fila */
.nv-dom { font-size:.72rem; font-weight:700; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em; margin:14px 0 0; }
.st-key-nv_als [data-testid="stHorizontalBlock"] { border-top:1px solid #F1F5F9; padding-top:10px; }
.nv-item b { display:flex; align-items:baseline; gap:8px; font-size:.95rem; color:#0F172A; font-weight:600; }
.nv-item span { display:block; font-size:.84rem; color:#64748B; margin-top:2px; }
.nv-item span.nv-low { color:#A6322D; }
.nv-item em { font-style:normal; font-size:.74rem; color:#2F5D8A; background:#EEF3F8; border-radius:999px; padding:1px 8px; margin-left:8px; }
.st-key-nv_als [data-testid="stColumn"] [data-testid="stElementContainer"],
.st-key-nv_als [data-testid="stButtonGroup"] { width:100% !important; }
.st-key-nv_als [data-testid="stButtonGroup"] > div { justify-content:flex-end; }
.st-key-nv_als [data-testid="stButtonGroup"] > div::before, .st-key-nv_als [data-testid="stButtonGroup"] > div::after {
  display:none !important; }
.st-key-nv_als [data-testid="stButtonGroup"] > div { flex-wrap:nowrap !important; gap:6px; }
.st-key-nv_als [data-testid="stButtonGroup"] button { width:40px; min-width:40px; height:40px; min-height:40px; padding:0;
  border-radius:12px !important; border:1px solid #E2E8F0 !important; background:#fff; margin:0 !important; }
.st-key-nv_als [data-testid="stButtonGroup"] button p { font-size:.95rem; font-weight:600; color:#475569; }
.st-key-nv_als [data-testid="stButtonGroup"] button:hover { border-color:#CBD5E1 !important; background:#F8FAFC; }
.st-key-nv_als [data-testid="stBaseButton-segmented_controlActive"] { background:#A6322D !important; border-color:#A6322D !important; }
.st-key-nv_als [data-testid="stBaseButton-segmented_controlActive"] p { color:#fff !important; }
/* barra fija abajo: total y guardar */
.st-key-nv_bar { position:sticky; bottom:14px; z-index:30; background:rgba(255,255,255,.97); backdrop-filter:blur(8px);
  border:1px solid #E6E9EF; border-radius:18px; padding:12px 26px; margin-top:4px;
  box-shadow:0 18px 40px -20px rgba(15,23,42,.35); }
.nv-tot { display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; }
.nv-tot span { font-size:.72rem; font-weight:700; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em; }
.nv-tot b { font:700 1.6rem/1 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; }
.nv-tot small { color:#94A3B8; font-size:.9rem; }
.nv-tot em { font-style:normal; font-size:.84rem; color:#64748B; margin-left:6px; }
.nv-tot em b { font:600 .84rem Inter,sans-serif; }
.nv-tot em b.nv-down { color:#A6322D; }
.nv-tot em b.nv-up { color:#2F5D8A; }
.st-key-nv_save button { min-height:46px; border-radius:12px; }
.st-key-nv_save button p { font-weight:600; }
.nv-foot { color:#94A3B8; font-size:.8rem; text-align:center; margin:2px 0 10px; }
/* buscador de «¿Qué paciente viene?»: todo el ancho */
.st-key-nv_search { margin-top:8px; }
.st-key-nv_search [data-baseweb="input"] { min-height:46px; border-radius:12px; background:#fff; }
.st-key-nv_search input { font-size:.98rem; }

/* Nueva visita: las dos tarjetas para elegir (cada una es un enlace entero) */
.nv-choice { display:grid; grid-template-columns:repeat(2, minmax(0, 360px)); gap:20px; justify-content:center; margin:28px 0 8px; }
.nv-card { display:flex; flex-direction:column; gap:6px; background:#fff; border:1px solid #E6E9EF; border-radius:18px;
  padding:26px 26px 22px; text-decoration:none !important; color:inherit !important;
  box-shadow:0 1px 2px rgba(15,23,42,.04); transition:all .22s cubic-bezier(.2,.8,.2,1); }
.nv-card:hover { border-color:#E7C3C0; transform:translateY(-2px); box-shadow:0 16px 36px -20px rgba(166,50,45,.35); }
.nv-card .nv-ico { width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center;
  margin-bottom:10px; background:#EEF3F8; color:#2F5D8A; }
.nv-card.nv-card-new .nv-ico { background:#FBEFEE; color:#A6322D; }
.nv-card .nv-ico svg { width:22px; height:22px; }
.nv-card .nv-ct { font:650 1.12rem/1.3 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; }
.nv-card .nv-cs { font-size:.9rem; line-height:1.5; color:#64748B; }
.nv-card .nv-go { margin-top:12px; font-size:.86rem; font-weight:600; color:#A6322D; }
.nv-card .nv-go i { font-style:normal; display:inline-block; transition:transform .2s ease; }
.nv-card:hover .nv-go i { transform:translateX(3px); }
.nv-mode { display:inline-block; font-size:.76rem; font-weight:700; text-transform:uppercase; letter-spacing:.05em;
  color:#2F5D8A; background:#EEF3F8; border-radius:999px; padding:5px 12px; white-space:nowrap; }
.nv-mode.nv-mode-new { color:#A6322D; background:#FBEFEE; }
/* Flecha de volver: discreta, gris, se aviva al pasar el ratón */
.st-key-nv_back, .st-key-fi_back { margin:-8px 0 -12px; width:max-content !important; max-width:100%; }
.st-key-nv_back button, .st-key-fi_back button { width:max-content !important; white-space:nowrap; }
.st-key-nv_back button p, .st-key-fi_back button p { white-space:nowrap; }
.st-key-nv_back button, .st-key-fi_back button { color:#64748B !important; min-height:0 !important; padding:3px 10px 3px 6px !important;
  margin-left:-6px; border:none !important; background:transparent !important; box-shadow:none !important;
  border-radius:999px !important; gap:4px; transition:background .15s ease, color .15s ease; }
.st-key-nv_back button p, .st-key-fi_back button p { font-size:.84rem; font-weight:500; }
.st-key-nv_back button [data-testid="stIconMaterial"], .st-key-fi_back button [data-testid="stIconMaterial"] {
  font-size:17px !important; transition:transform .15s ease; }
.st-key-nv_back button:hover, .st-key-fi_back button:hover { color:#0F172A !important; background:#EEF1F5 !important; }
.st-key-nv_back button:hover [data-testid="stIconMaterial"], .st-key-fi_back button:hover [data-testid="stIconMaterial"] {
  transform:translateX(-2px); }
/* Nueva visita: elegir paciente */
.pk-h { font-size:.72rem; font-weight:700; color:#64748B; text-transform:uppercase; letter-spacing:.05em; margin:18px 0 8px; }
.pk-list { padding:4px 8px; }
.pk-row { display:grid; grid-template-columns:52px minmax(160px,1.6fr) minmax(170px,1.2fr) minmax(120px,.9fr) 14px; gap:12px;
  align-items:center; padding:11px 8px; border-bottom:1px solid #F1F5F9; text-decoration:none !important; color:inherit;
  border-radius:10px; transition:background .15s ease; }
.pk-row:last-child { border-bottom:none; }
.pk-row:hover { background:#F8FAFC; }
.pk-row .pg-pill { white-space:nowrap; font-size:.76rem; }
.pk-time { font-variant-numeric:tabular-nums; font-weight:600; color:#0F172A; font-size:.9rem; }
/* Ficha: tarjeta al volver de guardar una visita */
.vs-card { background:#fff; border:1px solid #E8EBF0; border-left:4px solid #2F5D8A; border-radius:12px;
  padding:14px 18px; margin:6px 0 14px; color:#334155; font-size:.9rem; }
.vs-h { font-weight:700; color:#0F172A; font-size:1rem; }
.vs-sub { color:#64748B; font-size:.82rem; margin:2px 0 6px; }
.vs-card ul { margin:4px 0 0 18px; padding:0; }
.vs-card li { margin:2px 0; }
.vs-card li.vs-w { color:#A6322D; }
</style>
"""


# ── Ficha: #21-#24 y próxima revisión ─────────────────────────────────
# Fabian añade estos campos en predict.py (contratos de docs/14). Mientras no
# existan, se calculan aquí versiones sencillas para que la pantalla funcione.

def r_first(pr: dict) -> tuple[bool, str]:
    """#21: «Si aparece uno de los dos, ¿cuál antes?». Oculto si el riesgo es bajo."""
    show = pr.get("show_r_first")
    if show is None:
        show = max(pr.get("p_n_12m", 0) or 0, pr.get("p_r_12m", 0) or 0) >= 0.20
    text = pr.get("r_first_text")
    if not text:
        p = pr.get("p_r_before_n", 0.5) or 0.5
        n = round(100 * p)
        text = (f"Probablemente la respiración ({n} de cada 100)" if p >= 0.5
                else f"Probablemente la deglución ({100 - n} de cada 100)")
    return bool(show), text


def _nearest(df, col, day):
    d = df[(df["day"] <= day) & df[col].notna()] if len(df) else df
    return None if d is None or d.empty else (float(d[col].iloc[-1]), float(d["day"].iloc[-1]))


def changes_fallback(frames: dict, idx: int) -> list[dict]:
    """#23 (versión sencilla): cambios clínicos frente a la visita anterior."""
    if idx == 0:
        return []
    a = frames["alsfrs"]
    cur, prev = a.iloc[idx], a.iloc[idx - 1]
    out = []
    for col, label, ev in [("q3", "Deglución (ítem 3)", "N"), ("bulbar", "Subescala bulbar", "N"),
                           ("resp", "Subescala respiratoria", "R"), ("total48", "ALSFRS-R", None)]:
        b, c = prev.get(col), cur.get(col)
        if b is not None and c is not None and b == b and c == c and c != b:
            out.append({"label": label, "before": float(b), "after": float(c),
                        "delta_text": f"{b:.0f} → {c:.0f} ({c - b:+.0f})", "event": ev,
                        "direction": "+" if c < b else "-"})
    for frame, col, label, ev, fmt in [(frames["fvc"], "fvc_pct", "FVC (% del teórico)", "R", "{:.0f}"),
                                       (frames["weight"], "weight_kg", "Peso (kg)", "N", "{:.1f}")]:
        now = _nearest(frame, col, cur["day"])
        bef = _nearest(frame, col, prev["day"])
        if now and bef and now[1] == cur["day"] and abs(now[0] - bef[0]) >= (1 if col == "fvc_pct" else 0.5):
            out.append({"label": label, "before": bef[0], "after": now[0],
                        "delta_text": f"{fmt.format(bef[0])} → {fmt.format(now[0])} "
                                      f"({float(fmt.format(now[0])) - float(fmt.format(bef[0])):+{fmt[2:-1]}})",
                        "event": ev, "direction": "+" if now[0] < bef[0] else "-"})
    order = {"Deglución (ítem 3)": 0, "FVC (% del teórico)": 1, "Peso (kg)": 2}
    return sorted(out, key=lambda x: order.get(x["label"], 9))[:4]


def quality_fallback(frames: dict, idx: int) -> dict:
    """#24 (versión sencilla): qué falta en esta visita y confianza."""
    day = frames["alsfrs"]["day"].iloc[idx]
    missing = []
    if _nearest(frames["fvc"], "fvc_pct", day) is None or _nearest(frames["fvc"], "fvc_pct", day)[1] != day:
        missing.append({"variable": "fvc", "text": "Sin FVC en esta visita: se usa la última disponible o un valor típico"})
    w = frames["weight"]
    if w.empty or w[w["day"] == day]["weight_kg"].isna().all():
        missing.append({"variable": "weight", "text": "Sin peso en esta visita"})
    conf = "alta" if not missing else ("media" if len(missing) == 1 else "baja")
    reasons = [m["text"] for m in missing] or ["Datos completos en esta visita"]
    return {"missing": missing, "confidence": conf, "reasons": reasons}


def next_review_weeks(light, window) -> int:
    """D8: ≤ 4 semanas si rojo o ventana ≤ 3 meses; 6-8 si amarillo; 12 si verde."""
    try:
        from pegasus import guidelines  # de Guillem, cuando exista
        return int(guidelines.next_review_weeks(light, window))
    except Exception:  # noqa: BLE001
        pass
    if light == "rojo" or (window is not None and window == window and window != 0 and window <= 3):
        return 4
    if light == "amarillo":
        return 6
    return 12


def change_rows(changes: list[dict], first: bool = True) -> str:
    if not changes:
        return ("<div class='pg-note'>Primera visita: aún no hay con qué comparar.</div>" if first else
                "<div class='pg-note'>Ningún cambio que mueva el pronóstico respecto a la visita anterior.</div>")
    rows = []
    for c in changes:
        worse = c.get("direction") == "+"
        col = "#A6322D" if worse else "#64748B"
        tag = "empeora" if worse else "mejora"
        rows.append(f'<div class="pg-factor"><span>{esc(c["label"])}</span>'
                    f'<span style="display:flex;gap:10px;align-items:center">'
                    f'<span style="font-variant-numeric:tabular-nums;color:#0F172A;font-weight:600">'
                    f'{esc(c["delta_text"])}</span>'
                    f'<span class="pg-factor-tag" style="background:{"#FBEFEE" if worse else "#F1F5F9"};color:{col}">'
                    f'{tag}</span></span></div>')
    return "".join(rows)


def quality_badge(q: dict) -> str:
    conf = q.get("confidence", "alta")
    fill = {"alta": 3, "media": 2, "baja": 1}.get(conf, 3)
    bars = "".join(f'<span style="width:6px;height:{8 + 4 * i}px;border-radius:2px;display:inline-block;'
                   f'background:{"#A6322D" if i < fill else "#E2E8F0"}"></span>' for i in range(3))
    return (f'<span style="display:inline-flex;align-items:flex-end;gap:3px;margin-right:8px">{bars}</span>'
            f'<span style="font-weight:600;color:#0F172A">Confianza {esc(conf)}</span>')


def factor_rich(f: dict, fallback_text: str) -> str:
    """#22: factor con su referencia («lo típico a los 24 meses: 11») y una barra de fuerza."""
    up = f.get("direction") == "+"
    ref = f.get("reference_text")
    strength = f.get("strength")
    sub = f'<div style="color:#94A3B8;font-size:.78rem;margin-top:2px">{esc(ref)}</div>' if ref else ""
    bar = ""
    if strength is not None:
        bar = (f'<div style="width:90px;height:6px;border-radius:3px;background:#EEF1F5;overflow:hidden">'
               f'<div style="width:{max(6, min(100, 100 * float(strength))):.0f}%;height:100%;'
               f'background:{"#A6322D" if up else "#94A3B8"}"></div></div>')
    tag = (f'<span class="pg-factor-tag" style="background:{"#FBEFEE" if up else "#F1F5F9"};'
           f'color:{"#A6322D" if up else "#64748B"}">{"↑ aumenta" if up else "↓ reduce"}</span>')
    return (f'<div class="pg-factor"><div><div>{esc(fallback_text)}</div>{sub}</div>'
            f'<div style="display:flex;gap:10px;align-items:center">{bar}{tag}</div></div>')


def months_between(d0, d1):
    try:
        import pandas as _pd
        return (_pd.to_datetime(d1) - _pd.to_datetime(d0)).days / 30.44
    except Exception:  # noqa: BLE001
        return None


def peg_risk_by_fvc(fvc) -> tuple[str, str, str]:
    """Riesgo del procedimiento según la FVC actual (algoritmo de nutrición de las guías AAN):
    > 50 % bajo · 30-50 % moderado (valoración de anestesia, endoscopista con experiencia) · < 30 % alto."""
    if fvc is None or fvc != fvc:
        return "—", "Sin FVC reciente", "#94A3B8"
    if fvc > 50:
        return "Bajo", "FVC > 50 %: buen momento para hacerla por endoscopia", "#CBD5E1"
    if fvc >= 30:
        return "Moderado", "FVC 30-50 %: valoración de anestesia y endoscopista con experiencia", "#D99894"
    return "Alto", "FVC < 30 %: considerar soporte respiratorio durante el procedimiento o la vía radiológica", "#A6322D"


def fvc_risk_card(fvc) -> str:
    level, text, color = peg_risk_by_fvc(fvc)
    scale = "".join(
        f'<div style="flex:1;height:8px;border-radius:4px;background:{c if lv == level else "#EEF1F5"}"></div>'
        for lv, c in [("Bajo", "#CBD5E1"), ("Moderado", "#D99894"), ("Alto", "#A6322D")])
    val = "—" if fvc is None or fvc != fvc else f"{fvc:.0f} %"
    return (f'<div class="pg-kpi-value" style="font-size:1.8rem">{esc(level)}</div>'
            f'<div class="pg-kpi-sub" style="margin-bottom:10px">FVC actual {esc(val)}</div>'
            f'<div style="display:flex;gap:4px;margin-bottom:10px">{scale}</div>'
            f'<div class="pg-note">{esc(text)}</div>')


# ── Página «Modelo»: tarjetas, barras de comparación y la «i» con su explicación ──
def info_tip(text: str) -> str:
    """Una «i» pequeña: al pasar el ratón (o tocarla) explica el dato en una frase."""
    return f'<span class="mi" tabindex="0">i<span class="mi-t">{esc(text)}</span></span>'


def md_tile(label: str, value: str, sub: str | None, tip: str | None) -> str:
    return (f'<div class="md-tile"><div class="md-tl">{esc(label)}{info_tip(tip) if tip else ""}</div>'
            f'<div class="md-tv">{esc(value)}</div>' + (f'<div class="md-ts">{esc(sub)}</div>' if sub else "") + "</div>")


def md_bars(rows, lo=0.5, hi=1.0, fmt="{:.2f}", label_w=None) -> str:
    """Barras horizontales: (nombre, valor, destacado). La escala va de lo a hi."""
    out = []
    for name, val, hl in rows:
        w = max(0.0, min(1.0, (val - lo) / (hi - lo))) * 100
        txt = fmt.format(val).replace(".", ",") if "%" not in fmt else fmt.format(val).replace(".", ",").replace("%", " %")
        style = f' style="grid-template-columns:{label_w}px 1fr 52px"' if label_w else ""
        out.append(f'<div class="md-bar{" hl" if hl else ""}"{style}><span>{esc(name)}</span>'
                   f'<i><b style="width:{w:.1f}%"></b></i><em>{txt}</em></div>')
    return "".join(out)


def md_card(title: str, body: str, tip: str | None = None, concl: str | None = None, src: str | None = None) -> str:
    return (f'<div class="md-card"><div class="md-ch"><div class="md-t">{esc(title)}{info_tip(tip) if tip else ""}</div>'
            + (f'<span class="md-src">{esc(src)}</span>' if src else "") + f'</div>{body}'
            + (f'<div class="md-concl">{concl}</div>' if concl else "") + "</div>")


def md_card_head(title: str, sub: str) -> str:
    return f'<div class="md-ch"><div class="md-t">{esc(title)}</div></div><div class="md-desc">{esc(sub)}</div>'


def md_thr(color: str, title: str, value: str, sub: str) -> str:
    return (f'<div class="md-tile md-thr"><div class="md-tl">'
            f'<span class="pg-dot" style="background:{color}"></span>{esc(title)}</div>'
            f'<div class="md-tv">{esc(value)}</div><div class="md-ts">{esc(sub)}</div></div>')


def md_stats(title: str, items) -> str:
    cells = "".join(f'<div><b>{esc(v)}</b><span>{esc(k)}</span><small>{esc(s)}</small></div>' for k, v, s in items)
    return f'<div class="md-card"><div class="md-ch"><div class="md-t">{esc(title)}</div></div><div class="md-stats">{cells}</div></div>'


def md_step(n: str, title: str, tag: str, text: str) -> str:
    return (f'<div class="md-tile md-step"><div class="md-stn">{esc(n)}</div><div class="md-tl">{esc(title)}'
            f'<span class="md-tag">{esc(tag)}</span></div><div class="md-ts">{esc(text)}</div></div>')
