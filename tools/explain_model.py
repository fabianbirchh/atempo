"""Qué ha aprendido el modelo, en unidades clínicas (docs/18).

Para cada variable: un cambio con sentido clínico (10 puntos de FVC, 1 punto de deglución…),
cuánto multiplica el riesgo, si cuadra con la clínica, su peso en el modelo y en cuántos de los
50 modelos bootstrap entra. Solo coeficientes del modelo (sin datos de pacientes).
Uso: python tools/explain_model.py [--version v7] → reports/efectos_clinicos_<tag>.md/.json
"""
from __future__ import annotations
import argparse, json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from pegasus import registry
from pegasus.features import FEATURE_LABELS

# variable → (cambio, cómo se dice, ¿se espera que ese cambio SUBA el riesgo? (None = no está claro))
CHANGE = {
    "age": (10, "10 años más", True),
    "male": (1, "hombre (frente a mujer)", None),
    "bulbar_onset": (1, "inicio bulbar (frente a espinal)", True),
    "riluzole": (1, "toma riluzol", None),
    "months_since_onset": (12, "1 año más de evolución, con el mismo estado", None),
    "diag_delay_months": (6, "6 meses más hasta el diagnóstico", None),
    "dfs": (0.5, "progresa 0,5 puntos/mes más rápido (ΔFS)", True),
    "bulbar": (-3, "3 puntos menos en la subescala bulbar (0-12)", True),
    "q3": (-1, "1 punto menos en deglución (ítem 3, 0-4)", True),
    "fine": (-3, "3 puntos menos en motora fina (0-12)", None),
    "gross": (-3, "3 puntos menos en motora gruesa (0-12)", True),
    "dyspnea": (-1, "1 punto menos en disnea (ítem 10, 0-4)", True),
    "orthopnea": (-1, "1 punto menos en ortopnea (ítem 11, 0-4)", True),
    "slope_total": (-1, "el ALSFRS-R cae 1 punto/mes más", True),
    "slope_bulbar": (-0.5, "la subescala bulbar cae 0,5 puntos/mes más", True),
    "slope_resp12": (-0.5, "los ítems respiratorios caen 0,5 puntos/mes más", True),
    "fvc_last": (-10, "FVC 10 puntos más baja", True),
    "fvc_min": (-10, "FVC mínima 10 puntos más baja", True),
    "fvc_slope": (-2, "la FVC cae 2 puntos/mes más", True),
    "weight_loss_pct": (5, "5 % más de peso perdido", True),
    "weight_slope": (-1, "pierde 1 kg/mes más", True),
    "bmi": (-2, "IMC 2 puntos más bajo", None),
    "kings_regions": (1, "1 región más afectada (King's)", True),
    "old_scale": (1, "ensayo con la escala antigua (ajuste por la fuente; no se enseña)", None),
    "bicarbonate": (3, "bicarbonato 3 mmol/L más alto (retención de CO₂)", True),
    "chloride": (-3, "cloro 3 mmol/L más bajo", True),
    "albumin": (-3, "albúmina 3 g/L más baja", True),
    "creatinine": (-20, "creatinina 20 µmol/L más baja (menos masa muscular)", True),
    "fvc_missing": (1, "sin FVC reciente", None),
}
NOTES = {
    "months_since_onset": "A igual estado, quien lleva más tiempo enfermo progresa más despacio (la enfermedad ya ha «demostrado» ser lenta)",
    "bmi": "Sonda: un IMC bajo (desnutrición) adelanta la sonda. VNI: el exceso de peso empeora la respiración al dormir",
    "male": "Los hombres llegan antes a la VNI con el mismo estado (descrito en la literatura)",
    "riluzole": "Efecto pequeño y dudoso: probablemente refleja diferencias entre ensayos",
    "fine": "Se lee junto a la motora gruesa: lo que pesa es la gruesa (tronco y piernas, más ligada a la respiración)",
    "fvc_missing": "Que falte la FVC SUBE el riesgo: suele faltar en quien ya no puede hacer la prueba",
    "old_scale": "Ajuste por el tipo de ensayo; en la consulta siempre vale 0",
}
EVENT = {"N": "Sonda (gastrostomía)", "R": "VNI"}


