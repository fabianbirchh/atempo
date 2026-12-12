"""Doble llave (#20): los criterios de las guías se calculan con la visita y se cruzan con el modelo."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import config, guidelines  # noqa: E402


def _crit(g, key):
    return next(c for c in g["criteria"] if c["key"] == key)


def test_cuatro_casillas_con_sus_umbrales():
    g = guidelines.check({"q3": 2, "weight_loss_pct": 12.0, "bmi": 18.0, "fvc_last": 62.0})
    assert [c["key"] for c in g["criteria"]] == ["dysphagia", "weight_loss", "bmi", "fvc_safe"]
    assert all(c["met"] is True for c in g["criteria"])
    assert g["indicated"] and g["safe_now"]
    assert all(c["source"] for c in g["criteria"])          # cada umbral cita su fuente


def test_limites_exactos():
    g = guidelines.check({"q3": config.GUIDE_DYSPHAGIA_Q3_MAX + 1, "weight_loss_pct": config.GUIDE_WEIGHT_LOSS_PCT,
                          "bmi": config.GUIDE_BMI_MIN, "fvc_last": config.GUIDE_FVC_SAFE})
    assert _crit(g, "dysphagia")["met"] is False
    assert _crit(g, "weight_loss")["met"] is True             # ≥ 10 %
    assert _crit(g, "bmi")["met"] is False                    # < 18,5
    assert _crit(g, "fvc_safe")["met"] is False               # > 50 %: con 50 ya no


def test_sin_datos_no_se_inventa_nada():
    g = guidelines.check({"q3": float("nan"), "weight_loss_pct": None, "bmi": math.nan})
    assert all(c["met"] is None for c in g["criteria"])
    assert not g["indicated"] and g["safe_now"] is None


def test_frase_cruza_guias_y_modelo():
    sin_guias = {"q3": 4, "weight_loss_pct": 2.0, "bmi": 24.0, "fvc_last": 70.0}
    g = guidelines.check(sin_guias, {"traffic_light": "amarillo", "p_n_6m": 0.14, "safe_window_months": 5})
    assert g["summary"].startswith("Las guías aún no lo indican, pero el modelo lo anticipa")
    assert "14 %" in g["summary"] and "5 meses" in g["summary"]
    assert guidelines.check(sin_guias, {"traffic_light": "verde", "p_n_6m": 0.03})["summary"].startswith("Ni las guías")
    con = guidelines.check({**sin_guias, "q3": 2, "fvc_last": 45.0}, {"traffic_light": "rojo", "p_n_6m": 0.4})
    assert con["summary"].startswith("Las guías y el modelo coinciden") and "FVC ≤ 50 %" in con["summary"]
    assert guidelines.check({**sin_guias, "q3": 2}, {"traffic_light": "verde"})["summary"].startswith("Las guías ya lo indican")
