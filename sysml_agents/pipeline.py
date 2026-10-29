"""Orchestration: parse -> 4 pillar agents in parallel -> validator -> synthesizer.

Every pillar must clear two gates before the synthesizer sees it:
  gate 1  automatic checks (validate.py, free): well formed, grounded, covered
  gate 2  the validator agent (validator.py, one call for all pillars): claims match the source
A pillar that fails a gate is re-run alone, with the failure as feedback; pillars that
passed are frozen and never re-run. After MAX_REDO re-runs a pillar keeps its best
attempt marked unvalidated, which the synthesizer and the explanations do not use.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import validator, views_text
from .agents import PILLAR_SPECS
from .agents.base import build_prompt, call_json
from .parser import parse_sysml
from .synthesizer import synthesize
from .validate import Validation, validate_pillar
from .views import build_views

PIPELINE_VERSION = 4
EMPTY_OUTPUT = {"summary": "", "elements": [], "relations": [], "findings": [], "details": {}}
BUDGET_ERROR = "run budget exhausted"


class Budget:
    """Hard limits for one analysis (Massoudi & Fuge 2026: unbounded agent loops crash on recursion or
    token limits). It counts the calls this run asks for (cached replies included, so the limit is the same
    on every rerun). The count is the run's own: the client is shared with other analyses and Guide questions,
    so its counters cannot be used."""

    def __init__(self, cfg):
        self.t0 = time.time()
        self.timeout_s, self.max_calls = cfg.run_timeout_s, cfg.run_max_calls
        self._n, self._lock = 0, threading.Lock()
        self.refused = False                      # a call was refused: the limit actually cut the run short

    def charge(self) -> None:
        with self._lock:
            self._n += 1

    def used(self) -> int:
        return self._n

    def ok(self) -> bool:
        ok = self.used() < self.max_calls and time.time() - self.t0 < self.timeout_s
        if not ok:
            self.refused = True
        return ok


def is_degraded(final: dict) -> bool:
    """A saved analysis that a healthy rerun could improve: the budget ran out, the validator could not be
    reached, or a pillar ended unvalidated (which includes a pillar whose model calls kept failing)."""
    pillars = final.get("pillars", {}).values()
    return bool(final.get("usage", {}).get("budget", {}).get("exhausted")
                or not final.get("validator", {}).get("available", True)
                or any(not p.get("validated") for p in pillars))


def make_llm(cfg):
    """The template's cached client for real runs, the offline mock otherwise."""
    from frother.llm import Cache, make_client
    if cfg.backend == "mock":
        from .mock import MockSysmlClient
        return MockSysmlClient(cfg, Cache(os.path.join(cfg.cache_dir, "llm_cache.sqlite")))
    return make_client(cfg)


def make_validator_llm(cfg, client):
    """The pillars' client when the validator shares its endpoint, otherwise its own."""
    vcfg = cfg.for_validator()
    return (client if cfg.validator_shares_endpoint() else make_llm(vcfg)), vcfg


def file_key(text: str, cfg) -> str:
    h = hashlib.sha256(json.dumps([text, cfg.backend, cfg.model, cfg.synth_model, cfg.validator_model,
                                   cfg.pass_threshold, PIPELINE_VERSION]).encode())
    return h.hexdigest()[:16]


# ==========================================================================
# gate 1: one pillar agent, re-run until its automatic score passes
# ==========================================================================

def _run_pillar_sync(client, cfg, index, spec, emit, feedback="", start=1, tries=None, reason="initial",
                     budget=None):
    attempts, best = [], None
    first_feedback = feedback                     # the validator's notes must survive a failed automatic check
    tries = tries or cfg.max_redo + 1
    for attempt in range(start, start + tries):
        if budget is not None and not budget.ok():
            rep = {**Validation(False, 0.0, error=BUDGET_ERROR).report(), "attempt": attempt, "seconds": 0.0,
                   "reason": reason}
            attempts.append(rep)
            emit("pillar_failed", {"pillar": spec.name, **rep, "will_retry": False})
            break
        emit("pillar_started", {"pillar": spec.name, "attempt": attempt, "reason": reason})
        if budget is not None:
            budget.charge()
        t0 = time.time()
        try:
            # a new seed per attempt, so the cache never replays a failed answer
            text = call_json(client, cfg, build_prompt(spec, index, attempt, feedback),
                             cfg.seed + 101 * attempt + sum(map(ord, spec.name)))
            v = validate_pillar(index, spec, text, cfg.pass_threshold)
        except RuntimeError as e:
            v = Validation(False, 0.0, error=f"LLM call failed: {e}")
        rep = {**v.report(), "attempt": attempt, "seconds": round(time.time() - t0, 1), "reason": reason}
        attempts.append(rep)
        if best is None or v.score > best.score:
            best = v
        emit("pillar_passed" if v.passed else "pillar_failed",
             {"pillar": spec.name, **rep, "will_retry": (not v.passed) and attempt < start + tries - 1})
        if v.passed:
            break
        feedback = "\n\n".join(f for f in (first_feedback, v.feedback(cfg.pass_threshold)) if f)
        reason = "automatic-check"
    if best is None:                              # the budget ran out before any try
        return {"auto_passed": False, "score": 0.0, "output": dict(EMPTY_OUTPUT), "attempts": attempts}
    return {"auto_passed": best.passed, "score": best.score, "output": best.output or dict(EMPTY_OUTPUT),
            "attempts": attempts}


