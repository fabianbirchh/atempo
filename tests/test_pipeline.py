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

from pegasus import config, db, events, explain, features, insights, load, models, narrator, predict  # noqa: E402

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


def _two_visit_patient(tmp_path, fvc2=65):
    conn = db.connect(tmp_path / "x.db")
    pid = db.add_patient(conn, "T-2", "F", 1960, date(2025, 1, 1), date(2025, 6, 1), "bulbar", True, 160)
    base = dict(q1=3, q2=3, q3=3, q4=4, q5a=4, q6=4, q7=4, q8=4, q9=4,
                r1_dyspnea=4, r2_orthopnea=4, r3_resp_insufficiency=4, fvc_pct=85, weight_kg=60)
    db.add_visit(conn, pid, visit_date=date(2026, 1, 1), **base)
    db.add_visit(conn, pid, visit_date=date(2026, 4, 1),
                 **(base | {"q3": 2, "q1": 2, "fvc_pct": fvc2, "weight_kg": 55}))
    return conn, pid


METRICS = {"thresholds": {"N_6m": 0.2}, "models": {"main": {"N": {"c_index": 0.9}, "R": {"c_index": 0.9}}}}


def test_explainability_contract(tmp_path, fitted):
    """#21-#24: los campos que la ficha espera (docs/14, contrato Fabian → Marc)."""
    conn, pid = _two_visit_patient(tmp_path)
    out = predict.predict_patient(conn, pid, model_bundle=(fitted, METRICS, {"version": "t"}), save=False)
    p = out["prediction"]
    # 21
    assert isinstance(p["show_r_first"], bool) and p["r_first_text"]
    assert p["show_r_first"] == (p["p_n_or_r_12m"] >= insights.SHOW_R_FIRST_MIN)
    # 22: sin duplicados y con dominio, fuerza y referencia
    for ev in ("N", "R"):
        fs = out["top_factors"][ev]
        groups = [f["group"] for f in fs]
        assert len(groups) == len(set(groups))
        assert not {"fvc_last", "fvc_min"} <= set(groups)
        for f in fs:
            assert f["domain"] in {"deglución", "respiración", "nutrición", "velocidad", "perfil"}
            assert 0 <= f["strength"] <= 1 and f["direction"] in "+-"
    # 23: hay visita anterior y la FVC ha caído 20 puntos
    for c in out["changes"]:
        assert c["event"] in ("N", "R") and "→" in c["delta_text"]
    # 24
    assert out["data_quality"]["confidence"] in {"alta", "media", "baja"}


def test_first_visit_has_no_changes_and_flags_missing_fvc(tmp_path, fitted):
    conn = db.connect(tmp_path / "y.db")
    pid = db.add_patient(conn, "T-3", "M", 1955, date(2025, 1, 1), date(2025, 6, 1), "espinal", True, 175)
    db.add_visit(conn, pid, visit_date=date(2026, 1, 1), q1=4, q2=4, q3=4, q4=4, q5a=4, q6=4, q7=4,
                 q8=4, q9=4, r1_dyspnea=4, r2_orthopnea=4, r3_resp_insufficiency=4)
    out = predict.predict_patient(conn, pid, model_bundle=(fitted, METRICS, {"version": "t"}), save=False)
    assert out["changes"] == []
    dq = out["data_quality"]
    assert "fvc_last" in {m["variable"] for m in dq["missing"]}
    assert dq["confidence"] in {"media", "baja"}


def test_r_first_text_hidden_and_sides():
    assert "poco probable" in insights.r_first_text(0.9, 0.1)
    assert "respiración (94" in insights.r_first_text(0.94, 0.5)
    assert "deglución (80" in insights.r_first_text(0.2, 0.5)
    assert "respiració" in insights.r_first_text(0.94, 0.5, "ca")


def test_templates_with_new_fields(tmp_path, fitted):
    conn, pid = _two_visit_patient(tmp_path)
    out = predict.predict_patient(conn, pid, model_bundle=(fitted, METRICS, {"version": "t"}), save=False)
    for aud in config.AUDIENCES:
        for lang in config.LANGUAGES:
            pl = explain.build_payload({"alias": "X", "onset_site": "bulbar"}, out, aud, lang)
            text = explain.render_template(pl)
            assert text and narrator.numbers_match(text, pl), text
            if aud != "medico":
                assert "%" not in text


