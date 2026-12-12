"""
Entrena PEGasus, lo evalúa y guarda una versión nueva del modelo.

    python tools/train.py                    # datos sintéticos (por defecto)
    python tools/train.py --data raw --tune  # datos reales de PRO-ACT en data/raw/ (en local)

Qué hace:
  1. Carga las tablas, detecta los eventos y construye el dataset de landmarks.
  2. Parte por paciente (80 % entrenamiento / 20 % prueba).
  3. Entrena el modelo principal, la línea base y aplica la ecuación de Lizio 2026.
  4. Evalúa con métricas clínicas y escribe reports/resultados_<datos>.md.
  5. Guarda la versión en models/ y, si no hay ninguna activa (o con --promote), la activa.

⚠ Con datos reales: todo se queda en tu portátil (data/processed/, models/ y reports/
están fuera de GitHub). Lo que imprime este script son métricas AGREGADAS: se pueden
compartir. Nunca compartáis filas de datos.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pegasus import config, registry, retrain  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=config.DATA_SOURCE, choices=["synthetic", "raw"])
    ap.add_argument("--tune", action="store_true", help="elegir la fuerza de LASSO por validación cruzada")
    ap.add_argument("--penalizer", type=float, default=None)
    ap.add_argument("--no-cache", action="store_true", help="reconstruir el dataset de landmarks")
    ap.add_argument("--promote", action="store_true", help="activar esta versión aunque ya haya otra")
    ap.add_argument("--r-def", default=config.R_DEFINITION, choices=["item12", "item12_or_fvc", "fvc"],
                    help="definición de R (sensibilidad: item12_or_fvc incluye la escala antigua)")
    args = ap.parse_args()
    config.R_DEFINITION = args.r_def
    if args.r_def != "item12":
        print(f"▶ Análisis de sensibilidad: R = {args.r_def} (no se promueve automáticamente)")

    print(f"▶ Datos: {args.data}")
    lm = retrain.landmarks_for_source(args.data, use_cache=not args.no_cache)
    print(f"  {lm['subject_id'].nunique()} pacientes · {len(lm)} visitas")

    model, metrics = retrain.train_and_evaluate(lm, args.data, penalizer=args.penalizer, tune=args.tune)
    version = registry.save_version(model, metrics, {"data_source": args.data, "origin": "tools/train.py",
                                                     "r_definition": args.r_def})
    if (args.promote and args.r_def == "item12") or registry.active_version() is None:
        registry.promote(version)
    report = ROOT / "reports" / f"resultados_{args.data}{'' if args.r_def == 'item12' else '_' + args.r_def}.md"
    retrain.write_report(metrics, report)

    print(f"\n▶ Versión guardada: {version} (activa: {registry.active_version()})")
    print(f"▶ Informe: {report.relative_to(ROOT)}\n")
    print(retrain.results_table(metrics).round(3).to_string(index=False))
    fv = metrics["models"]["first_visit"]
    print(f"\nSolo primera visita · C-index N: PEGasus {fv['main_N_c']:.3f} · Lizio {fv['lizio_N_c']:.3f} "
          f"· línea base {fv['baseline_N_c']:.3f}")
    print("\nVariables elegidas:")
    for s in metrics["summary"]:
        print(f"  {s['evento']}  {s['descripcion']:<45} HR {s['HR']:.2f} "
              f"[{s['HR_IC95_inf']:.2f}–{s['HR_IC95_sup']:.2f}]")


if __name__ == "__main__":
    main()
