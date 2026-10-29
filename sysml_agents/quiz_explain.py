"""A short, model-written explanation of a wrong quiz answer, grounded in the parser's evidence.

The quiz itself needs no model: the parser gives the right answer and the evidence for every choice. This is the one
optional call, made only when a learner asks for more detail after a wrong answer. It may only use that evidence.
"""
from __future__ import annotations

import json

from . import prompting
from .agents.base import call_json, extract_json

SCHEMA = '{"explanation": "plain text, at most 110 words"}'


def explain_wrong(client, cfg, index, q: dict, picked_key: str) -> str:
    """One call. `q` is evalset.quiz_item(...) output; returns the explanation text."""
    picked = next(c for c in q["choices"] if c["key"] == picked_key)
    right = next(c for c in q["choices"] if c["key"] == q["correct_key"])
    evidence = [{"choice": c["label"], "is_correct": c["correct"], "what_the_file_says": c["note"],
                 "line": c["line"], "source_line": c["source_line"]} for c in q["choices"]]
    task = (f"TASK: quiz_explain\nQUESTION: {q['question']}\nPICKED: {picked['label']}\nCORRECT: {right['label']}\n\n"
            "A learner answered a quiz question about this model and picked a wrong answer. Explain, in plain language, "
            "why that choice is wrong and how to find the right answer in the file (which line to look at). Use ONLY the "
            "EVIDENCE below; do not add facts about the system. Do not repeat the question. "
            f"Return one JSON object:\n{SCHEMA}\n\nEVIDENCE (read mechanically from the file):\n{json.dumps(evidence, indent=1)}")
    text = call_json(client, cfg, prompting.messages(index, task), cfg.seed + 41, model=cfg.synth_model)
    try:
        out = extract_json(text)
        return str(out.get("explanation") or "").strip() or text.strip()
    except ValueError:
        return text.strip()
