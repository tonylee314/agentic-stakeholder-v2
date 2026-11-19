"""Analyze one example file with a chosen model for the four pillars and the synthesizer, on the hosted ARC API.

The validator stays on claude-on-arc, so only the base model changes between runs. Replies are cached, and each
model has its own saved result (the model is part of the result key). Prints the result key.

    python run_model_variant.py --model claude-on-arc
    python run_model_variant.py --model gpt-oss-120b --file lawnmowerPackage.sysml
    python run_model_variant.py --model qwen2.5-14b --cluster      # needs the SSH tunnel on localhost:8000 and the job key in .env

Without --cluster the hosted endpoint and your personal key come from the validator entries in .env; no key is printed.
"""
import argparse
import asyncio
import os
import sys

from sysml_agents.config import load_config
from sysml_agents.pipeline import run_pipeline

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--file", default="milk_frother.sysml")
ap.add_argument("--validator", default="claude-on-arc")
ap.add_argument("--cluster", action="store_true", help="keep ARC_LLM_BASE_URL / ARC_LLM_API_KEY from .env (the vLLM job)")
a = ap.parse_args()

cfg = load_config()
hosted = cfg.for_validator()                       # hosted endpoint and personal key from .env
if not a.cluster:
    cfg.base_url, cfg.api_key = hosted.base_url, hosted.api_key
cfg.model = cfg.synth_model = a.model
cfg.validator_model = a.validator
cfg.validator_base_url, cfg.validator_api_key = hosted.base_url, hosted.api_key
cfg = cfg.resolve()

path = os.path.join("examples", os.path.basename(a.file))
with open(path, encoding="utf-8") as f:
    text = f.read()


def show(ev, data):
    if ev in ("pillar_started", "pillar_passed", "pillar_failed", "validator_started", "validator_verdicts", "synth_done"):
        print(ev, {k: data[k] for k in ("pillar", "attempt", "round", "score", "validated") if k in data}, flush=True)


final = asyncio.run(run_pipeline(text, os.path.basename(a.file), cfg, show))
ok = sum(1 for p in final["pillars"].values() if p["validated"])
print(f"key {final['key']}: pillar model {final['model']}, validator {final['validator']['model']}, "
      f"{ok}/4 pillars validated, {final['usage']['llm_calls']} calls ({final['usage']['cached_calls']} cached)")
sys.exit(0)
