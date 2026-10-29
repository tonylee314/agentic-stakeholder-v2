"""Level-1 evaluation: does the model answer verified questions about the file correctly?

    python run_sysml.py eval examples/milk_frother.sysml --condition text
    python run_sysml.py eval examples/milk_frother.sysml --condition views
    python run_sysml.py eval examples/milk_frother.sysml --condition all --n 30

Conditions (what the model is given; sysml-bench compared input representations the same way):
  text   the raw SysML v2 file only
  views  the mechanically rendered views only (overview + requirements/structure/behavior/packages)
  both   file and views
Every answer is scored against parser ground truth (evalset.score) and written as JSON lines.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from . import evalset, prompting
from .agents.base import call_json, extract_json
from .parser import parse_sysml
from .views import build_views

CONDITIONS = ("text", "views", "both")

QA_INSTRUCTIONS = """Answer the QUESTION from the model material above only.
Return JSON: {"answer_ids": ["<exact element ids from the material>"], "answer_text": "short answer", "abstain": false}
- If the answer is that nothing in the model does it, return an empty "answer_ids" and say "none".
- If the material does not contain the answer at all, set "abstain": true and say so in "answer_text".
- Do not guess typical values."""


def qa_messages(index, question: str, condition: str) -> list[dict]:
    task = f"TASK: qa\nQUESTION: {question}\n\n{QA_INSTRUCTIONS}"
    if condition == "text":
        return prompting.messages(index, task, source=True, overview=False)
    views = prompting.views_block(index)
    return prompting.messages(index, f"{views}\n\n{task}", source=condition == "both", overview=True)


def ask(client, cfg, index, item, condition: str) -> dict:
    t0 = time.time()
    try:
        resp = extract_json(call_json(client, cfg, qa_messages(index, item.question, condition), cfg.seed + 5,
                                      model=cfg.model))
        if not isinstance(resp, dict):
            raise ValueError("answer was not a JSON object")
        err = ""
    except (RuntimeError, ValueError) as e:
        resp, err = {}, str(e)[:200]
    sc = evalset.score(item, resp, index)
    return {**item.public(), "condition": condition, "response": resp, "error": err,
            "seconds": round(time.time() - t0, 2), **sc}


def summarize(rows: list[dict]) -> dict:
    def mean(rs, key="score"):
        return round(sum(r.get(key, r["score"]) for r in rs) / len(rs), 3) if rs else None
    by_kind, by_cat = defaultdict(list), defaultdict(list)
    for r in rows:
        by_kind[r["kind"]].append(r)
        by_cat[r["category"]].append(r)
    both_ok = [r for r in rows if r["text_ok"] and r["diagram_ok"]]
    return {"n": len(rows), "accuracy": mean(rows), "lenient_accuracy": mean(rows, "lenient"), "by_category": {k: mean(v) for k, v in sorted(by_cat.items())},
            "by_kind": {k: mean(v) for k, v in sorted(by_kind.items())},
            "comparable_text_and_diagram": mean(both_ok), "invented_ids": sum(len(r["invented"]) for r in rows),
            "errors": sum(1 for r in rows if r["error"])}


def run(cfg, path: str, condition: str = "text", n: int | None = 30, client=None, workers: int = 4) -> dict:
    from .pipeline import make_llm
    with open(path, encoding="utf-8") as f:
        index = parse_sysml(f.read())
    views = build_views(index)
    items = evalset.select(evalset.build_items(index, views), n=n)
    client = client or make_llm(cfg)
    conds = CONDITIONS if condition == "all" else (condition,)
    out_dir = os.path.join(cfg.results_dir, "eval")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    model = re.sub(r"[^\w.-]", "_", cfg.model)
    summaries = {}
    for cond in conds:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(lambda it: ask(client, cfg, index, it, cond), items))
        base = os.path.join(out_dir, f"{stem}-{cond}-{model}")
        with open(base + ".jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, default=str) + "\n" for r in rows)
        summaries[cond] = summarize(rows)
        with open(base + ".summary.json", "w", encoding="utf-8") as f:
            json.dump({"file": path, "condition": cond, "model": cfg.model, **summaries[cond]}, f, indent=1)
    return {"file": path, "model": cfg.model, "items": len(items), "conditions": summaries, "out_dir": out_dir}
