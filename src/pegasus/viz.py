"""
Gráficos (plotly) reutilizables por notebooks y por la app.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import config

C_N = "#A6322D"      # comer / nutrición (rojo IDIBELL)
C_R = "#2F5D8A"      # respirar (azul profundo)
C_OK = "#16a34a"
LIGHT = {"verde": "#16a34a", "amarillo": "#eab308", "rojo": "#dc2626"}


def plot_trajectory(visits: pd.DataFrame, fvc: pd.DataFrame, weight: pd.DataFrame,
                    events: dict | None = None, x: str = "months") -> go.Figure:
    """Línea temporal de un paciente: subescalas de la ALSFRS-R, FVC % y peso,
    con los umbrales clínicos (FVC 50 %, ítem 3 = 1) y los eventos marcados.

    `visits` necesita columnas x, bulbar, fine, gross, resp (o r1/r2), q3;
    `fvc`: x, fvc_pct; `weight`: x, weight_kg; `events`: {"N": x, "R": x, "D": x}.
    """
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                        subplot_titles=("ALSFRS-R por dominios (0–12)", "FVC (% del teórico)", "Peso (kg)"),
                        row_heights=[0.45, 0.3, 0.25])
    doms = [("bulbar", "Bulbar", C_N), ("resp", "Respiratorio", C_R),
            ("fine", "Motor fino", "#9ca3af"), ("gross", "Motor grueso", "#6b7280")]
    for col, name, color in doms:
        if col in visits and visits[col].notna().any():
            fig.add_trace(go.Scatter(x=visits[x], y=visits[col], name=name, mode="lines+markers",
                                     line=dict(color=color, width=3 if col in ("bulbar", "resp") else 1.5)),
                          row=1, col=1)
    if "q3" in visits:
        fig.add_trace(go.Scatter(x=visits[x], y=visits["q3"], name="Deglución (ítem 3, 0–4)",
                                 mode="lines+markers", line=dict(color=C_N, dash="dot")), row=1, col=1)
        fig.add_hline(y=1, line=dict(color=C_N, dash="dash", width=1), row=1, col=1,
                      annotation_text="ítem 3 = 1 (sonda)", annotation_position="bottom left")
    if len(fvc):
        fig.add_trace(go.Scatter(x=fvc[x], y=fvc["fvc_pct"], name="FVC %", mode="lines+markers",
                                 line=dict(color=C_R)), row=2, col=1)
        fig.add_hline(y=config.R_FVC_PCT_MAX, line=dict(color=C_R, dash="dash", width=1), row=2, col=1,
                      annotation_text="FVC 50 %", annotation_position="bottom left")
    if len(weight) and weight["weight_kg"].notna().any():
        fig.add_trace(go.Scatter(x=weight[x], y=weight["weight_kg"], name="Peso", mode="lines+markers",
                                 line=dict(color="#7c3aed")), row=3, col=1)
    names = {"N": ("Sonda / gastrostomía", C_N), "R": ("VNI", C_R), "D": ("Fallecimiento", "#111827")}
    for k, xv in (events or {}).items():
        if xv is not None and not pd.isna(xv):
            fig.add_vline(x=xv, line=dict(color=names[k][1], width=2, dash="dot"),
                          annotation_text=names[k][0], annotation_position="top")
    fig.update_layout(height=680, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.12))
    fig.update_xaxes(title_text="Meses desde la primera visita" if x == "months" else x, row=3, col=1)
    return fig


def plot_risk_curves(months: np.ndarray, cif_n: np.ndarray, cif_r: np.ndarray,
                     cif_n_prev: np.ndarray | None = None, cif_r_prev: np.ndarray | None = None,
                     has_n: bool = False, has_r: bool = False) -> go.Figure:
    """Probabilidad acumulada de necesitar sonda (N) y VNI (R) en los próximos 12 meses.
    Si se pasan las curvas de la visita anterior, se dibujan en gris para ver el cambio.
    Un evento que ya ha llegado (ya con sonda / ya usa VNI) no se dibuja: su curva no tendría sentido."""
    if has_n:
        cif_n = cif_n_prev = None
    if has_r:
        cif_r = cif_r_prev = None
    fig = go.Figure()
    if cif_n_prev is not None:
        fig.add_trace(go.Scatter(x=months, y=100 * cif_n_prev, name="Sonda (visita anterior)",
                                 line=dict(color=C_N, dash="dot", width=1), opacity=0.5))
    if cif_r_prev is not None:
        fig.add_trace(go.Scatter(x=months, y=100 * cif_r_prev, name="VNI (visita anterior)",
                                 line=dict(color=C_R, dash="dot", width=1), opacity=0.5))
    if cif_n is not None:
        fig.add_trace(go.Scatter(x=months, y=100 * cif_n, name="Necesitar sonda (gastrostomía)",
                                 line=dict(color=C_N, width=4)))
    if cif_r is not None:
        fig.add_trace(go.Scatter(x=months, y=100 * cif_r, name="Cumplir criterios de VNI",
                                 line=dict(color=C_R, width=4)))
    for h in config.HORIZONS_MONTHS:
        fig.add_vline(x=h, line=dict(color="#e5e7eb", width=1))
    fig.update_layout(height=360, yaxis=dict(title="Probabilidad (%)", range=[0, 100]),
                      xaxis=dict(title="Meses desde la visita", range=[0, 12]),
                      margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25))
    return fig


def plot_safe_window(months_left: float | None, traffic_light: str, has_niv: bool = False) -> go.Figure:
    """La "ventana segura": cuántos meses quedan, según el modelo, antes de que la
    respiración haga la gastrostomía más arriesgada. Si ya usa VNI, la ventana está cerrada."""
    if has_niv:
        fig = go.Figure(go.Bar(x=[12], y=[""], orientation="h", marker_color="#f3f4f6", showlegend=False,
                               text=["Ventana cerrada: ya usa VNI"], textposition="inside",
                               insidetextanchor="start", textfont=dict(color="#111827", size=16), hoverinfo="skip"))
        fig.update_layout(height=90, margin=dict(l=10, r=10, t=10, b=25),
                          xaxis=dict(range=[0, 12], dtick=3), yaxis=dict(visible=False))
        return fig
    m = 12.0 if months_left is None else float(months_left)
    color = LIGHT.get(traffic_light, C_OK)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[12], y=[""], orientation="h", marker_color="#f3f4f6", hoverinfo="skip",
                         showlegend=False))
    fig.add_trace(go.Bar(x=[m], y=[""], orientation="h", marker_color=color, showlegend=False,
                         text=[f"{'> 12' if months_left is None else f'≈ {m:.0f}'} meses"],
                         textposition="inside", insidetextanchor="start",
                         textfont=dict(color="white", size=18)))
    fig.update_layout(barmode="overlay", height=90, margin=dict(l=10, r=10, t=10, b=25),
                      xaxis=dict(range=[0, 12], dtick=3, title=None), yaxis=dict(visible=False))
    return fig


def plot_calibration(tab: pd.DataFrame, title: str = "") -> go.Figure:
    """Gráfico de calibración: predicho vs. observado (Aalen-Johansen) por grupos de riesgo."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 100], y=[0, 100], mode="lines", name="Calibración perfecta",
                             line=dict(color="#9ca3af", dash="dash")))
    fig.add_trace(go.Scatter(x=100 * tab["predicho"], y=100 * tab["observado"], mode="lines+markers",
                             name="Modelo", marker=dict(size=9, color=C_N)))
    top = max(5.0, float(100 * max(tab["predicho"].max(), tab["observado"].max())) * 1.1)
    fig.update_layout(title=title, height=380, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.3),
                      xaxis=dict(title="Riesgo predicho (%)", range=[0, top]),
                      yaxis=dict(title="Riesgo observado (%)", range=[0, top]))
    return fig


