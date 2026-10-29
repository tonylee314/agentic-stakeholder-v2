"""Pillar agent: one LLM call that explains one pillar of the model.

Every pillar agent receives the same uploaded file, plus the slice of the
parsed index that belongs to its pillar (so prompts stay small), and returns
strict JSON. The agent itself does not judge its answer; `validate.py` does.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .. import prompting, views_text
from ..prompting import MAX_SOURCE_CHARS  # noqa: F401  (re-exported for older imports)

MAX_COVER = 80            # cap on elements an agent must explain (keeps output under the token cap)

COMMON_SCHEMA = """{
  "summary": "3-5 sentences: what this pillar says about the system of interest (SOI)",
  "elements": [ {"id": "<exact id from ELEMENT INDEX>", "role": "short role label",
                 "explanation": "1-2 plain sentences: what it is and why it matters in operation"} ],
  "relations": [ {"src": "<id>", "dst": "<id>", "kind": "<relation kind>",
                  "explanation": "one sentence"} ],
  "findings": [ {"severity": "info|warning|issue", "text": "gap, risk or inconsistency",
                 "ids": ["<id>"]} ],
  "details": __DETAILS__
}"""

RULES = """Rules:
- Use ONLY ids that appear in ELEMENT INDEX, copied exactly. Never invent elements.
- "elements" must contain one entry for EVERY id listed under ELEMENTS TO COVER.
- "relations": at most 12, the ones most important for understanding operation.
- Write for an engineer who has not seen this model; no SysML jargon without a short gloss.
- Never state a number, limit or requirement the file does not contain, and do not add requirements or design
  constraints of your own (overspecification). If you assume something, write it as an assumption in "findings".
- Return a single JSON object and nothing else."""


@dataclass
class PillarSpec:
    name: str                     # requirements | structure | behavior | packages
    title: str
    focus: str                    # what to look for
    details_schema: str           # JSON sketch of the pillar-specific "details" block
    required_details: list = field(default_factory=list)   # details keys that must be non-empty


def _index_lines(index, ids):
    out = []
    for i in ids:
        e = index.elements[i]
        bits = [e.kind]
        if e.type:
            bits.append(f"type={'~' if e.conjugated else ''}{e.type}")
        if e.multiplicity:
            bits.append(f"[{e.multiplicity}]")
        if e.supers:
            bits.append("specializes=" + ",".join(e.supers))
        if e.direction:
            bits.append(e.direction)
        if e.value:
            bits.append(f"value={e.value[:60]}")
        if e.doc:
            bits.append(f'doc="{e.doc[:160]}"')
        out.append(f"- {i} | " + " | ".join(bits))
    return "\n".join(out)


def build_prompt(spec: PillarSpec, index, attempt: int, feedback: str = "") -> list[dict]:
    own = index.pillar_ids(spec.name)
    rels = [r for r in index.relations if r.resolved and
            (index.elements.get(r.src) and index.elements[r.src].pillar == spec.name
             or index.elements.get(r.dst) and index.elements[r.dst].pillar == spec.name
             or r.kind in {"requirements": ("satisfy", "verify"),
                           "structure": ("connect", "flow", "bind", "allocate"),
                           "behavior": ("transition", "succession", "performs", "exhibits"),
                           "packages": ("import", "dependency")}[spec.name])]
    context = sorted({x for r in rels for x in (r.src, r.dst)
                      if x in index.elements and x not in own})
    cover = index.pillar_ids(spec.name, key_only=True)[:MAX_COVER]

    role = (f"You are the {spec.title} analyst. Four analysts each cover one pillar (Requirements, Structure, "
            f"Behavior, Package organization) and a synthesizer merges your work, so stay inside your pillar.\n\n"
            f"Focus: {spec.focus}\n\n"
            f"Output JSON schema:\n{COMMON_SCHEMA.replace('__DETAILS__', spec.details_schema)}\n\n{RULES}")
    user = [f"TASK: pillar\nPILLAR: {spec.name}\nATTEMPT: {attempt}",
            role,
            f"PILLAR VIEW ({spec.name}, derived mechanically from the file):\n{views_text.get(index)[spec.name]}",
            "ELEMENT INDEX (this pillar):\n" + (_index_lines(index, own) or "(none)"),
            "ELEMENT INDEX (context from other pillars, cite only if needed):\n"
            + (_index_lines(index, context) or "(none)"),
            "RELATIONS:\n" + ("\n".join(f"- {r.src} -{r.kind}-> {r.dst}" + (f" [{r.label}]" if r.label else "")
                                        for r in rels[:150]) or "(none)"),
            "ELEMENTS TO COVER:\n" + ("\n".join(f"- {i}" for i in cover) or
                                      "(none: this model has nothing in this pillar; say so in the summary "
                                      "and add a finding)")]
    if feedback:
        user.append("VALIDATOR FEEDBACK ON YOUR PREVIOUS ANSWER (fix all of it and return the full JSON):\n"
                    + feedback)
    return prompting.messages(index, "\n\n".join(user))


def extract_json(text: str):
    """Parse the first JSON object in a completion (tolerates code fences / prose)."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    a, b = t.find("{"), t.rfind("}")
    if a >= 0 and b > a:
        return json.loads(t[a:b + 1])
    raise ValueError("no JSON object in completion")


def call_json(client, cfg, messages, seed, model=None):
    """One chat call in JSON mode; falls back to plain mode once if the server
    rejects response_format (some hosted models do)."""
    try:
        return client.chat(messages, seed, json_mode=cfg.json_mode, model=model)
    except RuntimeError as e:
        if cfg.json_mode and ("400" in str(e) or "422" in str(e)):
            cfg.json_mode = False
            return client.chat(messages, seed, json_mode=False, model=model)
        raise
