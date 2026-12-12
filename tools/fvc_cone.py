"""
#34 · Cono de la FVC: ajusta la población con los pacientes de ENTRENAMIENTO, valida en prueba
a 3, 6 y 12 meses y lo añade a un modelo del registro (model.fvc_prior_, solo 5 cifras).

    python tools/fvc_cone.py --data raw --version v7
    python tools/fvc_cone.py --data synthetic              # modelo vigente

Escribe reports/cono_fvc_<etiqueta>.md (agregados).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from pegasus import config, features as F, fvc_cone as FC, load, registry, retrain  # noqa: E402


def fit_for(data: str):
    lm = retrain.landmarks_for_source(data)
    tr, te = F.patient_split(lm)
    fvc = load.load_all(config.ROOT / "data" / data)["fvc"][["subject_id", "day", "fvc_pct"]]
    prior = FC.fit_prior(fvc[fvc["subject_id"].isin(tr["subject_id"].unique())], lm=tr)
    return prior, fvc[fvc["subject_id"].isin(te["subject_id"].unique())], te


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=config.DATA_SOURCE)
    ap.add_argument("--version", default=None)
    ap.add_argument("--no-save", action="store_true")
    args = ap.parse_args()
    prior, fvc_te, te = fit_for(args.data)
    val = pd.DataFrame([FC.validate(prior, fvc_te, te, horizon=h, max_rows=3000) for h in (3, 6, 12)])
    tag = "proact" if args.data == "raw" else args.data
    c = prior["coef"]
    L = [f"# Cono de la FVC (#34) · datos: {'PRO-ACT' if tag == 'proact' else tag}", "",
         "Modelo lineal por paciente con Bayes empírico: la pendiente de cada paciente se parece a la de pacientes "
         "con su misma velocidad (ΔFS) e inicio hasta que sus propias medidas dicen otra cosa.", "",
         f"- Población ({prior['n_patients']} pacientes de entrenamiento): pendiente = {c[0]:.2f} {c[1]:+.2f}·ΔFS "
         f"{c[2]:+.2f}·inicio bulbar (puntos/mes) · variación entre pacientes τ = {prior['tau']:.2f} · "
         f"ruido de la medida σ = {prior['sigma']:.1f} puntos.", "",
         "## Validación en pacientes de prueba", "",
         "Visitas con FVC ≥ 50 % y una FVC medida ~h meses después (±45 días). Error = mediana del error absoluto "
         "(puntos de FVC). «Última FVC» = suponer que no cambia; «pendiente propia» = recta con solo sus medidas.", "",
         val.round(3).to_markdown(index=False), "",
         "- **cobertura_80**: qué parte de las medidas reales cae dentro del cono del 80 % (ideal ≈ 0,80).",
         "- **auc_cruce_50**: capacidad de anticipar quién estará por debajo del 50 % a ese plazo.", ""]
    out = ROOT / "reports" / f"cono_fvc_{tag}.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    if not args.no_save:
        v = args.version or registry.active_version()
        d = registry._dir() / v
        model = joblib.load(d / "model.joblib")
        model.fvc_prior_ = prior
        joblib.dump(model, d / "model.joblib")
        print(f"✔ Añadido al modelo {v}")


if __name__ == "__main__":
    main()