# ==========================================================================
# gate 2: the validator, with selective redo of the pillars it rejects
# ==========================================================================

def _validator_stage(client, cfg, vclient, vcfg, index, views, pillars, emit, budget=None):
    """Mutates `pillars` in place; returns the validator's round log."""
    for p in pillars.values():
        p["semantic"] = {"checked": False, "verdict": "skipped", "issues": [], "history": [], "error": ""}
    pending = [n for n, p in pillars.items() if p["auto_passed"]]     # a failed pillar is not worth judging
    rounds = []
    for rnd in range(1, cfg.max_redo + 2):
        if not pending:
            break
        if budget is not None and not budget.ok():
            for n in pending:                  # unjudged pillars show as "auto only"; rejected ones stay rejected
                pillars[n]["semantic"]["error"] = BUDGET_ERROR
            rounds.append({"round": rnd, "pillars": list(pending), "seconds": 0.0, "error": BUDGET_ERROR,
                           "verdicts": {}})
            emit("validator_verdicts", {"round": rnd, "error": BUDGET_ERROR, "verdicts": {}})
            break
        emit("validator_started", {"round": rnd, "pillars": pending, "model": vcfg.model})
        if budget is not None:
            budget.charge()
        res = validator.review(vclient, vcfg, index, views, pillars, pending, rnd, cfg.seed + 7919 * rnd)
        rounds.append({"round": rnd, "pillars": list(pending), "seconds": res["seconds"],
                       "error": res["error"],
                       "verdicts": {n: {"verdict": v["verdict"], "issues": len(v["issues"])}
                                    for n, v in res["verdicts"].items()}})
        if res["error"]:                       # judge unavailable: keep gate-1 results, say so
            for n in pending:
                pillars[n]["semantic"]["error"] = res["error"]
            emit("validator_verdicts", {"round": rnd, "error": res["error"], "verdicts": {}})
            break
        redo = []
        for n in pending:
            v = res["verdicts"][n]
            sem = pillars[n]["semantic"]
            sem.update(checked=v["verdict"] != "skipped", verdict=v["verdict"], issues=v["issues"])
            sem["history"].append({"round": rnd, "verdict": v["verdict"], "issues": v["issues"]})
            if v["verdict"] == "revise":
                redo.append(n)
        emit("validator_verdicts", {"round": rnd, "error": "", "verdicts": {
            n: {"verdict": res["verdicts"][n]["verdict"], "issues": len(res["verdicts"][n]["issues"]),
                "will_redo": n in redo and rnd <= cfg.max_redo} for n in pending}})
        if not redo or rnd > cfg.max_redo:
            break                              # all clear, or out of redo budget: leave them rejected
        with ThreadPoolExecutor(max_workers=len(redo)) as pool:
            futs = {n: pool.submit(_run_pillar_sync, client, cfg, index, PILLAR_SPECS[n], emit,
                                   validator.feedback_for(pillars[n]["semantic"]["issues"]),
                                   len(pillars[n]["attempts"]) + 1, 2, "validator", budget) for n in redo}
            for n, f in futs.items():
                new = f.result()
                pillars[n]["attempts"] += new["attempts"]
                if new["auto_passed"]:         # a worse answer must not replace the rejected one
                    pillars[n].update(output=new["output"], score=new["score"], auto_passed=True)
                    # the new answer has not been judged yet; if no later round reaches it, it is unchecked
                    pillars[n]["semantic"].update(checked=False, verdict="skipped")
                else:
                    pillars[n]["auto_passed"] = False
        pending = [n for n in redo if pillars[n]["auto_passed"]]
    return rounds


