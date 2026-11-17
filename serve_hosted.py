"""Serve SysML Lens on the hosted VT ARC API only: no cluster job, no SSH tunnel, no allocation used.

Pillars and synthesizer run on gpt-oss-120b, Guide/Inspector/quiz answers on gpt-oss-120b-thinking-low, the validator on claude-on-arc. The key is read from the
validator's entry in .env (ARC_LLM_VALIDATOR_API_KEY); .env itself is not modified and no key is printed.

    python serve_hosted.py [port]                     # this computer only (default port 8090)
    $env:HOST="0.0.0.0"; python serve_hosted.py       # PowerShell: reachable from the same network
"""
import sys

import uvicorn

from sysml_agents.config import load_config
from sysml_agents.server import create_app

PILLAR_MODEL, ANSWER_MODEL, VALIDATOR_MODEL = "gpt-oss-120b", "gpt-oss-120b-thinking-low", "claude-on-arc"

cfg = load_config()
hosted = cfg.for_validator()                       # the hosted endpoint and personal key from .env
cfg.base_url, cfg.api_key = hosted.base_url, hosted.api_key
cfg.model = cfg.synth_model = PILLAR_MODEL
cfg.answer_model = ANSWER_MODEL                    # Guide, Inspector and quiz answers: the quicker variant
cfg.validator_model, cfg.validator_base_url, cfg.validator_api_key = VALIDATOR_MODEL, "", ""
cfg.port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
cfg = cfg.resolve()
print(f"SysML Lens (hosted): pillars {cfg.model}, answers {cfg.answer_model}, validator {cfg.for_validator().model}, "
      f"http://{'localhost' if cfg.host in ('127.0.0.1', '0.0.0.0') else cfg.host}:{cfg.port}", flush=True)
uvicorn.run(create_app(cfg), host=cfg.host, port=cfg.port, log_level="warning")
