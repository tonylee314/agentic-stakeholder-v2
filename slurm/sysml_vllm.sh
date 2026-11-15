#!/bin/bash
# OPTIONAL: serve a model for SysML Lens on ARC GPUs, charged to the ai4mbse allocation.
# Only needed if you do NOT use the hosted API (llm-api.arc.vt.edu), which has no allocation.
#
#   sbatch slurm/sysml_vllm.sh          # on a Falcon login node
#   squeue -u $USER                     # find the node name once the job is RUNNING
#   cat logs/sysml-vllm-<jobid>.log     # prints the node, the port and the API key
#
# Then, on your laptop, tunnel the port and point .env at it (see docs/ARC_SETUP.md).
#SBATCH --job-name=sysml-vllm
#SBATCH --account=ai4mbse
#SBATCH --partition=l40s_normal_q
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=logs/sysml-vllm-%j.log
#SBATCH --error=logs/sysml-vllm-%j.log

set -uo pipefail
mkdir -p logs

# Same weights as slurm/models.tsv. Qwen2.5-14B fits one L40S and follows JSON instructions well.
MODEL_PATH="${MODEL_PATH:-/common/data/models/qwen--Qwen2.5-14B-Instruct}"
SERVED_NAME="${SERVED_NAME:-qwen2.5-14b}"
PORT="${PORT:-8000}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-24576}"      # the file + index prompt can reach ~10k tokens
API_KEY="sysml-$(hostname)-${SLURM_JOB_ID:-local}"

module reset 2>/dev/null
module load vLLM
trap 'pkill -P $$' EXIT INT TERM

echo "=================================================================="
echo "account  : ai4mbse   job: ${SLURM_JOB_ID:-local}"
echo "node     : $(hostname)   port: $PORT"
echo "model    : $SERVED_NAME  ($MODEL_PATH)"
echo "API key  : $API_KEY"
echo "started  : $(date -Is)"
echo "=================================================================="

vllm serve "$MODEL_PATH" --served-model-name "$SERVED_NAME" \
  --api-key "$API_KEY" --host 0.0.0.0 --port "$PORT" \
  --max-model-len "$MAX_MODEL_LEN" --gpu-memory-utilization 0.90
