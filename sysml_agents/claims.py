"""Fact-check a stakeholder explanation, claim by claim (FActScore, Min et al. 2023; SysMEval, Jin et al. 2025).

A fluent answer can still be wrong (Wach et al. 2025), so a Guide answer is split into atomic claims and
each claim is judged against the model material by the validator model. The parser then has the last word on
relations it can see, and numbers that appear nowhere in the file are flagged. The result is a fact score:
supported / (supported + contradicted + unsupported); claims that are not about the model do not count.
Answers are flagged, never silently rewritten.
"""
from __future__ import annotations

import json
import re
import time

from . import prompting
from .agents.base import call_json, extract_json
from .synthesizer import plain_name
from .validate import ground_ids
from .validator import REL_WORDS, negated, numeric_hints, relation_backed, relation_pairs

VERDICTS = ("supported", "contradicted", "unsupported", "irrelevant")
MAX_CLAIMS = 15

CLAIM_SCHEMA = """{
  "claims": [ {"text": "one atomic, checkable statement taken from the answer, in plain words",
               "quote": "the exact words in the ANSWER that make this claim, copied character for character (a phrase or one sentence)",
               "verdict": "supported | contradicted | unsupported | irrelevant",
               "ids": ["<element ids the claim is about>"],
               "evidence": "one plain-language sentence, at most 25 words, saying what the file shows; or empty",
               "line": <the source line number that decides the verdict, or null>} ]
}"""

RULES = f"""Rules:
- Split the ANSWER into at most {MAX_CLAIMS} atomic claims about the model: one fact each (an element exists, X is
  part of Y, X connects to Y, requirement R is satisfied by E, state S goes to T on event V, a value is N).
- "supported": the material states it. "contradicted": the material says otherwise. "unsupported": the material
  is silent, including typical values or behavior the file does not model. "irrelevant": not a claim about this
  model (advice, questions, general SysML teaching).
- Judge ONLY against the material above. Do not use outside knowledge.
- Write "text" and "evidence" for a non-modeler: everyday words, element short names only (Jug, not Model::Structure::Jug,
  and never "::"), no SysML code, no keywords such as "part def" or "attribute def", no quoted source text. Put the
  source line in "line" instead."""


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
        claim = {"text": plain_name(str(c["text"]).strip()), "verdict": verdict if verdict in VERDICTS else "unsupported",
                 "ids": [x for x in holder["ids"] if x in index.elements], "evidence": plain_name(str(c.get("evidence") or ""))}
        quote = str(c.get("quote") or "").strip()
        if quote and quote in text:                           # only an exact quote can be marked in the answer
            claim["quote"] = quote
        line = c.get("line")
        if isinstance(line, int) and 0 < line <= index.source.count("\n") + 1:
            claim["line"] = line
        claim = arbitrate(pairs, claim)
        flags = numeric_hints(index, claim["text"], limit=3)
        if flags:
            claim["flags"] = flags
        claims.append(claim)
    return {"claims": claims, **summarize(claims), "error": "", "seconds": round(time.time() - t0, 1)}


# ==========================================================================
# automatic correction of contradicted claims (shown, never silent)
# ==========================================================================

FIX_SCHEMA = """{
  "fixes": [ {"before": "the exact wrong words, copied character for character from the ANSWER or a KEY POINT: the shortest phrase that is wrong",
              "after": "the replacement words (same style, plain language); empty to delete the words",
              "why": "one plain sentence: what the file says instead"} ]
}"""


def _overlaps(a: str, b: str) -> bool:
    return bool(a and b) and (a in b or b in a)


def correct_answer(client, cfg, index, answer: str, key_points, claims: list[dict], seed: int = 0) -> dict | None:
    """Fix an answer's contradicted claims by targeted replacements. The model proposes `before -> after` pairs; a pair is
    applied only when `before` is verbatim in the answer (or a key point) and overlaps the words the fact check flagged, so
    every other sentence stays exactly as written. Returns None when nothing is contradicted, nothing could be applied, or
    the call fails. The GUI shows the correction and the original (answers are corrected visibly, never silently)."""
    bad = [c for c in claims if c["verdict"] == "contradicted"]
    if not bad or not answer.strip():
        return None
    quotes = [c["quote"] for c in bad if c.get("quote")]
    loose = any(not c.get("quote") for c in bad)          # a flagged claim without a quote: accept any verbatim fix, one per such claim
    errors = [{"claim": c["text"], "words_in_answer": c.get("quote", ""), "what_the_file_shows": c["evidence"]} for c in bad]
    task = ("TASK: correct\nAn independent fact check found statements in the ANSWER that the model file contradicts. For each "
            "ERROR, give the exact wrong words and their replacement, using the material above. Change nothing else: do not "
            "touch correct sentences, do not rephrase, do not add new facts beyond what fixes the error. Name elements by "
            "their short name only.\n"
            f"Return one JSON object:\n{FIX_SCHEMA}\n\n"
            f"ERRORS:\n{json.dumps(errors, indent=1)}\n\nKEY POINTS:\n{json.dumps(list(key_points), indent=1)}\n\n"
            f"ANSWER:\n<<<ANSWER\n{answer}\nANSWER>>>")
    try:
        out = extract_json(call_json(client, cfg, prompting.messages(index, task), seed,
                                     model=getattr(cfg, "answer_model", "") or cfg.synth_model))
    except (RuntimeError, ValueError):
        return None
    new, kp, fixes = answer, list(key_points), []
    budget = sum(1 for c in bad if not c.get("quote"))
    for f in (out.get("fixes") or []) if isinstance(out, dict) else []:
        if not isinstance(f, dict):
            continue
        before, after = str(f.get("before") or "").strip(), str(f.get("after") or "").strip()
        if not before or before == after:
            continue
        hit = any(_overlaps(before, q) for q in quotes)
        if not hit and loose and budget > 0:
            hit, budget = True, budget - 1
        if not hit:
            continue                                       # a change to words the fact check did not flag is refused
        after = plain_name(after)
        if before in new:
            new = new.replace(before, after, 1)
        elif any(before in k for k in kp):
            kp = [k.replace(before, after, 1) if before in k else k for k in kp]
        else:
            continue
        fixes.append({"before": before, "after": after, "why": plain_name(str(f.get("why") or "").strip())})
    if not fixes:
        return None
    new = re.sub(r"[ \t]{2,}", " ", new).replace(" .", ".").strip()     # a deleted phrase leaves no double space
    return {"answer": new, "key_points": [k for k in kp if k.strip()], "fixes": fixes}
