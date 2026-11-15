# SysML Lens: ARC setup

Two ways to give SysML Lens a model on VT ARC. The hosted API is the default and needs no allocation. The self-hosted path spends
GPU time under the `ai4mbse` allocation. Settings are in the table in [README.md](../README.md).

## Hosted API (default)

- The hosted ARC API needs no Slurm job and no allocation. It is free for VT students, faculty and staff and rate-limited.
  ARC's docs: https://docs.arc.vt.edu/ai/011_llm_api_arc_vt_edu.html
- **Get a key:** sign in at https://llm.arc.vt.edu, then Settings, Account, API keys. Put it in `.env` as `ARC_LLM_API_KEY`. Never share it.
- **Base URL:** `https://llm-api.arc.vt.edu/api/v1`, as the ARC docs print it. The app also accepts it without `/v1` and adds
  `/v1/chat/completions` itself.
- **Model names change.** `python run_sysml.py check` reaches the endpoint, lists the models, and also checks the validator's endpoint
  when it differs.
- **8,000-token cap.** The hosted API caps a non-streaming response at 8,000 tokens, so `LLM_MAX_TOKENS` is 8000. At 4,000 the
  synthesizer's JSON was cut off.

**Hosted-only server.** `python serve_hosted.py [port]` runs SysML Lens on the hosted API with no cluster job and no SSH tunnel.
Pillars and synthesizer use `gpt-oss-120b` and the validator uses `claude-on-arc`; both are constants at the top of the script, and the
model settings in `.env` are ignored. It takes the endpoint and key from the validator entries in `.env` (`ARC_LLM_VALIDATOR_BASE_URL`,
`ARC_LLM_VALIDATOR_API_KEY`) and falls back to `ARC_LLM_BASE_URL` and `ARC_LLM_API_KEY` when those are empty. It never modifies `.env`
and never prints a key. The default port is 8090. To make it reachable from the same network, set `HOST=0.0.0.0` first
(PowerShell: `$env:HOST="0.0.0.0"; python serve_hosted.py`).

## Self-hosted vLLM under `ai4mbse`

To spend the `ai4mbse` allocation instead, serve a model yourself with `slurm/sysml_vllm.sh`. It carries `--account=ai4mbse` (the
template's `slurm/account.conf` is not touched), asks for one GPU on `l40s_normal_q` for 4 hours, and serves Qwen2.5-14B as `qwen2.5-14b`
on port 8000 with a 24,576-token context. `MODEL_PATH`, `SERVED_NAME`, `PORT` and `MAX_MODEL_LEN` can be overridden in the environment.
This path has been run end to end: pillars on the cluster job, reached through an SSH tunnel, produced full analyses.

Before the first job, run `quota` on Falcon to confirm the account name, and `sbatch --test-only slurm/sysml_vllm.sh` to confirm it is
accepted without queuing anything. `squeue -o "%i %a %P %T %N"` shows which account a job is charged to.

```
# on a Falcon login node, in this folder
sbatch slurm/sysml_vllm.sh
squeue -u $USER                          # note the NODE once the state is R
cat logs/sysml-vllm-<jobid>.log          # shows the node, port and API key; wait for "Application startup complete"

# on your laptop: forward the port (leave this window open)
ssh -L 8000:<NODE>:8000 <pid>@falcon1.arc.vt.edu
python run_sysml.py check                # after editing .env as below
```

`.env` for this mode (the app adds `/v1/...` itself, so leave it off):

```
ARC_LLM_BASE_URL=http://localhost:8000
ARC_LLM_API_KEY=<the API key printed in the job log>
ARC_LLM_MODEL=qwen2.5-14b
```

**Mixed setup.** Keep the validator on the hosted API while the pillars run on the cluster: leave the three lines above for the
pillars, and add `ARC_LLM_VALIDATOR_MODEL=claude-on-arc`, `ARC_LLM_VALIDATOR_BASE_URL` and `ARC_LLM_VALIDATOR_API_KEY` with your
personal key. The cluster job's key is different for every job; your personal key is not.

## Cluster job reminders

- Job ids and node names change every session, and a job ends after 4 hours. Resubmit for a new node and key.
- Run `scancel <jobid>` when you are done. A running job keeps using the allocation.
- Keep one terminal for `serve`, one for the SSH session and one for the tunnel. Restart `serve` after you paste a new job key into `.env`.
- The ARC account list on Falcon is `mediation_agents`, `roberthildebrand` and `ai4mbse`. The job's `--account=` line decides what is
  charged. The template's `slurm/account.conf` still says `theorizing_with_llms`; the instructor said `mediation_agents` for the
  design-fixation study. The Slurm and vLLM path for that study is in [README_ARC.md](../README_ARC.md).
