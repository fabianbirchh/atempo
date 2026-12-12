#!/bin/bash
# PEGasus · experimentos del modelo en MareNostrum 5 (partición de CPU, GPP).
#
#   cd ~/pegasus && sbatch code/tools/mn5/experimentos.slurm
#   squeue -u $USER          # ver la cola
#   cat runs/<job>_<n>/train.log
#
# Cada tarea del array es un experimento en su propia carpeta (models/, reports/ y
# data/processed/ separados), con los datos reales enlazados (no copiados).
# Nada de esto se sube a GitHub: los informes agregados se copian a mano.
#SBATCH --job-name=pegasus
#SBATCH --account=nct_404
#SBATCH --qos=gp_debug
#SBATCH --time=01:30:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --array=0-2
#SBATCH --output=runs/slurm_%A_%a.out

set -euo pipefail
BASE=$HOME/pegasus
WORK=$BASE/runs/${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}
mkdir -p "$WORK"
rsync -a --exclude data/raw --exclude models --exclude data/processed "$BASE/code/" "$WORK/"
mkdir -p "$WORK/data"
ln -sfn "$BASE/code/data/raw" "$WORK/data/raw"
cd "$WORK"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK

case $SLURM_ARRAY_TASK_ID in
  0) NAME="E0 · punto de partida";            ARGS="--data raw --tune --no-cache" ;;
  1) NAME="Sensibilidad · R = ítem 12 o FVC"; ARGS="--data raw --tune --no-cache --r-def item12_or_fvc" ;;
  2) NAME="Sensibilidad · sin confirmación";  ARGS="--data raw --tune --no-cache"; export PEGASUS_EVENT_CONFIRM=0 ;;
esac

echo "▶ $NAME · $(hostname) · $(date)"
"$BASE/.venv/bin/python" tools/train.py $ARGS 2>&1 | tee train.log
echo "✔ $NAME · $(date)"
