"""
Añade a un modelo YA ENTRENADO lo que no lleva si se entrenó antes de #22/#28/#30:
  - «lo típico» por meses de evolución (#22)        → model.reference_
  - «pacientes como este» (#28)                     → model.similar_
  - rendimiento por subgrupos en prueba (#30)        → metrics["subgroups"] + reports/subgrupos_<datos>.md

No reentrena nada: usa la MISMA partición por paciente que el entrenamiento.
Todo lo que guarda son cifras agregadas (celdas de ≥ 30 pacientes, subgrupos de prueba).

    python tools/add_explainability.py --data raw                 # modelo vigente
    python tools/add_explainability.py --data raw --version v7
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import joblib  # noqa: E402

from pegasus import config, evaluate as E, features, insights, registry, retrain, similar  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=config.DATA_SOURCE, help="synthetic o raw")
    ap.add_argument("--version", help="versión del modelo (por defecto, la vigente)")
    args = ap.parse_args()

    version = args.version or registry.active_version()
    if version is None:
        sys.exit("No hay modelo vigente: indica --version")
    model, metrics, meta = registry.load_version(version)
    print(f"Modelo {version} · datos {args.data}")

    lm = retrain.landmarks_for_source(args.data)
    train, test = features.patient_split(lm)
    model.reference_ = insights.build_reference(train)
    model.similar_ = similar.build(train)
    print(f"  «pacientes como este»: {len(model.similar_['cells'])} celdas de ≥ {similar.MIN_PATIENTS} pacientes")

    p = model.predict_cumulative_incidence(test)
    metrics["subgroups"] = E.subgroup_metrics(test, p)
    tab = E.subgroup_table(metrics["subgroups"]).round(3)
    print(tab.to_string(index=False))

    d = registry._dir() / version
    joblib.dump(model, d / "model.joblib")
    registry._write(d / "metrics.json", metrics)
    out = ROOT / "reports" / f"subgrupos_{args.data}.md"
    out.write_text(f"# Rendimiento por subgrupos · modelo {version} · datos: {args.data}\n\n"
                   f"Conjunto de prueba (partición por paciente). Sin cifra si hay menos de "
                   f"{E.MIN_SUBGROUP_EVENTS} eventos. C-index y pendiente de calibración a 6 meses.\n\n"
                   + tab.to_markdown(index=False) + "\n")
    print(f"✔ Guardado en {d} y {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
