"""Configuration for the SysML v2 explainer. Values come from `.env`
(see `.env.example`); the field names mirror `frother.config.Config` so the
template's `frother.llm.make_client` can be used unchanged.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, replace

try:
    from dotenv import load_dotenv
except ImportError:                     # dotenv is optional; plain env vars still work
    load_dotenv = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _env(name, default=""):
    return os.environ.get(name, default)


@dataclass
class SysmlConfig:
    # ---- LLM endpoint (VT ARC hosted API is OpenAI-compatible) ---------------
    backend: str = "openai"                  # "openai" (ARC API / vLLM) or "mock" (offline test)
    base_url: str = "https://llm-api.arc.vt.edu/api"   # client appends /v1/chat/completions
    api_key: str = ""
    model: str = "gpt-oss-120b"              # pillar agents
    synth_model: str = ""                    # "" -> same as model
    answer_model: str = ""                   # Guide, Inspector and quiz answers; "" -> same as synth_model (not part of the analysis cache key)
    temperature: float = 0.2
    max_tokens: int = 8000                   # ARC caps non-streaming requests at 8000
    timeout_s: float = 300.0
    max_retries: int = 3                     # HTTP-level retries inside the template client
    json_mode: bool = True                   # send response_format=json_object
    chat_kwargs: str = ""                    # vLLM chat_template_kwargs JSON, usually empty for ARC

    # ---- validator agent (independent semantic gate; ideally a different model) --
    validator_model: str = ""                # "" -> same as model
    validator_base_url: str = ""             # "" -> same endpoint as the pillar agents
    validator_api_key: str = ""              # "" -> same key as the pillar agents

    # ---- validation ------------------------------------------------------------
    pass_threshold: float = 0.8              # automatic-check score a pillar needs
    max_redo: int = 2                        # re-runs allowed for a failing pillar
    claim_check: bool = True                 # fact-check every Guide answer (+1 call per answer)
    run_timeout_s: float = 900.0             # hard limit on one analysis; stops redos when reached
    run_max_calls: int = 24                  # model-call budget for one analysis (clean run uses 6)
    report_notes: bool = False               # Final Report: add the short model-written notes (2 calls per role)

    # ---- paths / server ----------------------------------------------------------
    cache_dir: str = os.path.join(ROOT, "cache_sysml")
    results_dir: str = os.path.join(ROOT, "results_sysml")
    host: str = "127.0.0.1"
    port: int = 8080
    seed: int = 20261027

    # unused by this app but read by frother.llm
    embed_model: str = ""
    embed_base_url: str = ""

    def resolve(self):
        if not self.synth_model:
            self.synth_model = self.model
        if not self.answer_model:
            self.answer_model = self.synth_model
        if not self.validator_model:
            self.validator_model = self.model
        self.base_url = _norm_url(self.base_url)
        self.validator_base_url = _norm_url(self.validator_base_url)
        os.makedirs(self.cache_dir, exist_ok=True)
        os.makedirs(self.results_dir, exist_ok=True)
        return self

    def for_validator(self) -> "SysmlConfig":
        """A copy aimed at the validator's model and endpoint (judging is deterministic: temperature 0)."""
        c = replace(self, temperature=0.0)
        c.model = c.synth_model = c.answer_model = self.validator_model or self.model
        if self.validator_base_url:
            c.base_url = self.validator_base_url
        if self.validator_api_key:
            c.api_key = self.validator_api_key
        return c.resolve()

    def validator_shares_endpoint(self) -> bool:
        v = self.for_validator()
        return v.base_url == self.base_url and v.api_key == self.api_key


def _norm_url(u: str) -> str:
    u = u.rstrip("/")
    return u[:-3] if u.endswith("/v1") else u      # accept the URL exactly as ARC docs print it


def load_config(env_file: str | None = None) -> SysmlConfig:
    if load_dotenv:
        load_dotenv(env_file or os.path.join(ROOT, ".env"))
    c = SysmlConfig()
    c.backend = _env("LLM_BACKEND", c.backend)
    c.base_url = _env("ARC_LLM_BASE_URL", c.base_url)
    c.api_key = _env("ARC_LLM_API_KEY", c.api_key)
    c.model = _env("ARC_LLM_MODEL", c.model)
    c.synth_model = _env("ARC_LLM_SYNTH_MODEL", c.synth_model)
    c.answer_model = _env("ARC_LLM_ANSWER_MODEL", c.answer_model)
    c.validator_model = _env("ARC_LLM_VALIDATOR_MODEL", c.validator_model)
    c.validator_base_url = _env("ARC_LLM_VALIDATOR_BASE_URL", c.validator_base_url)
    c.validator_api_key = _env("ARC_LLM_VALIDATOR_API_KEY", c.validator_api_key)
    if "REPLACE_ME" in c.validator_api_key:      # unfilled template value counts as unset
        c.validator_api_key = ""
    c.temperature = float(_env("LLM_TEMPERATURE", c.temperature))
    c.max_tokens = int(_env("LLM_MAX_TOKENS", c.max_tokens))
    c.json_mode = _env("LLM_JSON_MODE", "1") not in ("0", "false", "False")
    c.chat_kwargs = _env("LLM_CHAT_KWARGS", c.chat_kwargs)
    c.pass_threshold = float(_env("PASS_THRESHOLD", c.pass_threshold))
    c.max_redo = int(_env("MAX_REDO", c.max_redo))
    c.claim_check = _env("CLAIM_CHECK", "1") not in ("0", "false", "False")
    c.run_timeout_s = float(_env("RUN_TIMEOUT_S", c.run_timeout_s))
    c.run_max_calls = int(_env("RUN_MAX_CALLS", c.run_max_calls))
    c.report_notes = _env("SYSML_REPORT_NOTES", "").strip().lower() in ("1", "true", "yes")
    c.host = _env("HOST", c.host)
    c.port = int(_env("PORT", c.port))
    return c.resolve()
