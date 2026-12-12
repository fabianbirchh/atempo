#!/bin/bash
# Atempo · todos los experimentos de docs/15 y el modelo definitivo, en UN nodo de CPU.
#
#   cd ~/pegasus && sbatch code/tools/mn5/modelo_definitivo.slurm
#   tail -f runs/slurm_def_<job>.out
#   sbatch code/tools/mn5/modelo_definitivo.slurm --resume $HOME/pegasus/runs/def_<job>/reports/experimentos_raw_parcial.json
#
# tools/experiments.py reparte ~250 ajustes de Cox entre los núcleos del nodo (joblib),
# decide con validación cruzada, evalúa una vez en prueba con bootstrap y guarda el modelo.
# Resultados: runs/def_<job>/reports/experimentos_raw.{md,json} y runs/def_<job>/models/.
#SBATCH --job-name=pegasus-def
#SBATCH --account=nct_404
#SBATCH --qos=gp_debug
#SBATCH --time=02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=112
#SBATCH --output=runs/slurm_def_%j.out

set -euo pipefail
BASE=$HOME/pegasus
WORK=$BASE/runs/def_${SLURM_JOB_ID}
mkdir -p "$WORK/data"
rsync -a --exclude data/raw --exclude models --exclude data/processed --exclude reports "$BASE/code/" "$WORK/"
ln -sfn "$BASE/code/data/raw" "$WORK/data/raw"
mkdir -p "$WORK/reports"
cd "$WORK"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
echo "▶ Modelo definitivo · $(hostname) · $(date)"
"$BASE/.venv/bin/python" tools/experiments.py --data raw --jobs $((SLURM_CPUS_PER_TASK - 4)) "$@" 2>&1 \
  | grep --line-buffered -v "Parallel(n_jobs\|Done .* tasks"
echo "✔ $(date)"