def table(model, ev):
    sub = model.n_ if ev == "N" else model.r_
    cph = sub.models_[ev]
    cols = sub.selected_[ev]
    ens = getattr(model, "ensemble_", None) or []
    sel = {c: np.mean([c in b[ev].selected_[ev] for b in ens]) for c in cols} if ens else {}
    s = cph.summary
    w = {c: abs(float(s.loc[c, "coef"])) * float(sub.sd_.get(c, np.nan)) for c in cols}
    tot = sum(v for v in w.values() if np.isfinite(v))
    rows = []
    for c in cols:
        delta, txt, expect = CHANGE.get(c, (1, c, None))
        b = float(s.loc[c, "coef"]); lo, hi = float(s.loc[c, "coef lower 95%"]), float(s.loc[c, "coef upper 95%"])
        hr = np.exp(b * delta); ci = sorted([np.exp(lo * delta), np.exp(hi * delta)])
        cuadra = "—" if expect is None else ("sí" if (hr > 1) == expect else "NO")
        rows.append({"variable": c, "factor": FEATURE_LABELS.get(c, c),
                     "cambio": txt, "multiplica_riesgo": round(hr, 2), "IC95": f"{ci[0]:.2f}-{ci[1]:.2f}",
                     "lectura": f"×{hr:.2f}" if hr >= 1 else f"÷{1 / hr:.2f}",
                     "peso_%": round(100 * w[c] / tot, 1), "entra_en_bootstrap_%": round(100 * sel[c]) if sel else None,
                     "cuadra_con_la_clinica": cuadra, "nota": NOTES.get(c, "")})
    return pd.DataFrame(rows).sort_values("peso_%", ascending=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--version"); ap.add_argument("--tag", default="proact")
    a = ap.parse_args()
    model, metrics, meta = registry.load_version(a.version) if a.version else registry.load_active()
    ver = a.version or registry.active_version()
    L = [f"# Qué ha aprendido Atempo · modelo {ver}", "",
         "Cada fila: un cambio con sentido clínico y **cuánto multiplica el riesgo** de ese evento, "
         "con todo lo demás igual. ×1,5 = el riesgo sube un 50 %; ÷1,5 = baja a dos tercios.", "",
         "- **Peso %**: cuánto aporta la variable a las diferencias entre pacientes (|β|·desviación típica, sobre el total).",
         "- **Entra en bootstrap %**: en cuántos de los 50 modelos reentrenados con otros pacientes LASSO la vuelve a elegir (estabilidad).",
         "- **¿Cuadra?**: si el sentido es el que esperaría un clínico («—» = no hay una expectativa clara; ver la nota).",
         "- Los IC 95 % son orientativos (LASSO encoge los coeficientes hacia 0).", ""]
    out = {}
    for ev in ["N", "R"]:
        t = table(model, ev); out[ev] = t.to_dict("records")
        L += [f"## {EVENT[ev]}", "",
              t[["factor", "cambio", "lectura", "IC95", "peso_%", "entra_en_bootstrap_%", "cuadra_con_la_clinica", "nota"]]
              .rename(columns={"lectura": "riesgo", "peso_%": "peso %", "entra_en_bootstrap_%": "entra en bootstrap %",
                               "cuadra_con_la_clinica": "¿cuadra?"}).to_markdown(index=False), ""]
        bad = t[t["cuadra_con_la_clinica"] == "NO"]
        L += [f"**Sentido inesperado:** {', '.join(bad['cambio'])}." if len(bad) else "**Todos los efectos con expectativa clara van en el sentido clínico esperado.**", ""]
    (ROOT / "reports" / f"efectos_clinicos_{a.tag}.md").write_text("\n".join(L))
    (ROOT / "reports" / f"efectos_clinicos_{a.tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
