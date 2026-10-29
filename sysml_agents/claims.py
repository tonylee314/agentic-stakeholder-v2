"""Fact-check a stakeholder explanation, claim by claim (FActScore, Min et al. 2023; SysMEval, Jin et al. 2025).

A fluent answer can still be wrong (Wach et al. 2025), so a Guide answer is split into atomic claims and
each claim is judged against the model material by the validator model. The parser then has the last word on
relations it can see, and numbers that appear nowhere in the file are flagged. The result is a fact score:
supported / (supported + contradicted + unsupported); claims that are not about the model do not count.
Answers are flagged, never silently rewritten.
"""
from __future__ import annotations

import time

from . import prompting
from .agents.base import call_json, extract_json
from .validate import ground_ids
from .validator import REL_WORDS, negated, numeric_hints, relation_backed, relation_pairs

VERDICTS = ("supported", "contradicted", "unsupported", "irrelevant")
MAX_CLAIMS = 15

CLAIM_SCHEMA = """{
  "claims": [ {"text": "one atomic, checkable statement taken from the answer",
               "verdict": "supported | contradicted | unsupported | irrelevant",
               "ids": ["<element ids the claim is about>"],
               "evidence": "the line, fact or view entry that decides the verdict, or empty"} ]
}"""

RULES = f"""Rules:
- Split the ANSWER into at most {MAX_CLAIMS} atomic claims about the model: one fact each (an element exists, X is
  part of Y, X connects to Y, requirement R is satisfied by E, state S goes to T on event V, a value is N).
- "supported": the material states it. "contradicted": the material says otherwise. "unsupported": the material
  is silent, including typical values or behavior the file does not model. "irrelevant": not a claim about this
  model (advice, questions, general SysML teaching).
- Judge ONLY against the material above. Do not use outside knowledge."""


def build_prompt(index, answer: str) -> list[dict]:
    facts = [f"- {r.src} -{r.kind}-> {r.dst}" + (f" [{r.label}]" if r.label else "")
             for r in index.relations if r.resolved and r.kind not in ("typed_by", "import", "subsets")][:300]
    task = ("TASK: claims\n"
            f"You are the fact checker. Check the ANSWER below against the model material.\n\n"
            f"Return JSON of this shape:\n{CLAIM_SCHEMA}\n\n{RULES}\n\n"
            f"{prompting.views_block(index)}\n\n"
            "PARSER FACTS (relations read mechanically from the source):\n" + ("\n".join(facts) or "(none)")
            + f"\n\nANSWER TO CHECK:\n<<<ANSWER\n{answer}\nANSWER>>>")
    return prompting.messages(index, task)


def arbitrate(pairs, claim: dict) -> dict:
    """The parser sees every relation in the file: a relation claim it can confirm is supported."""
    ids = claim["ids"]
    text = claim["text"].lower()
    # a negated claim ("the lid is NOT connected to the jug") is never confirmed by the relation existing,
    # and a claim about one relation kind is only confirmed by that kind
    if (claim["verdict"] in ("unsupported", "contradicted") and len(ids) == 2 and any(w in text for w in REL_WORDS)
            and not negated(text)):
        a, b = ids
        if relation_backed(pairs, a, b, text):
            claim["verdict"] = "supported"
            claim["overruled"] = True
            claim["evidence"] = "the parser found this relation in the file"
    return claim


def summarize(claims: list[dict]) -> dict:
    counts = {v: sum(1 for c in claims if c["verdict"] == v) for v in VERDICTS}
    judged = counts["supported"] + counts["contradicted"] + counts["unsupported"]
    return {"counts": counts, "fact_score": round(counts["supported"] / judged, 3) if judged else None}


def check_claims(vclient, vcfg, index, answer: str, key_points=(), seed: int = 0) -> dict:
    text = "\n".join([answer] + [f"- {k}" for k in key_points]).strip()
    t0 = time.time()
    if not text:
        return {"claims": [], "counts": {v: 0 for v in VERDICTS}, "fact_score": None, "error": "", "seconds": 0.0}
    try:
        raw = extract_json(call_json(vclient, vcfg, build_prompt(index, text), seed, model=vcfg.model))
        items = raw.get("claims") or []
    except (RuntimeError, ValueError, AttributeError) as e:
        return {"claims": [], "counts": {v: 0 for v in VERDICTS}, "fact_score": None,
                "error": f"fact check unavailable: {str(e)[:200]}", "seconds": round(time.time() - t0, 1)}
    pairs, claims = relation_pairs(index), []
    for c in items[:MAX_CLAIMS]:
        if not isinstance(c, dict) or not str(c.get("text", "")).strip():
            continue
        verdict = str(c.get("verdict", "")).lower().strip()
        holder = {"ids": [x for x in (c.get("ids") or []) if isinstance(x, str)]}
        ground_ids(index, holder)
        claim = {"text": str(c["text"]).strip(), "verdict": verdict if verdict in VERDICTS else "unsupported",
                 "ids": [x for x in holder["ids"] if x in index.elements], "evidence": str(c.get("evidence") or "")}
        claim = arbitrate(pairs, claim)
        flags = numeric_hints(index, claim["text"], limit=3)
        if flags:
            claim["flags"] = flags
        claims.append(claim)
    return {"claims": claims, **summarize(claims), "error": "", "seconds": round(time.time() - t0, 1)}
