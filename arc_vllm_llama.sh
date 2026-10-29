#!/bin/bash
# OPTIONAL: run the agent experiments on ARC instead of your laptop.
# Serves Llama-3.1-8B-Instruct (bf16) on one L40S. Edit the EDIT lines, then: sbatch arc_vllm_llama.sh
#SBATCH --job-name=vllm-llama
#SBATCH --account=EDIT_YOUR_ACCOUNT
#SBATCH --partition=l40s_normal_q
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=vllm-llama.log

API_KEY=EDIT_MAKE_UP_A_PASSWORD
module purge
module load vLLM
trap 'pkill -P $$' EXIT INT TERM
echo "node: $(hostname)   started: $(date)"
# Two servers on one GPU: the chat model on 8000 and the embedding model on 8001.
vllm serve /common/data/models/unsloth--Qwen3-Embedding-4B --served-model-name qwen3-embedding:4b \
  --api-key "$API_KEY" --port 8001 --host 0.0.0.0 --task embed --gpu-memory-utilization 0.15 &
sleep 90
vllm serve /common/data/models/meta-llama--Llama-3.1-8B-Instruct --served-model-name llama-3.1-8b-instruct \
  --api-key "$API_KEY" --port 8000 --host 0.0.0.0 --max-model-len 8192 --gpu-memory-utilization 0.70
