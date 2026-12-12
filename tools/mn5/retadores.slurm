#!/bin/bash
# Atempo · #37 modelos retadores (boosting y bosque) e incertidumbre por paciente (Cox bootstrap).
#
#   cd ~/pegasus && sbatch code/tools/mn5/retadores.slurm
#   tail -f runs/slurm_ret_<job>.out
#   sbatch code/tools/mn5/retadores.slurm --spec L --pen 0.005 --boot 50
#
# tools/challengers.py reparte la rejilla de los retadores y los Cox bootstrap entre los núcleos.
# Resultados: runs/ret_<job>/reports/retadores_proact.{md,json} y runs/ret_<job>/models/incertidumbre_raw.joblib
#SBATCH --job-name=pegasus-ret
#SBATCH --account=nct_404
#SBATCH --qos=gp_debug
#SBATCH --time=02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=112
#SBATCH --output=runs/slurm_ret_%j.out

set -euo pipefail
BASE=$HOME/pegasus
WORK=$BASE/runs/ret_${SLURM_JOB_ID}
mkdir -p "$WORK/data"
rsync -a --exclude data/raw --exclude models --exclude data/processed --exclude reports "$BASE/code/" "$WORK/"
ln -sfn "$BASE/code/data/raw" "$WORK/data/raw"
mkdir -p "$WORK/reports"
cd "$WORK"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
echo "▶ Modelo definitivo · $(hostname) · $(date)"
"$BASE/.venv/bin/python" tools/challengers.py --data raw --jobs $((SLURM_CPUS_PER_TASK - 4)) "$@" 2>&1 \
  | grep --line-buffered -v "Parallel(n_jobs\|Done .* tasks"
echo "✔ $(date)"
