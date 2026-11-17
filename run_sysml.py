#!/usr/bin/env python3
"""SysML v2 explainer: 4 pillar agents + synthesizer + web GUI.

    python run_sysml.py check                       # is the ARC LLM API reachable with my key?
    python run_sysml.py serve                       # web GUI at http://127.0.0.1:8080
    python run_sysml.py analyze examples/milk_frother.sysml   # CLI run, writes results_sysml/<key>/final.json
    python run_sysml.py parse examples/milk_frother.sysml     # parser only, no LLM
    python run_sysml.py analyze FILE --mock          # offline run with the fake LLM
    python run_sysml.py eval FILE --condition text   # verified Q&A vs ground truth (text | views | both | all)
    python run_sysml.py report FILE --role all       # Final Report per role from a saved analysis (--mock, --out DIR, --notes, --docx)

Settings come from .env (copy .env.example).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from sysml_agents.config import load_config


def report_command(cfg, a, text):
    """Write <name>_<role>.md and .json (and .docx with --docx) for a file that `analyze` has already processed (or, with
    --mock, run the mock analysis first). The text comes from the role templates and costs no model call; with --notes
    the notes and the claim check are cached model calls, and without a complete names file so are the plain names."""
    import os
    from sysml_agents.parser import parse_sysml
    from sysml_agents.pipeline import file_key, load_final, make_llm, make_validator_llm, run_pipeline
    from sysml_agents.report import ROLES, build_report

    final = load_final(cfg, file_key(text, cfg))
    if not final and cfg.backend == "mock":
        final = asyncio.run(run_pipeline(text, a.file, cfg))
    if not final:
        print(f"No saved analysis for {a.file} with these settings. Run `python run_sysml.py analyze {a.file}` first.")
        sys.exit(1)
    index = parse_sysml(final["source"])
    client = make_llm(cfg)
    vclient, vcfg = make_validator_llm(cfg, client)
    out_dir = a.out or os.path.join(cfg.results_dir, final["key"])
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.file))[0]
    for role in (ROLES if a.role == "all" else [a.role]):
        rep = build_report(client, vclient, cfg, vcfg, index, final, role, with_notes=True if getattr(a, "notes", False) else None)
        base = os.path.join(out_dir, f"{stem}_{role}")
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(rep["markdown"])
        with open(base + ".json", "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=1)
        if getattr(a, "docx", False):
            from sysml_agents.report_docx import build_docx
            with open(base + ".docx", "wb") as f:
                f.write(build_docx(rep))
        t = rep["trust"]
        err = rep["checks"]["template_error"] or rep["checks"]["notes_error"]
        print(f"{role:10} fact score {t['fact_check']['fact_score']}  parser share {t['statements']['parser_share']}  "
              f"model calls {rep['usage']['model_calls']}  {('NOTE ' + err) if err else ''}")
        print(f"           wrote {base}.md and .json" + (" and .docx" if getattr(a, "docx", False) else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["check", "serve", "analyze", "parse", "eval", "report"])
    p.add_argument("file", nargs="?")
    p.add_argument("--condition", default="text", choices=["text", "views", "both", "all"],
                   help="eval: what the model is given")
    p.add_argument("--n", type=int, default=30, help="eval: number of questions (stratified by kind)")
    p.add_argument("--role", default="all", choices=["mechanical", "pm", "se", "all"], help="report: which role")
    p.add_argument("--out", help="report: folder for <name>_<role>.md and .json (default: the analysis folder)")
    p.add_argument("--notes", action="store_true", help="report: add the short notes written by the model (off by default)")
    p.add_argument("--docx", action="store_true", help="report: also write <name>_<role>.docx (captions only, no figure images)")
    p.add_argument("--mock", action="store_true", help="offline fake LLM (no API key needed)")
    p.add_argument("--fresh", action="store_true", help="ignore a saved result for this file")
    p.add_argument("--threshold", type=float, help="override PASS_THRESHOLD")
    p.add_argument("--port", type=int)
    a = p.parse_args()
    cfg = load_config()
    if a.mock:
        cfg.backend = "mock"
    if a.threshold is not None:
        cfg.pass_threshold = a.threshold
    if a.port:
        cfg.port = a.port

    if a.command == "check":
        from frother.llm import check_endpoint
        if cfg.backend == "mock":
            print("mock backend: no endpoint to check")
            return
        if not cfg.api_key or "REPLACE" in cfg.api_key:
            print("ERROR: ARC_LLM_API_KEY is not set. Copy .env.example to .env and add your key.")
            sys.exit(1)
        msg = check_endpoint(cfg)
        print(msg)
        if msg.startswith("ERROR"):
            sys.exit(1)
        if cfg.model not in msg:
            print(f"WARNING: model '{cfg.model}' is not in that list; set ARC_LLM_MODEL in .env.")
        vcfg = cfg.for_validator()
        print(f"\nvalidator: {vcfg.model} (separate model: {vcfg.model != cfg.model})")
        if not cfg.validator_shares_endpoint():
            if not vcfg.api_key or "REPLACE" in vcfg.api_key:
                print("ERROR: ARC_LLM_VALIDATOR_API_KEY is not set in .env.")
                sys.exit(1)
            vmsg = check_endpoint(vcfg)
            print(vmsg)
            if vmsg.startswith("ERROR"):
                sys.exit(1)
            vm = vmsg.split(":", 1)[-1]
            if vcfg.model not in [m.strip() for m in vm.split(",")]:
                print(f"WARNING: validator model '{vcfg.model}' is not in that list.")
        elif vcfg.model not in msg:
            print(f"WARNING: validator model '{vcfg.model}' is not in the list above.")
        if vcfg.model == cfg.model:
            print("NOTE: the validator uses the same model as the pillars; a different model catches more.")
        return

    if a.command == "serve":
        import uvicorn
        from sysml_agents.server import create_app
        print(f"SysML explainer on http://{cfg.host}:{cfg.port}  (backend={cfg.backend}, model={cfg.model})")
        uvicorn.run(create_app(cfg), host=cfg.host, port=cfg.port, log_level="warning")
        return

    if not a.file:
        p.error(f"{a.command} needs a .sysml file")
    with open(a.file, encoding="utf-8") as f:
        text = f.read()

    if a.command == "parse":
        from sysml_agents.parser import parse_sysml
        idx = parse_sysml(text)
        print(json.dumps(idx.stats(), indent=1))
        for w in idx.warnings:
            print("  warning:", w)
        return

    if a.command == "eval":
        from sysml_agents.evaluate import run as run_eval
        res = run_eval(cfg, a.file, a.condition, a.n)
        print(f"{res['items']} verified questions, model {res['model']}")
        for cond, s in res["conditions"].items():
            print(f"\n  [{cond}] accuracy {s['accuracy']}  (lenient {s.get('lenient_accuracy')}; text-and-diagram comparable: "
                  f"{s['comparable_text_and_diagram']}, invented ids: {s['invented_ids']}, errors: {s['errors']})")
            for k, v in s["by_kind"].items():
                print(f"      {k:12} {v}")
        print(f"\nper-question logs in {res['out_dir']}")
        return

    if a.command == "report":
        return report_command(cfg, a, text)

    from sysml_agents.pipeline import run_pipeline

    def emit(ev, data):
        if ev.startswith("pillar_") and ev != "pillar_started":
            print(f"  [{data['pillar']:12}] attempt {data['attempt']}: score {data['score']:.2f} "
                  f"(ground {data['grounding']:.2f}, cover {data['coverage']:.2f}) "
                  f"{'PASS' if ev == 'pillar_passed' else 'FAIL' + (' -> redo' if data['will_retry'] else '')}"
                  + (f"  {data['error']}" if data.get("error") else ""))
        elif ev == "validator_verdicts":
            print("  [validator   ] round %d: %s" % (data["round"], data["error"] or ", ".join(
                f"{k}={v['verdict']}({v['issues']})" for k, v in data["verdicts"].items())))
        elif ev in ("parsed", "cached", "synth_scored", "synth_done"):
            print(f"  {ev}: " + json.dumps({k: v for k, v in data.items() if k != "warnings"})[:200])

    final = asyncio.run(run_pipeline(text, a.file, cfg, emit, use_saved=not a.fresh))
    print(f"\nwrote {cfg.results_dir}/{final['key']}/final.json   usage: {final['usage']}")


if __name__ == "__main__":
    main()