def plot_decision_curve(dc: pd.DataFrame, title: str = "") -> go.Figure:
    """Curva de decisión: beneficio neto del modelo vs. intervenir a todos / a nadie."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=100 * dc["umbral"], y=dc["modelo"], name="Usar Atempo",
                             line=dict(color=C_N, width=3)))
    fig.add_trace(go.Scatter(x=100 * dc["umbral"], y=dc["todos"], name="Intervenir a todos",
                             line=dict(color="#6b7280", dash="dash")))
    fig.add_trace(go.Scatter(x=100 * dc["umbral"], y=dc["ninguno"], name="A nadie",
                             line=dict(color="#111827", dash="dot")))
    lo = min(-0.02, float(dc[["modelo"]].min().min()) - 0.01)
    fig.update_layout(title=title, height=380, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.3),
                      xaxis=dict(title="Umbral de riesgo (%)"),
                      yaxis=dict(title="Beneficio neto", range=[lo, float(dc["modelo"].max()) * 1.2 + 0.01]))
    return fig


def plot_forest(summary: pd.DataFrame, event: str) -> go.Figure:
    """Hazard ratios por 1 desviación estándar con IC 95 % (variables elegidas por LASSO)."""
    s = summary[summary["evento"] == event].copy()
    s = s.sort_values("HR_por_DE")
    sd_scale = np.log(s["HR_por_DE"]) / np.log(s["HR"]).replace(0, np.nan)
    lo = np.exp(np.log(s["HR_IC95_inf"]) * sd_scale)
    hi = np.exp(np.log(s["HR_IC95_sup"]) * sd_scale)
    color = C_N if event == "N" else C_R
    fig = go.Figure(go.Scatter(
        x=s["HR_por_DE"], y=s["descripcion"], mode="markers", marker=dict(size=11, color=color),
        error_x=dict(type="data", symmetric=False, array=hi - s["HR_por_DE"], arrayminus=s["HR_por_DE"] - lo),
        hovertemplate="%{y}: HR %{x:.2f}<extra></extra>"))
    fig.add_vline(x=1, line=dict(color="#9ca3af", dash="dash"))
    fig.update_layout(height=80 + 38 * len(s), margin=dict(l=10, r=10, t=10, b=10),
                      xaxis=dict(type="log", title="Hazard ratio por 1 desviación estándar (escala log)"))
    return fig
