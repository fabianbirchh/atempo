"""
Aprendizaje con los datos del hospital (docs/15 M27-M28), con pacientes SINTÉTICOS:
  - la profecía autocumplida: una gastrostomía hecha antes de cumplir criterios censura, no cuenta
    como evento;
  - recalibración local (nivel 2) y reentreno con la receta del modelo vigente (nivel 3).
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import config, db, features, retrain  # noqa: E402


@pytest.fixture(scope="module")
def conn(tmp_path_factory):
    c = db.connect(tmp_path_factory.mktemp("h") / "hospital.db")
    db.seed_from_synthetic(c, n=80, seed=3)
    return c


@pytest.fixture(scope="module")
def active():
    lm = retrain.landmarks_for_source("synthetic")
    keep = lm["subject_id"].drop_duplicates().sample(600, random_state=0)
    base = lm[lm["subject_id"].isin(keep)].reset_index(drop=True)
    model, metrics = retrain.train_and_evaluate(base, "synthetic", penalizer=0.02, verbose=False, oof_recal=True)
    return base, model, metrics


def test_early_peg_is_censored_not_an_event(conn):
    frames = db.all_frames(conn)
    from pegasus import events
    ev = events.build_event_table(frames["alsfrs"], frames["fvc"], frames["patients"], frames["weight"])
    # Un paciente que cumple criterios de sonda más tarde: le ponemos la PEG ANTES (decisión temprana)
    row = ev[ev["N_day"].notna() & (ev["N_day"] > ev["first_day"] + 120)].iloc[0]
    sid, n_day = row["subject_id"], float(row["N_day"])
    pid = int(str(sid).replace("app-", ""))
    t0 = date.fromisoformat(conn.execute("SELECT MIN(visit_date) FROM visits WHERE patient_id=?", (pid,)).fetchone()[0])
    peg_day = int(row["first_day"]) + 60
    db.add_outcome(conn, pid, "PEG", t0 + timedelta(days=peg_day - int(row["first_day"])))
    shown = retrain.app_landmarks(conn)                    # para enseñar: la PEG cuenta como evento
    train = retrain.app_landmarks(conn, for_training=True)  # para aprender: censura en la PEG
    s_show = shown[(shown["subject_id"] == sid) & (shown["day"] < peg_day) & shown["at_risk_N"]]
    s_tr = train[(train["subject_id"] == sid) & (train["day"] < peg_day) & train["at_risk_N"]]
    assert (s_show["status_N"] == 1).any()
    assert (s_tr["status_N"] != 1).all()                   # nunca aprende «sonda» de su propia decisión
    assert (s_tr["day"] + s_tr["time_N"] <= peg_day + 1e-9).all()
    assert not train[(train["subject_id"] == sid) & (train["day"] >= peg_day)]["at_risk_N"].any()
    assert train.attrs["decisiones_tempranas"]["N"] >= 1
    assert n_day > peg_day


def test_training_data_keeps_patients_without_events_and_offsets_ids(conn):
    lm = retrain.collect_training_data(conn)
    assert lm["subject_id"].min() >= retrain.LOCAL_ID_OFFSET
    s = retrain.local_summary(lm)
    assert s["pacientes"] > s["eventos_N"]                 # también los que no tienen eventos


def test_local_recalibration_and_candidate(conn, active):
    base, model, metrics = active
    local = retrain.collect_training_data(conn)
    new, rep = retrain.recalibrate(model, local, min_events=5)
    assert set(rep) >= {"N", "R"} or "motivo" in rep
    if new is not None:
        p = new.predict_cumulative_incidence(local, [6])
        assert p["p_N_6m"].between(0, 1).all()
        for ev, r in rep.items():
            if r.get("aplicado") in ("pendiente", "nivel"):
                assert "después (validación cruzada)" in r
                # nunca se ofrece una recalibración que, medida sin trampa, empeora
                assert r["después (validación cruzada)"]["IPA"] >= r["antes"]["IPA"]
    cand, cm = retrain.train_candidate(base, local, "synthetic", active_model=model, active_metrics=metrics,
                                       active_meta={"penalizer": 0.02}, min_local_test=10)
    assert getattr(cand, "recal_", None) is not None       # misma receta: recalibración fuera de pliegue
    assert cm["local"]["pacientes_entrena"] > 0
    ok, msg = retrain.passes_quality_gate(cm, metrics)
    assert isinstance(ok, bool) and msg


def test_real_only_skips_synthetic_demo_patients(conn):
    assert len(retrain.collect_training_data(conn)) > 0                  # los 80 sintéticos de la demo
    assert retrain.collect_training_data(conn, real_only=True).empty     # con un modelo real, no cuentan


def test_proact_patients_never_go_to_external_llm(monkeypatch):
    from pegasus import narrator
    monkeypatch.setattr(narrator, "_gemini", lambda payload: pytest.fail("se envió a Gemini"))
    monkeypatch.setattr(narrator.explain, "render_template", lambda payload: "texto de plantilla")
    text, used = narrator.narrate({"audience": "medico"}, provider="gemini", local_only=True)
    assert text == "texto de plantilla" and used.startswith("plantillas")