def _finalize(pillars):
    for p in pillars.values():
        sem = p["semantic"]
        # validated = passed gate 1 AND the validator judged it and passed it. A pillar the validator never
        # judged (outage, budget, omitted from its reply) is "unchecked": shown, but not used as validated context.
        p["validated"] = bool(p["auto_passed"] and sem["checked"] and sem["verdict"] == "pass")
        p["unchecked"] = bool(p["auto_passed"] and not sem["checked"])


async def run_pipeline(text: str, filename: str, cfg, emit=lambda ev, data: None,
                       client=None, vclient=None, use_saved=True) -> dict:
    loop = asyncio.get_running_loop()
    events, t_start = [], time.time()

    def record(ev, data):                          # every event also goes to events.jsonl
        events.append({"t": round(time.time() - t_start, 3), "event": ev, **data})
        emit(ev, data)

    def emit_threadsafe(ev, data):
        loop.call_soon_threadsafe(record, ev, data)

    key = file_key(text, cfg)
    out_dir = os.path.join(cfg.results_dir, key)
    final_path = os.path.join(out_dir, "final.json")
    if use_saved and os.path.exists(final_path):
        with open(final_path, encoding="utf-8") as f:
            final = json.load(f)
        if not is_degraded(final):                 # a degraded result is worth a retry (model replies stay cached)
            emit("cached", {"key": key})
            return final

    # parsing and view building are CPU work: keep them off the event loop so other requests are served
    index = await asyncio.to_thread(parse_sysml, text)
    views = await asyncio.to_thread(build_views, index)
    await asyncio.to_thread(views_text.get, index, views)   # render the text views once, before the parallel calls
    record("parsed", {"stats": index.stats(), "warnings": index.warnings[:50]})
    if not index.elements:
        raise ValueError("No SysML v2 elements found in the file.")

    client = client or make_llm(cfg)
    vclient_, vcfg = (vclient, cfg.for_validator()) if vclient else make_validator_llm(cfg, client)
    clients = list({id(client): client, id(vclient_): vclient_}.values())
    calls0 = sum(c.n_calls for c in clients)
    cached0 = sum(c.n_cached for c in clients)
    t0 = time.time()
    budget = Budget(cfg)

    results = await asyncio.gather(*[
        asyncio.to_thread(_run_pillar_sync, client, cfg, index, spec, emit_threadsafe, budget=budget)
        for spec in PILLAR_SPECS.values()])
    pillars = dict(zip(PILLAR_SPECS.keys(), results))

    rounds = await asyncio.to_thread(_validator_stage, client, cfg, vclient_, vcfg, index, views,
                                     pillars, emit_threadsafe, budget)
    _finalize(pillars)

    synth = await asyncio.to_thread(synthesize, client, cfg, index, pillars, views["rule_checks"],
                                    cfg.seed, emit_threadsafe)
    await asyncio.sleep(0)            # flush threadsafe emits before the final event
    final = {"key": key, "filename": filename, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
             "model": cfg.model, "synth_model": cfg.synth_model, "threshold": cfg.pass_threshold,
             "validator": {"model": vcfg.model, "rounds": rounds,
                           "separate_model": vcfg.model != cfg.model,
                           "available": not any(r["error"] for r in rounds)},
             "index": index.to_dict(), "views": views, "pillars": pillars, "synthesis": synth,
             "usage": {"llm_calls": sum(c.n_calls for c in clients) - calls0,
                       "cached_calls": sum(c.n_cached for c in clients) - cached0,
                       "seconds": round(time.time() - t0, 1),
                       "attempts": {k: len(v["attempts"]) for k, v in pillars.items()},
                       "budget": {"max_calls": cfg.run_max_calls, "timeout_s": cfg.run_timeout_s,
                                  "exhausted": budget.refused}},
             "source": text}
    os.makedirs(out_dir, exist_ok=True)
    with open(final_path, "w", encoding="utf-8") as f:
        json.dump(final, f, indent=1)
    record("synth_done", {"key": key, "validated": synth["validated"], "score": synth["score"]})
    with open(os.path.join(out_dir, "events.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(e, default=str) + "\n" for e in events)
    return final


def load_final(cfg, key: str) -> dict | None:
    p = os.path.join(cfg.results_dir, os.path.basename(key), "final.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)
