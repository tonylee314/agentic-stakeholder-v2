"""Validator agent: the independent semantic gate between the pillars and the synthesizer.

Gate 1 (validate.py, free) proves an answer is well formed and grounded: ids exist,
key elements are covered. It cannot tell whether an explanation is *true*.
Gate 2 (this module, one LLM call for all pillars under review) reads the original
file next to the pillar outputs and rejects claims the source does not support.
Run it on a different model than the pillars, so they do not share blind spots.
"""
from __future__ import annotations

import json
import re
import time

from . import prompting
from .agents.base import call_json, extract_json
from .validate import ground_ids

VERDICT_SCHEMA = """{
  "verdicts": {
    "<pillar name>": {
      "verdict": "pass | revise",
      "issues": [ {"severity": "major | minor",
                   "claim": "the claim, quoted or paraphrased in one line",
                   "ids": ["<element id>"],
                   "problem": "what the source or the parser facts actually say"} ]
    }
  }
}"""

RULES = """Rules:
- Judge ONLY against SOURCE and PARSER FACTS. Do not use outside knowledge about the domain.
- "major" = a claim the source contradicts or does not support: an invented connection, behavior,
  requirement status, equation meaning, interface content or wrong SOI; or an important element
  described as something it is not.
- Also "major" (Wach et al. 2025): a number, unit or limit that is not in the file; an assumption stated as
  if it were modeled; a requirement or design constraint the analyst added that the file does not contain.
- "minor" = vague, redundant or clumsy wording. Minor issues never justify "revise".
- Keep the reply short (a long reply can be cut off, and then nothing is checked): report EVERY major issue, but
  at most 2 minor issues per pillar, and keep each "problem" under 30 words. Skip wording nitpicks.
- verdict "revise" if and only if there is at least one major issue. Otherwise "pass".
- PARSER FACTS list every relation in the file. If a claimed relation is listed there, it exists: never
  report it. Compare each element explanation with that element's declaration in ELEMENT FACTS and SOURCE.
- Check EVERY pillar under review and return a verdict for each. Return one JSON object only."""


def _short(i):
    return str(i).split("::")[-1]


RETRIES, RETRY_WAIT_S = 1, 15      # one more try after a failed or unusable validator reply
CHECKED_KINDS = {"satisfy", "verify", "connect", "flow", "transition", "succession", "bind"}
DIRECTED_KINDS = {"satisfy", "verify", "flow", "transition", "succession"}


def relation_pairs(index) -> set:
    """(src, dst, kind) for every resolved relation, also at usage level and at owner level,
    so a claim about parts is backed when the parser saw the relation between their ports."""
    pairs = set()
    for r in index.relations:
        if not r.resolved:
            continue
        pairs.add((r.src, r.dst, r.kind))
        if r.src_part and r.dst_part:
            pairs.add((r.src_part, r.dst_part, r.kind))
        a, b = index.elements.get(r.src), index.elements.get(r.dst)
        if a and b and a.parent and b.parent:
            pairs.add((a.parent, b.parent, r.kind))
    return pairs


def suspect_claims(index, views, pillar: str, out: dict) -> list[str]:
    """Cheap pre-check: claims the parser output does not back. They are hints for the
    validator, never an automatic failure (usages, ports and defs can legitimately differ)."""
    pairs = relation_pairs(index)
    hints = []
    for r in out.get("relations", []):
        k = (r.get("kind") or "").lower()
        a, b = r.get("src"), r.get("dst")
        if k in CHECKED_KINDS and (a, b, k) not in pairs and (b, a, k) not in pairs:
            hints.append(f"relation {_short(a)} -{k}-> {_short(b)} has no matching relation in the parser output")
    if pillar == "requirements":
        rows = {row["id"]: row for row in views["requirements"]}
        for t in out.get("details", {}).get("trace", []) or []:
            row = rows.get(t.get("requirement"))
            if row and t.get("status") == "satisfied" and row["status"] == "unsatisfied":
                hints.append(f"trace says {_short(row['id'])} is satisfied, but the parser found no satisfy link")
    return hints