def test_interaction_goes_to_continuous_variable():
    assert insights.base_variable("bulbar_onset__x__q3") == "q3"
    assert insights.group_of("fvc_last__x__fvc_slope") == "fvc"
    assert insights.group_of("fvc_last__rcs") == "fvc"


def test_similar_patients_are_aggregated(lm):
    """#28: solo celdas agregadas con ≥ MIN_PATIENTS pacientes; el paciente encuentra la suya."""
    from pegasus import similar
    train, _ = features.patient_split(lm)
    tab = similar.build(train)
    assert tab["cells"], "debería haber al menos una celda"
    for cell in tab["cells"].values():
        assert cell["n_N"] >= similar.MIN_PATIENTS and cell["n_R"] >= similar.MIN_PATIENTS
        assert 0 <= cell["p_N_6m"] <= cell["p_N_12m"] + 1e-9 <= 1 + 1e-9
        assert "subject_id" not in cell
    hit = similar.lookup(tab, train.iloc[[0]])
    assert hit is None or ("De cada 100" in hit["text"] and hit["n"] >= similar.MIN_PATIENTS)


def test_subgroup_metrics(fitted, lm):
    """#30: métricas por subgrupo en prueba, con None si hay pocos eventos."""
    from pegasus import evaluate as E
    _, test = features.patient_split(lm)
    sub = E.subgroup_metrics(test, fitted.predict_cumulative_incidence(test))
    assert {"inicio_bulbar", "inicio_espinal", "sexo_hombre", "sexo_mujer"} <= set(sub)
    for v in sub.values():
        for ev in ("N", "R"):
            c = v[f"c_index_{ev}"]
            assert c is None or 0 <= c <= 1
            assert (c is None) == (v[f"events_{ev}"] < E.MIN_SUBGROUP_EVENTS)


def test_traffic_light_two_thresholds():
    tl = predict._traffic_light
    # Rojo = actuar; amarillo = umbral propio (no la mitad del rojo); «R antes» ya no cambia el color
    assert tl(.25, .4, None, .2, False, False, thr_yellow=.09) == "rojo"
    assert tl(.10, .2, None, .2, False, False, thr_yellow=.09) == "amarillo"
    assert tl(.08, .3, None, .2, False, False, thr_yellow=.09) == "verde"
    assert tl(.08, .1, 5.0, .2, False, False, thr_yellow=.09) == "amarillo"     # ventana ≤ 6 m
    assert tl(.01, .1, 2.0, .2, False, False, thr_yellow=.09) == "rojo"         # ventana ≤ 3 m
    assert tl(.05, .1, 10.0, .2, False, False, p_r_first=.9, thr_yellow=.09) == "verde"
    assert tl(.12, .2, None, .2, False, False) == "amarillo"                    # sin umbral: mitad del rojo
    assert predict.yellow_threshold({"thresholds": {"N_6m_yellow": .5}}, .2) == .2


def test_semaforo_matches_card_and_reaches_target(fitted, lm):
    from pegasus import semaforo as S
    train, test = features.patient_split(lm)
    comp = S.components(fitted, train)
    y = S.choose_yellow(train, comp, .2, .9)
    assert 0 < y <= .2
    ev = S.evaluate(train, comp, .2, y)["grupos"]["Todos"]
    assert ev["sens_rojo_amarillo"] >= .9 - 1e-9 and ev["sens_rojo_amarillo"] >= ev["sens_rojo"]
    col = S.lights(comp, .2, y)
    for i in range(0, len(comp), max(1, len(comp) // 25)):          # mismas reglas que la ficha
        c = comp.iloc[i]
        w = None if np.isnan(c["window"]) else float(c["window"])
        assert col.iloc[i] == predict._traffic_light(c["p_n6"], c["p_n12"], w, .2, False, bool(c["has_r"]),
                                                     c["p_r_first"], y)
    assert set(S.table(S.evaluate(test, S.components(fitted, test), .2, y)).columns) >= {"detecta (rojo + amarillo)"}
