#!/bin/bash
# Atempo · ideas nuevas para el modelo (M29-M35) y umbrales «a tiempo» (M36), en UN nodo de CPU.
#
#   cd ~/pegasus && (cd code && git pull) && sbatch code/tools/mn5/ideas_umbrales.slurm
#   tail -f runs/slurm_ideas_<job>.out
#
# Necesita, igual que modelo_definitivo.slurm:
#   - el código en ~/pegasus/code (rama pau/umbrales-ideas) con data/raw/ descomprimido
#     (TODAS las tablas de PRO-ACT: también acontecimientos adversos, El Escorial, SVC y constantes);
#   - el modelo vigente (v8) en ~/pegasus/code/models/ (o MODELS=/ruta/a/models sbatch …).
# Resultados (solo cifras agregadas, se pueden subir a GitHub):
#   runs/ideas_<job>/reports/ideas_nuevas_proact.{md,json}
#   runs/ideas_<job>/reports/umbrales_a_tiempo_proact.{md,json} + figures/umbrales_a_tiempo_proact.png
#SBATCH --job-name=atempo-ideas
#SBATCH --account=nct_404
#SBATCH --qos=gp_debug
#SBATCH --time=02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=112
#SBATCH --output=runs/slurm_ideas_%j.out

set -euo pipefail
BASE=$HOME/pegasus
WORK=$BASE/runs/ideas_${SLURM_JOB_ID}
MODELS=${MODELS:-$BASE/code/models}
mkdir -p "$WORK/data"
rsync -a --exclude data/raw --exclude models --exclude data/processed --exclude reports "$BASE/code/" "$WORK/"
ln -sfn "$BASE/code/data/raw" "$WORK/data/raw"
mkdir -p "$WORK/reports/figures"
if [ -d "$MODELS" ]; then cp -r "$MODELS" "$WORK/models"; else echo "⚠ No hay modelos en $MODELS: umbrales_a_tiempo.py no podrá correr"; fi
cd "$WORK"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
PY="$BASE/.venv/bin/python"
echo "▶ Ideas y umbrales · $(hostname) · $(date)"

# 1) Umbrales «a tiempo» (5 ajustes fuera de pliegue + bootstrap; ~10 min)
"$PY" tools/umbrales_a_tiempo.py --data raw --jobs 5 2>&1 | grep --line-buffered -v "Parallel(n_jobs\|Done .* tasks" &
P1=$!

# 2) Ideas nuevas (hasta 8 candidatos × 5 pliegues + fase 2; ~20-40 min)
"$PY" tools/ideas_nuevas.py --data raw --jobs 60 2>&1 | grep --line-buffered -v "Parallel(n_jobs\|Done .* tasks"

wait $P1
echo "✔ $(date)"
ls -la reports reports/figures