_NUM = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?:\s*(%|°[CF]|[a-zA-Zµ/]{1,5}\b))?")
_YEAR = range(1900, 2101)
# no "in" or "t": "3 in series" is a count, not inches
UNITS = {u.lower() for u in "% °C °F C F K s ms min h hr W kW mW V mV A mA Wh kWh Ah mAh J kJ N Nm Pa kPa MPa bar psi "
         "g kg mg m mm cm km L ml Hz kHz rpm lb lbs ft dB m/s km/h l/h L/h".split()}


def _numbers(text: str) -> set:
    return {float(m.group(1)) for m in _NUM.finditer(text or "")}


def numeric_hints(index, text: str, limit: int = 8) -> list[str]:
    """Numbers stated with a decimal point, a unit or a percent sign that appear nowhere in the file.
    A hint for the judge, not a verdict: derived values (sums, conversions) can be legitimate."""
    known = _numbers(index.source)
    hints, seen = [], set()
    for m in _NUM.finditer(text or ""):
        raw, unit = m.group(1), m.group(2)
        unit = unit if unit and unit.lower() in UNITS else None    # "3 steps" is a count, not a quantity
        val = float(raw)
        if not ("." in raw or unit) or (val.is_integer() and int(val) in _YEAR and not unit):
            continue                      # bare integers are usually counts or step numbers
        if any(abs(val - k) <= 1e-9 * max(1.0, abs(k)) for k in known) or val in seen:
            continue
        seen.add(val)
        hints.append(f"the number {m.group(0).strip()} does not appear in the file")
        if len(hints) >= limit:
            break
    return hints


def _pillar_text(out: dict) -> str:
    bits = [out.get("summary", "")] + [e.get("explanation", "") for e in out.get("elements", [])]
    bits += [r.get("explanation", "") for r in out.get("relations", [])] + [json.dumps(out.get("details", {}))]
    return "\n".join(b for b in bits if b)


def _compact(name, rec, hints):
    out = rec["output"]
    details = json.dumps(out["details"])
    return {"pillar": name,
            "summary": out["summary"],
            "elements": [{"id": e["id"], "role": e.get("role", ""),
                          "explanation": (e.get("explanation") or "")[:240]} for e in out["elements"]],
            "relations": out["relations"][:15],
            "findings": out["findings"][:12],
            "details": out["details"] if len(details) <= 6000 else details[:6000] + " ...(truncated)",
            "automatic_suspects": hints}


def build_prompt(index, views, pillars: dict, names: list[str], rnd: int):
    facts = [f"- {r.src} -{r.kind}-> {r.dst}" + (f" [{r.label}]" if r.label else "")
             for r in index.relations if r.resolved and r.kind not in ("typed_by", "import", "subsets")][:300]
    cited = {e["id"] for n in names for e in pillars[n]["output"]["elements"] if e["id"] in index.elements}
    elems = []
    for i in sorted(cited)[:250]:
        e = index.elements[i]
        owns = ", ".join(index.elements[c].name for c in e.children
                         if not index.elements[c].name.startswith("<"))[:120]
        elems.append(f"- {i} | {e.kind}" + (f" | type {e.type}" if e.type else "")
                     + (f" | owns: {owns}" if owns else "") + (f' | doc: "{e.doc[:120]}"' if e.doc else ""))
    role = ("You are the validator. Analysts each explained one pillar of the model; a synthesizer will build on "
            "whatever you accept, so reject anything the source does not support.\n\n"
            f"Return JSON of this shape:\n{VERDICT_SCHEMA}\n\n{RULES}")
    hints = {n: suspect_claims(index, views, n, pillars[n]["output"])
             + numeric_hints(index, _pillar_text(pillars[n]["output"])) for n in names}
    parts = [f"TASK: validate\nROUND: {rnd}\nPILLARS UNDER REVIEW: {', '.join(names)}",
             role,
             "PARSER FACTS (relations read mechanically from the source):\n" + ("\n".join(facts) or "(none)"),
             "ELEMENT FACTS (declarations read from the source):\n" + ("\n".join(elems) or "(none)"),
             "PILLAR OUTPUTS:\n" + json.dumps([_compact(n, pillars[n], hints[n]) for n in names], indent=1)]
    return prompting.messages(index, "\n\n".join(parts))


REL_WORDS = ("relation", "connect", "satisf", "verif", "flow", "transition", "link")
# the kinds a word in a claim can mean; a claim that names a kind is only backed by that kind
_WORD_KINDS = {"satisf": {"satisfy"}, "verif": {"verify"}, "connect": {"connect", "flow", "bind"},
               "flow": {"flow", "connect"}, "transition": {"transition"}, "bind": {"bind"},
               "succe": {"succession"}, "next": {"succession", "transition"}}
