"""
Gráficos (plotly) reutilizables por notebooks y por la app.
"""


def plot_trajectory(patient_visits, patient_fvc, patient_weight, events_row):
    """Línea temporal de un paciente: ALSFRS-R por dominios, FVC %, peso,
    umbrales (FVC 50 %, ítem 3 = 1) y eventos marcados."""
    raise NotImplementedError


def plot_risk_curves(cif_n, cif_r, months):
    """Curvas de incidencia acumulada de N y R con banda de incertidumbre."""
    raise NotImplementedError


def plot_safe_window(months_left: float, p_r_before_n: float):
    """La "ventana segura": barra de meses que quedan para una PEG segura."""
    raise NotImplementedError
