"""#34 cono de la FVC y banda de incertidumbre por paciente."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pegasus import fvc_cone as FC  # noqa: E402

PRIOR = {"coef": [-1.0, -1.8, -0.6], "tau": 2.4, "sigma": 7.5, "n_patients": 100, "dfs_median": 0.5}


def test_cone_follows_patient_and_population():
    fvc = pd.DataFrame({"day": [0, 90, 180, 270], "fvc_pct": [90, 82, 75, 68]})
    out = FC.project(PRIOR, fvc, 270, dfs=0.8, bulbar_onset=0)
    assert out["slope"] < 0 and 60 < out["fvc_now"] < 75
    assert all(lo <= m <= hi for lo, m, hi in zip(out["lo"], out["mean"], out["hi"]))
    w = np.array(out["hi"]) - np.array(out["lo"])
    assert w[-1] > w[0]                                     # el cono se abre con el tiempo
    p = out["p_below_50"]
    assert p[3] <= p[6] <= p[12]
    assert out["cross_50_months"] is not None and 0 < out["cross_50_months"] < 12
    one = FC.project(PRIOR, fvc.iloc[[0]], 0, dfs=0.8, bulbar_onset=0)   # 1 medida: manda la población
    assert abs(one["slope"] - (-1.0 - 1.8 * 0.8)) < 0.5
    assert FC.project(None, fvc, 270) is None
