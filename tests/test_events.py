"""
Test de la detección de eventos contra la "verdad" de la simulación
(data/synthetic/_GROUND_TRUTH.csv).

    pytest -q tests/test_events.py

Mientras `src/pegasus/events.py` no esté implementado, los tests se saltan (SKIP).

Las tolerancias tienen en cuenta que un evento solo se puede ver en una visita
(con 1-3 meses entre visitas) y que los ítems tienen ruido de medida.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pegasus import events, load  # noqa: E402

SYN = ROOT / "data" / "synthetic"
TRUTH = pd.read_csv(SYN / "_GROUND_TRUTH.csv").set_index("subject_id")
RAW_ALSFRS = pd.read_csv(SYN / "PROACT_ALSFRS.csv")
FIRST = RAW_ALSFRS.groupby("subject_id")["ALSFRS_Delta"].min()
LAST = RAW_ALSFRS.groupby("subject_id")["ALSFRS_Delta"].max()


def _call(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except NotImplementedError:
        pytest.skip(f"Falta implementar {fn.__module__}.{fn.__name__}")


@pytest.fixture(scope="module")
def alsfrs():
    return _call(load.load_alsfrs)


def _check_against_truth(det: pd.Series, truth: pd.Series, label: str,
                         min_detected=0.90, max_abs_median_delay=60,
                         max_early=0.10, max_fp=0.05):
    inwin = truth.notna() & (truth >= FIRST[truth.index]) & (truth <= LAST[truth.index])
    detected = det[inwin].notna().mean()
    delay = (det[inwin] - truth[inwin]).dropna()
    negatives = truth.isna() | (truth > LAST[truth.index] + 60)
    fp = det[negatives].notna().mean()
    early = (delay < -120).mean()

    msg = (f"{label}: detectados {detected:.0%} (mín {min_detected:.0%}), "
           f"retraso mediano {delay.median():.0f} días, "
           f"detecciones >4 meses antes de tiempo {early:.0%} (máx {max_early:.0%}), "
           f"falsos positivos {fp:.0%} (máx {max_fp:.0%})")
    assert detected >= min_detected, msg
    assert abs(delay.median()) <= max_abs_median_delay, msg
    assert early <= max_early, msg
    assert fp <= max_fp, msg


def test_nutrition_columns(alsfrs):
    out = _call(events.detect_nutrition_event, alsfrs)
    assert {"subject_id", "N_day", "N_at_baseline"} <= set(out.columns)
    assert out["subject_id"].is_unique, "Debe haber una fila por paciente"


def test_nutrition_matches_truth(alsfrs):
    out = _call(events.detect_nutrition_event, alsfrs).set_index("subject_id")
    det = out["N_day"].reindex(TRUTH.index)
    _check_against_truth(det, TRUTH["true_N_day"], "Evento N")


def test_nutrition_baseline_flag(alsfrs):
    out = _call(events.detect_nutrition_event, alsfrs).set_index("subject_id").reindex(TRUTH.index)
    at_base = TRUTH["true_N_day"] <= FIRST[TRUTH.index]
    flagged = out["N_at_baseline"].fillna(False).astype(bool)
    assert flagged[at_base].mean() >= 0.90, "Pacientes que ya empiezan con N deberían marcarse N_at_baseline"
    assert flagged[~at_base].mean() <= 0.05, "Demasiados N_at_baseline en pacientes que no lo tenían"


def test_respiratory_matches_truth(alsfrs):
    out = _call(events.detect_respiratory_event, alsfrs).set_index("subject_id")
    revised = ~TRUTH["old_scale"].astype(bool)
    det = out["R_day"].reindex(TRUTH.index)[revised]
    _check_against_truth(det, TRUTH.loc[revised, "true_NIV_day"], "Evento R",
                         max_abs_median_delay=90)


def test_respiratory_not_definable_in_old_scale(alsfrs):
    out = _call(events.detect_respiratory_event, alsfrs).set_index("subject_id")
    old = TRUTH.index[TRUTH["old_scale"].astype(bool)]
    assert "R_definable" in out.columns
    assert not out.loc[out.index.intersection(old), "R_definable"].astype(bool).any(), \
        "Con la escala antigua (sin ítem 12) R no se puede definir por el ítem 12"