_NEGATION = re.compile(r"\b(not|no|never|none|nothing|neither|nor|without|cannot|isn't|aren't|doesn't|don't|"
                       r"unconnected|unsatisfied|unverified)\b|n't\b")


def negated(text: str) -> bool:
    return bool(_NEGATION.search((text or "").lower()))


def relation_backed(pairs, a: str, b: str, text: str) -> bool:
    """True when the parser has a relation between a and b of a kind the text could be talking about."""
    text = text.lower()
    named = set().union(*[k for w, k in _WORD_KINDS.items() if w in text]) if any(w in text for w in _WORD_KINDS) else None
    kinds = CHECKED_KINDS if named is None else (named & CHECKED_KINDS)
    # a directed relation only backs a claim in the same direction: heating -> frothing does not back
    # "frothing -> heating". Connections have no direction.
    return any((a, b, k) in pairs or (k not in DIRECTED_KINDS and (b, a, k) in pairs) for k in kinds)


def arbitrate(index, pairs, issue: dict) -> dict:
    """The parser is ground truth for whether a relation exists. A 'no such relation' complaint
    about two elements the parser has related is overruled (kept, but downgraded to minor)."""
    ids = issue["ids"]
    text = (issue.get("claim", "") + " " + issue.get("problem", "")).lower()
    if issue["severity"] == "major" and len(ids) == 2 and any(w in text for w in REL_WORDS):
        a, b = ids
        if relation_backed(pairs, a, b, issue.get("claim", "")):
            issue["severity"] = "minor"
            issue["overruled"] = True
            issue["problem"] = "(overruled: the parser found this relation in the source) " + issue.get("problem", "")
    return issue


def review(vclient, vcfg, index, views, pillars: dict, names: list[str], rnd: int, seed: int) -> dict:
    """One validator call. Returns {"verdicts": {pillar: {verdict, issues}}, "seconds", "error"}."""
    t0 = time.time()
    msgs = build_prompt(index, views, pillars, names, rnd)
    for attempt in range(1 + RETRIES):
        try:
            # a new seed on a retry, so a cached unusable reply is not replayed
            text = call_json(vclient, vcfg, msgs, seed + attempt, model=vcfg.model)
            raw = extract_json(text).get("verdicts") or {}
            if not isinstance(raw, dict):
                raise ValueError("validator reply has no verdicts object")
            break
        except (RuntimeError, ValueError, AttributeError) as e:
            if attempt == RETRIES:        # the pillars stay "unchecked"; nothing is guessed
                return {"verdicts": {}, "seconds": round(time.time() - t0, 1), "error": str(e)[:300]}
            time.sleep(RETRY_WAIT_S)      # the hosted API sometimes fails a request and accepts it moments later
    verdicts, pairs = {}, relation_pairs(index)
    for n in names:
        v = raw.get(n)
        if not isinstance(v, dict):
            verdicts[n] = {"verdict": "skipped", "issues": []}
            continue
        issues = []
        for i in v.get("issues") or []:
            if isinstance(i, dict) and i.get("claim"):
                holder = {"ids": [x for x in (i.get("ids") or []) if isinstance(x, str)]}
                ground_ids(index, holder)                # canonical ids; unknown ids are dropped below
                i["ids"] = [x for x in holder["ids"] if x in index.elements]
                i["severity"] = "major" if str(i.get("severity", "")).lower() == "major" else "minor"
                issues.append(arbitrate(index, pairs, i))
        majors = any(i["severity"] == "major" for i in issues)
        verdicts[n] = {"verdict": "revise" if majors else "pass", "issues": issues}   # verdict follows the issues
    return {"verdicts": verdicts, "seconds": round(time.time() - t0, 1), "error": ""}


def feedback_for(issues: list[dict]) -> str:
    lines = ["An independent validator compared your answer with the source and found these problems. "
             "Fix every major one; do not repeat the claims."]
    for i in issues:
        if i["severity"] == "major":
            ids = f" (ids: {', '.join(i['ids'])})" if i["ids"] else ""
            lines.append(f"- {i['claim']}: {i.get('problem', '')}{ids}")
    return "\n".join(lines)
