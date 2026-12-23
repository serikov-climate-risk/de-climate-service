#!/usr/bin/env bash
# One array task per indicator: trend in R and map layers with CDO. Submit from the main folder: sbatch slurm/checks.sbatch
#SBATCH --job-name=klima-checks
#SBATCH --array=0-1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:20:00
#SBATCH --output=slurm/log_%A_%a.txt
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
KEYS=(hot_days air_temperature_mean); K=${KEYS[$SLURM_ARRAY_TASK_ID]}
echo "$(date -u +%FT%TZ) $K on $(hostname), job $SLURM_ARRAY_JOB_ID task $SLURM_ARRAY_TASK_ID"
Rscript r/trend.R "$K"
OUT="results/cdo_check_$K.csv" scripts/cdo_check.sh "$K"
