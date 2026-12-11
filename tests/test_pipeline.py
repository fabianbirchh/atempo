"""
Tests del pipeline con datos sintéticos: sin fugas de información, probabilidades
válidas, app (BD → pronóstico) y barreras del narrador.

    pytest -q
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import config, db, events, explain, features, load, models, narrator, predict  # noqa: E402

SYN = config.ROOT / "data" / "synthetic"


@pytest.fixture(scope="module")
def data():
    d = load.load_all(SYN)
    keep = d["patients"]["subject_id"].head(400)
    return {k: v[v["subject_id"].isin(keep)].reset_index(drop=True) for k, v in d.items()}


@pytest.fixture(scope="module")
def lm(data):
    ev = events.build_event_table(data["alsfrs"], data["fvc"], data["patients"], data["weight"])
    return features.build_landmark_dataset(data["alsfrs"], data["fvc"], data["weight"], data["patients"], ev)


@pytest.fixture(scope="module")
def fitted(lm):
    return models.CauseSpecificCox().fit(lm)


def test_no_future_leakage(data):
    """Las variables de la visita k no cambian si se añaden visitas posteriores."""
    sid = data["alsfrs"]["subject_id"].value_counts().index[0]
    a = data["alsfrs"][data["alsfrs"]["subject_id"] == sid]
    f = data["fvc"][data["fvc"]["subject_id"] == sid]
    w = data["weight"][data["weight"]["subject_id"] == sid]
    p = data["patients"].set_index("subject_id").loc[sid].to_dict() | {"subject_id": sid}
    full = features.patient_features(a, f, w, p)
    t = a["day"].iloc[2]
    cut = features.patient_features(a[a["day"] <= t], f[f["day"] <= t], w[w["day"] <= t], p)
    pd.testing.assert_frame_equal(full.iloc[:3][features.FEATURES].reset_index(drop=True),
                                  cut[features.FEATURES].reset_index(drop=True))


def test_split_is_by_patient(lm):
    train, test = features.patient_split(lm)
    assert not set(train["subject_id"]) & set(test["subject_id"])


def test_event_items_are_not_predictors():
    """Fuga por definición: el ítem 5b (define N) y el 12 (define R) no son candidatos."""
    assert "has_q5b" not in features.FEATURES and "r3" not in features.FEATURES


def test_probabilities_are_valid(fitted, lm):
    p = fitted.predict_cumulative_incidence(lm.head(300))
    cols = [c for c in p.columns if c.startswith("p_")]
    assert ((p[cols] >= 0) & (p[cols] <= 1)).all().all()
    assert (p["p_N_3m"] <= p["p_N_6m"] + 1e-9).all() and (p["p_N_6m"] <= p["p_N_12m"] + 1e-9).all()
    cur = fitted.curves(lm.head(50))
    assert np.all(np.diff(cur["N"], axis=1) >= -1e-12)


def test_app_flow(tmp_path, fitted):
    conn = db.connect(tmp_path / "t.db")
    pid = db.add_patient(conn, "T-1", "F", 1960, date(2025, 1, 1), date(2025, 6, 1), "bulbar", True, 160)
    base = dict(q1=3, q2=3, q3=3, q4=4, q5a=4, q6=4, q7=4, q8=4, q9=4,
                r1_dyspnea=4, r2_orthopnea=4, r3_resp_insufficiency=4, fvc_pct=85, weight_kg=60)
    db.add_visit(conn, pid, visit_date=date(2026, 1, 1), **base)
    with pytest.raises(ValueError):
        db.add_visit(conn, pid, visit_date=date(2025, 12, 1), **base)          # fecha anterior
    db.add_visit(conn, pid, visit_date=date(2026, 4, 1), **(base | {"q3": 2, "q1": 2, "fvc_pct": 65}))
    metrics = {"thresholds": {"N_6m": 0.2}, "models": {"main": {"N": {"c_index": 0.9}, "R": {"c_index": 0.9}}}}
    bundle = (fitted, metrics, {"version": "test"})
    out = predict.predict_patient(conn, pid, model_bundle=bundle)
    p = out["prediction"]
    assert p["traffic_light"] in {"verde", "amarillo", "rojo"}
    assert 0 <= p["p_n_6m"] <= 1 and 0 <= p["p_r_before_n"] <= 1
    assert db.list_patients(conn)["model_version"].iloc[0] == "test"
    # Ya con sonda → gris
    db.add_visit(conn, pid, visit_date=date(2026, 7, 1), **(base | {"q3": 1}))
    assert predict.predict_patient(conn, pid, model_bundle=bundle)["prediction"]["traffic_light"] == "gris"


def test_narrator_guardrails(fitted, lm):
    res = {"prediction": {"p_n_3m": .1, "p_n_6m": .34, "p_n_12m": .6, "p_r_3m": .1, "p_r_6m": .2,
                          "p_r_12m": .5, "p_r_before_n": .7, "safe_window_months": 5.0,
                          "traffic_light": "rojo", "has_n": False, "has_r": False, "message_key": "red_resp_first"},
           "top_factors": {"N": [], "R": []}, "features": {"age": 60, "months_since_onset": 20},
           "model": {"version": "v1", "c_index_N": 0.9}}
    for aud in config.AUDIENCES:
        for lang in config.LANGUAGES:
            pl = explain.build_payload({"alias": "X", "onset_site": "bulbar"}, res, aud, lang)
            text = explain.render_template(pl)
            assert text and narrator.numbers_match(text, pl)
            if aud != "medico":
                assert "%" not in text           # sin porcentajes para paciente y familia
    assert not narrator.numbers_match("El riesgo es del 87 %", pl)
    text, used = narrator.narrate(pl, "templates")
    assert used == "plantillas"
