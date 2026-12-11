"""
Capa visual de PEGasus: estilos, componentes HTML y tema de las gráficas.

Solo presentación: no calcula nada clínico. Todo lo que se muestra sale de
predict.py / explain.py tal cual.
"""
from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

# Paleta
INK = "#0F172A"
MUTED = "#64748B"
LINE = "#E8EBF0"
ACCENT = "#4F46E5"
C_N = "#D97706"   # nutrición (ámbar), igual que viz.py
C_R = "#2563EB"   # respiración (azul), igual que viz.py
LIGHT_COLOR = {"rojo": "#E5484D", "amarillo": "#F5A524", "verde": "#30A46C", "gris": "#94A3B8", None: "#CBD5E1"}
LIGHT_SOFT = {"rojo": "#FEF2F2", "amarillo": "#FFF8EB", "verde": "#EFFAF3", "gris": "#F1F5F9", None: "#F8FAFC"}
LIGHT_LABEL = {"rojo": "Plantear gastrostomía", "amarillo": "Vigilar de cerca",
               "verde": "Seguimiento habitual", "gris": "Ya con sonda", None: "Sin pronóstico"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
.stApp { background: #F6F7F9; }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1280px; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { visibility: hidden; height: 0; }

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
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #EEF2FF; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #4F46E5; font-weight: 600; }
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
.stTabs [data-baseweb="tab-highlight"] { background: #4F46E5; height: 2px; }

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
.pg-kpi-value { font-size: 2.1rem; font-weight: 800; letter-spacing: -0.03em; color: #0F172A; margin-top: 6px; line-height: 1; }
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
.pg-logo { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%); color: white; font-weight: 800; font-size: 1.05rem;
  box-shadow: 0 6px 16px rgba(79,70,229,.35); }
.pg-brand-name { font-weight: 800; font-size: 1.15rem; letter-spacing: -0.02em; color: #0F172A; line-height: 1.1; }
.pg-brand-sub { color: #94A3B8; font-size: .72rem; font-weight: 500; }
.pg-side-card { background: #F8FAFC; border: 1px solid #E8EBF0; border-radius: 12px; padding: 12px 14px; font-size: .78rem; color: #475569; line-height: 1.5; }
.pg-note { color: #94A3B8; font-size: .78rem; line-height: 1.5; }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def dot(light, size: int = 9) -> str:
    c = LIGHT_COLOR.get(light, LIGHT_COLOR[None])
    return f'<span class="pg-dot" style="background:{c};width:{size}px;height:{size}px;box-shadow:0 0 0 3px {c}22"></span>'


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
        tag = '<span class="pg-factor-tag" style="background:#FEF2F2;color:#E5484D">↑ aumenta el riesgo</span>'
    else:
        tag = '<span class="pg-factor-tag" style="background:#EFFAF3;color:#30A46C">↓ reduce el riesgo</span>'
    return f'<div class="pg-factor"><span>{esc(text)}</span>{tag}</div>'


def brand() -> None:
    st.sidebar.markdown(
        '<div class="pg-brand"><div class="pg-logo">P</div><div>'
        '<div class="pg-brand-name">PEGasus</div>'
        '<div class="pg-brand-sub">Gastrostomía a tiempo en la ELA</div></div></div>',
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


def window_bar(months_left, light, has_niv: bool = False) -> go.Figure:
    """Ventana segura como línea de tiempo de 12 meses: hoy → punto donde se cierra."""
    fig = go.Figure()
    c = LIGHT_COLOR.get(light, LIGHT_COLOR["verde"])
    fig.add_shape(type="line", x0=0, x1=12, y0=0, y1=0, line=dict(color="#E8EBF0", width=14), layer="below")
    if has_niv:
        fig.add_annotation(x=6, y=0, text="Ventana cerrada · ya usa VNI", showarrow=False,
                           font=dict(size=13, color=MUTED))
    else:
        m = 12.0 if months_left is None or months_left != months_left else min(float(months_left), 12.0)
        fig.add_shape(type="line", x0=0, x1=m, y0=0, y1=0, line=dict(color=c, width=14))
        label = "> 12 meses" if months_left is None or months_left != months_left else f"≈ {m:.0f} meses"
        fig.add_trace(go.Scatter(x=[m], y=[0], mode="markers", marker=dict(size=22, color="white",
                                 line=dict(color=c, width=4)), hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=m, y=0, yshift=26, text=f"<b>{label}</b>", showarrow=False,
                           font=dict(size=14, color=INK))
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers", marker=dict(size=12, color=INK),
                             hoverinfo="skip", showlegend=False))
    fig.add_annotation(x=0, y=0, yshift=-24, text="Hoy", showarrow=False, font=dict(size=11, color=MUTED))
    fig.update_layout(height=110, margin=dict(l=12, r=12, t=30, b=20), showlegend=False,
                      xaxis=dict(range=[-0.4, 12.4], tickvals=[3, 6, 9, 12], ticktext=["3 m", "6 m", "9 m", "12 m"],
                                 showgrid=False, zeroline=False, showline=False, tickfont=dict(color=MUTED, size=11)),
                      yaxis=dict(visible=False, range=[-1, 1]))
    return style_fig(fig)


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
        f'<div style="background:linear-gradient(180deg,#FFFFFF 0%,#FBFAFF 100%);border:1px solid #E8EBF0;'
        f'border-radius:24px;padding:30px 32px;box-shadow:0 8px 30px rgba(15,23,42,.06)">'
        f'<div style="display:flex;align-items:center;gap:10px">{dot(light, 12)}'
        f'<span style="color:{c};font-weight:600;font-size:.85rem">{esc(LIGHT_LABEL.get(light, ""))}</span></div>'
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
            f'background:{"#EEF2FF" if on else "#F8FAFC"};border:1px solid {"#C7D2FE" if on else "#EEF1F5"}">'
            f'<div style="font-weight:{700 if on else 500};color:{"#4F46E5" if on else "#94A3B8"};font-size:.98rem">'
            f'{esc(name)}</div></div>')
    st.markdown(f'<div style="display:flex;gap:10px">{"".join(cells)}</div>', unsafe_allow_html=True)


def questions(lang: str = "es") -> str:
    return "".join(
        f'<div class="pg-factor"><span>{esc(q)}</span></div>' for q in PATIENT_QUESTIONS[lang])


# ── Bienvenida ────────────────────────────────────────────────────────
def welcome_hero() -> None:
    st.markdown(
        '<div style="padding:56px 8px 24px 8px;max-width:860px">'
        '<div style="display:inline-flex;align-items:center;gap:8px;background:#EEF2FF;color:#4F46E5;'
        'padding:6px 12px;border-radius:999px;font-size:.8rem;font-weight:600">'
        'bitsxLaMarató 2026 · Reto IDIBELL</div>'
        '<div style="font-size:3.3rem;font-weight:800;letter-spacing:-0.045em;line-height:1.05;color:#0F172A;'
        'margin:20px 0 18px">Llegar a tiempo a la<br><span style="background:linear-gradient(90deg,#4F46E5,#7C3AED);'
        '-webkit-background-clip:text;-webkit-text-fill-color:transparent">gastrostomía en la ELA</span></div>'
        '<div style="font-size:1.2rem;line-height:1.6;color:#475569;max-width:720px">'
        'En la ELA empeoran a la vez la capacidad de tragar y la de respirar. La gastrostomía es más segura '
        'antes de que la respiración se debilite. PEGasus estima, en cada visita, qué llegará antes y '
        'cuánto margen queda.</div></div>', unsafe_allow_html=True)


def feature(icon: str, title: str, text: str) -> str:
    return (f'<div class="pg-card"><div style="width:40px;height:40px;border-radius:12px;background:#EEF2FF;'
            f'color:#4F46E5;display:flex;align-items:center;justify-content:center;font-size:1.2rem;'
            f'font-weight:700">{esc(icon)}</div>'
            f'<div style="font-weight:700;font-size:1.05rem;color:#0F172A;margin:14px 0 6px">{esc(title)}</div>'
            f'<div style="color:#64748B;font-size:.92rem;line-height:1.55">{esc(text)}</div></div>')
