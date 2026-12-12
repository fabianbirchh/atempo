"""Ideas extra para el modelo definitivo (docs/15 M24), con la MISMA regla que M1-M6:
validación cruzada por paciente SOLO en el entrenamiento; la prueba no se toca.

  ref  : modelo actual (E0+L, selección casi LASSO, l1_ratio 0,9)
  EN70 : elastic net l1_ratio 0,7  ·  EN50 : elastic net l1_ratio 0,5
         (con variables parecidas, p. ej. subescala bulbar e ítem de deglución, LASSO elige una u
          otra; el elastic net las reparte → ¿explicaciones más estables?)

Mide C-index e IPA fuera de pliegue y la estabilidad de la explicación: en una muestra de
visitas, ¿coincide el factor principal entre los 5 modelos de los pliegues?
Uso: python tools/cv_extra.py → reports/experimentos_extra_proact.md/.json
"""
from __future__ import annotations
import json, sys, time, warnings
from itertools import combinations
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from pegasus import evaluate as E, features as F, insights, models
from pegasus.experiments import build_dataset, spec_of, _landmarks, MIN_GAIN_C, MIN_GAIN_IPA, MAX_LOSS_C, MAX_LOSS_IPA

PEN = 0.005
CANDS = {"ref": 0.9, "EN70": 0.7, "EN50": 0.5}


def fold(path, l1, k, tr, va):
    import os; os.environ.setdefault("OMP_NUM_THREADS", "1")
    lm = _landmarks(path); train, _ = F.patient_split(lm)
    spec = {**F.DEFAULT_SPEC, **spec_of("L"), "l1_ratio": l1}
    m = models.CauseSpecificCox(penalizer=PEN, spec=spec).fit(train.iloc[tr])
    p = m.predict_cumulative_incidence(train.iloc[va], [6]).assign(_row=va)
    sample = train.iloc[::40]   # visitas fijas para comparar explicaciones entre pliegues
    tops = {}
    for ev, sub in [("N", m.n_), ("R", m.r_)]:
        X = sub.prep_.transform(sample); cols = sub.selected_[ev]
        c = (X[cols] - sub.mean_[cols]) * sub.models_[ev].params_[cols]
        c = c.T.groupby([F.base_variable(x) for x in c.columns]).sum().T
        c = c[[x for x in c.columns if x not in insights.NOT_SHOWN]]
        c = c.T.groupby([insights.group_of(x) for x in c.columns]).sum().T
        tops[ev] = c.abs().idxmax(axis=1).to_numpy()
    nsel = {ev: len(s.selected_[ev]) for ev, s in [("N", m.n_), ("R", m.r_)]}
    return {"cand": l1, "k": k, "p": p, "tops": tops, "nsel": nsel}


def main():
    t0 = time.time()
    path = build_dataset("raw", "item12", True)
    lm = _landmarks(path); train, _ = F.patient_split(lm)
    folds = models.cv_folds(train, 5)
    jobs = [(name, l1, k, tr, va) for name, l1 in CANDS.items() for k, (tr, va) in enumerate(folds)]
    res = Parallel(n_jobs=10)(delayed(fold)(path, l1, k, tr, va) for _, l1, k, tr, va in jobs)
    rows = []
    for name, l1 in CANDS.items():
        rs = [r for r in res if r["cand"] == l1]
        p = pd.concat([r["p"] for r in rs]).sort_values("_row"); p.index = train.index[p["_row"].to_numpy()]
        r = {"candidato": name, "l1_ratio": l1}
        for ev in "NR":
            r[f"C_{ev}"] = E.c_index(train, p[f"p_{ev}_6m"], ev)
            r[f"IPA_{ev}"] = E.scaled_brier(train, p[f"p_{ev}_6m"], ev, 6)
            r[f"variables_{ev}"] = float(np.mean([x["nsel"][ev] for x in rs]))
            agree = [np.mean(a["tops"][ev] == b["tops"][ev]) for a, b in combinations(rs, 2)]
            r[f"factor_principal_igual_{ev}_%"] = round(100 * float(np.mean(agree)), 1)
        rows.append(r)
    t = pd.DataFrame(rows)
    ref = t.iloc[0]
    for ev in "NR":
        t[f"dC_{ev}"] = t[f"C_{ev}"] - ref[f"C_{ev}"]
        t[f"dIPA_{ev}"] = t[f"IPA_{ev}"] - ref[f"IPA_{ev}"]
    gain = lambda r: any(r[f"dC_{e}"] >= MIN_GAIN_C or r[f"dIPA_{e}"] >= MIN_GAIN_IPA for e in "NR")
    loss = lambda r: any(r[f"dC_{e}"] <= -MAX_LOSS_C or r[f"dIPA_{e}"] <= -MAX_LOSS_IPA for e in "NR")
    t["decision"] = ["referencia" if r["candidato"] == "ref" else
                     ("se queda" if gain(r) and not loss(r) else "no mejora") for _, r in t.iterrows()]
    L = ["# Ideas extra (M24) · validación cruzada en el entrenamiento", "",
         f"Criterio para quedarse (el mismo de M1-M6): ganar ≥ {MIN_GAIN_C} de C o ≥ {MIN_GAIN_IPA} de IPA en algún evento "
         f"sin perder > {MAX_LOSS_C} de C ni > {MAX_LOSS_IPA} de IPA en ninguno. "
         "«Factor principal igual»: en una muestra fija de visitas, % de pares de modelos de pliegue que eligen el mismo factor principal.", "",
         t.round(4).to_markdown(index=False), "", f"Tiempo: {time.time() - t0:.0f} s"]
    (ROOT / "reports" / "experimentos_extra_proact.md").write_text("\n".join(L))
    (ROOT / "reports" / "experimentos_extra_proact.json").write_text(t.to_json(orient="records", force_ascii=False, indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
