"""¿Dónde poner los umbrales? Análisis de umbrales para sonda y VNI a 6 meses (docs/15 M26).

Reglas que se comparan (todas elegidas con predicciones FUERA DE PLIEGUE del entrenamiento,
recalibradas igual que el modelo; la prueba solo se usa para medir):

  1. Relación de daños (teoría de la decisión, Pauker y Kassirer 1980; Vickers y Elkin 2006):
       actuar compensa si  p · beneficio ≥ (1 − p) · daño   →   umbral = 1 / (1 + beneficio/daño)
     «Llegar tarde es N veces peor que actuar antes de tiempo» → umbral = 1 / (1 + N).
  2. Youden: el umbral que maximiza sensibilidad + especificidad − 1 (equilibrio estadístico).
  3. Sensibilidad ≥ 90 %: el umbral más alto que aún detecta a 9 de cada 10 («que no se escape nadie»).
  4. Rango útil: umbrales en los que usar el modelo da más beneficio neto que avisar a todos o a nadie.

Para cada regla: sensibilidad, especificidad, % de visitas con aviso, aciertos de los avisos (VPP),
avisos por cada caso real (1/VPP) y beneficio neto. Solo cifras agregadas.
Uso: python tools/umbrales.py [--version vN]  (recalcula las predicciones fuera de pliegue, ~3 min)
"""
from __future__ import annotations
import argparse, json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from pegasus import config, evaluate as E, features as F, registry, retrain
from pegasus.models import _apply_recal

GRID = np.round(np.arange(0.02, 0.605, 0.005), 3)
HARMS = [2, 3, 4, 6, 9]
NAME = {"N": "Sonda (gastrostomía)", "R": "VNI"}


def _metrics(df, p, ev, u):
    r = E.threshold_metrics(df, p, ev, 6, u)
    m, t, s = E._ts(df, ev)
    prev = E.aalen_johansen(t, s, 6 * config.DAYS_PER_MONTH, 1)
    tp, fp = prev * r["sensibilidad"], (1 - prev) * (1 - r["especificidad"])
    r["beneficio_neto"] = float(tp - fp * u / (1 - u))
    r["beneficio_avisar_a_todos"] = float(prev - (1 - prev) * u / (1 - u))
    r["avisos_por_caso"] = float(1 / r["VPP"]) if r["VPP"] > 0 else float("nan")
    return r


def analyze(train, p_tr, test, p_te, ev):
    curve = pd.DataFrame([_metrics(train, p_tr, ev, u) for u in GRID])
    curve["youden"] = curve["sensibilidad"] + curve["especificidad"] - 1
    rules = {f"Daños {h}:1": 1 / (1 + h) for h in HARMS}
    rules["Youden (equilibrio)"] = float(curve.loc[curve["youden"].idxmax(), "umbral"])
    ok = curve[curve["sensibilidad"] >= 0.90]
    rules["Sensibilidad ≥ 90 %"] = float(ok["umbral"].max()) if len(ok) else float(GRID[0])
    useful = curve[(curve["beneficio_neto"] > 0) & (curve["beneficio_neto"] > curve["beneficio_avisar_a_todos"])]
    rows = []
    for name, u in rules.items():
        r = _metrics(test, p_te, ev, u)
        rows.append({"regla": name, "umbral": round(u, 3), "sensibilidad": r["sensibilidad"],
                     "especificidad": r["especificidad"], "visitas_con_aviso_%": r["positivos_%"],
                     "aciertan_los_avisos_%": 100 * r["VPP"], "avisos_por_caso": r["avisos_por_caso"],
                     "beneficio_neto": r["beneficio_neto"]})
    return {"reglas": rows, "rango_util": [float(useful["umbral"].min()), float(useful["umbral"].max())] if len(useful) else None}


def run(model, train, test, oof, write=True):
    recal = getattr(model, "recal_", {}) or {}
    p_te = model.predict_cumulative_incidence(test, [6])
    out = {}
    for ev in "NR":
        p_tr = pd.Series(_apply_recal(oof[f"p_{ev}_6m"].to_numpy(), recal.get(ev)), index=oof.index)
        out[ev] = analyze(train, p_tr, test, p_te[f"p_{ev}_6m"], ev)
    if write:
        L = ["# ¿Dónde poner los umbrales? · sonda y VNI a 6 meses", "",
             "Umbrales elegidos con predicciones **fuera de pliegue del entrenamiento**; las cifras de la tabla son "
             "de la **prueba** (pacientes no vistos).", "",
             "**Fórmula de la relación de daños.** Avisar compensa si `p × beneficio ≥ (1 − p) × daño`, es decir, si "
             "`p ≥ 1 / (1 + beneficio/daño)`. Si llegar tarde es N veces peor que actuar antes de tiempo, el umbral es "
             "`1 / (1 + N)`: 4:1 → 20 %, 9:1 → 10 %.", ""]
        for ev in "NR":
            t = pd.DataFrame(out[ev]["reglas"])
            for c in ["sensibilidad", "especificidad"]:
                t[c] = (100 * t[c]).round(0)
            L += [f"## {NAME[ev]}", "", t.round(3).to_markdown(index=False), "",
                  f"Rango útil (beneficio neto mayor que avisar a todos o a nadie, en entrenamiento): "
                  f"{out[ev]['rango_util'][0]:.0%} a {out[ev]['rango_util'][1]:.0%}." if out[ev]["rango_util"] else "", ""]
        (ROOT / "reports" / "umbrales_proact.md").write_text("\n".join(L))
        (ROOT / "reports" / "umbrales_proact.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--version"); a = ap.parse_args()
    model, metrics, meta = registry.load_version(a.version) if a.version else registry.load_active()
    lm = retrain.landmarks_for_source("raw"); train, test = F.patient_split(lm)
    spec = {**F.DEFAULT_SPEC, **(meta.get("spec") or {})}
    oof = retrain.oof_predictions(train, meta.get("penalizer", 0.005), spec, n_jobs=5)
    out = run(model, train, test, oof)
    print(json.dumps(out, indent=1, ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
