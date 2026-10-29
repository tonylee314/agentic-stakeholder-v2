"""Synthesizer: merges the validated pillar outputs into one picture of the
system of interest, cross-checks the pillars against each other, and later
answers stakeholder questions from that validated picture only.
"""
from __future__ import annotations

import json

from . import prompting
from .agents.base import call_json, extract_json
from .personas import get as get_persona
from .validate import ground_ids, validate_synthesis

SYNTH_SCHEMA = """{
  "soi": {"id": "<id of the system of interest>", "name": "", "purpose": "one sentence"},
  "overview": "one paragraph a newcomer can read in 30 seconds",
  "operational_story": [ {"step": 1, "text": "what the system and its users do", "ids": ["<id>"]} ],
  "cross_checks": [ {"severity": "info|warning|issue", "text": "inconsistency or gap BETWEEN pillars",
                     "ids": ["<id>"]} ],
  "glossary": [ {"term": "", "definition": "plain-language definition, incl. SysML terms used"} ],
  "learning_path": [ {"title": "step title", "why": "what the learner gains", "ids": ["<id>"]} ],
  "key_elements": ["<id of the 5-10 elements everyone should know>"]
}"""

# Who the explanation is for comes from sysml_agents/personas/*.md (see personas.py).
LEVELS = {
    "novice": "new to SysML and to this system: use everyday language, analogies, define every term, "
              "no notation",
    "practitioner": "knows engineering and basic modeling: be concrete, use correct terms with brief "
                    "glosses",
    "expert": "fluent in SysML v2: be precise and dense, reference element ids and modeling choices, "
              "point out subtleties and weaknesses",
}


def _compact_pillar(name, item):
    out = item["output"]
    return {"pillar": name, "summary": out["summary"],
            "elements": [{"id": e["id"], "role": e.get("role", ""),
                          "explanation": e.get("explanation", "")[:220]} for e in out["elements"]],
            "findings": out["findings"][:15], "details": out["details"]}


def build_synth_prompt(index, pillars: dict, rule_checks: list, feedback: str = ""):
    accepted = {k: v for k, v in pillars.items() if v["validated"]}
    missing = [k for k in pillars if k not in accepted]
    role = ("You are the synthesizer. Four pillar analysts (Requirements, Structure, Behavior, Package "
            "organization) produced analyses that an independent validator has already checked against the "
            "source, so do not re-judge them; collect them. Merge them into one coherent account of the system "
            "of interest (SOI) in operation, and keep every statement traceable: cite element ids, and use the "
            "SOURCE only to resolve how the pillars fit together. "
            "Look specifically for inconsistencies BETWEEN pillars (e.g. a requirement satisfied by a part the "
            "structure does not contain, a behavior that uses no part, a parameter that no requirement "
            "constrains). Use ONLY element ids that appear in the analyses or the id list. "
            f"Return one JSON object:\n{SYNTH_SCHEMA}")
    user = ["TASK: synthesis",
            role,
            "ALL MODEL IDS:\n" + "\n".join(f"- {k} ({e.kind})" for k, e in index.elements.items()
                                           if not e.name.startswith("<"))[:12000],
            "VALIDATED PILLAR ANALYSES:\n" + json.dumps([_compact_pillar(k, v) for k, v in accepted.items()],
                                                       indent=1)[:40000],
            "RULE-BASED CHECKS ALREADY FOUND (do not repeat; build on them):\n"
            + json.dumps([c["text"] for c in rule_checks][:30], indent=1)]
    if missing:
        user.append("NOTE: these pillars failed validation and are excluded; say what is unknown as a "
                    "result: " + ", ".join(missing))
    if feedback:
        user.append("VALIDATOR FEEDBACK ON YOUR PREVIOUS ANSWER (fix and return the full JSON):\n" + feedback)
    return prompting.messages(index, "\n\n".join(user))


def synthesize(client, cfg, index, pillars, rule_checks, seed, emit=lambda *_: None):
    attempts, best, feedback = [], None, ""
    for attempt in range(1, 3):          # one retry at most for the synthesizer
        emit("synth_started", {"attempt": attempt})
        try:
            text = call_json(client, cfg, build_synth_prompt(index, pillars, rule_checks, feedback),
                             seed + 1000 * attempt, model=cfg.synth_model)
            v = validate_synthesis(index, text, cfg.pass_threshold)
        except RuntimeError as e:
            from .validate import Validation
            v = Validation(False, 0.0, error=f"LLM call failed: {e}")
        attempts.append(v.report())
        if best is None or v.score > best.score:
            best = v
        emit("synth_scored", {"attempt": attempt, **v.report()})
        if v.passed:
            break
        feedback = v.feedback(cfg.pass_threshold)
    return {"validated": best.passed, "output": best.output, "attempts": attempts,
            "score": best.score}


# ==========================================================================
# on-demand stakeholder explanations (cached by the template's LLM cache)
# ==========================================================================

EXPLAIN_SCHEMA = """{
  "answer": "markdown answer, sized to the level",
  "key_points": ["3-5 takeaways"],
  "related_ids": ["<element ids worth looking at next>"],
  "follow_ups": ["2-4 next questions this stakeholder should ask to go deeper"],
  "learn_more": [ {"topic": "concept to study", "why": "how it helps with this system"} ],
  "assumptions": ["anything you had to assume or that the model does not specify; empty if none"]
}"""


def explain(client, cfg, index, final: dict, role: str, level: str,
            focus_id: str | None = None, question: str | None = None) -> dict:
    persona = get_persona(role)
    role_name, role_need = persona.label, persona.summary
    level_desc = LEVELS.get(level, LEVELS["practitioner"])
    synth = (final.get("synthesis") or {}).get("output") or {}
    ctx = {"soi": synth.get("soi"), "overview": synth.get("overview"),
           "operational_story": synth.get("operational_story"),
           "cross_checks": synth.get("cross_checks", [])[:12],
           "pillar_summaries": {k: v["output"]["summary"] for k, v in final["pillars"].items()
                                if v["validated"]}}
    focus = None
    if focus_id and focus_id in index.elements:
        e = index.elements[focus_id]
        notes = [{"pillar": k, **n} for k, v in final["pillars"].items() if v["validated"]
                 for n in v["output"]["elements"] if n["id"] == focus_id]
        rels = [f"{r.src} -{r.kind}-> {r.dst}" for r in index.relations
                if focus_id in (r.src, r.dst) and r.resolved][:20]
        focus = {"id": focus_id, "kind": e.kind, "type": e.type, "doc": e.doc,
                 "source": final["views"]["snippets"].get(focus_id, ""), "analyst_notes": notes,
                 "relations": rels}
    q = question or (f"Explain {focus_id} and why it matters for operating the system."
                     if focus else "Give me an orientation to this system and its model.")
    instructions = (f"You explain this SysML v2 model to a {role_name}, who {role_need}. Audience level: "
                    f"{level_desc}. Ground every statement in the MODEL VIEWS, the SOURCE and the VALIDATED "
                    f"CONTEXT. If they do not contain the answer, say plainly that the model does not specify it "
                    f"and list it under \"assumptions\"; never fill the gap with typical values. Keep the system "
                    f"of interest's operation central. Teach: end with questions that lead the learner deeper. "
                    f"Return one JSON object:\n{EXPLAIN_SCHEMA}"
                    + (f"\n\nPERSONA GUIDE (follow it):\n{persona.body}" if persona.body else ""))
    task = (f"TASK: explain\nROLE: {role}\nLEVEL: {level}\nQUESTION: {' '.join(q.split())}\n\n{instructions}\n\n"
            f"{prompting.views_block(index)}\n\n"
            f"VALIDATED CONTEXT:\n{json.dumps(ctx, indent=1)[:16000]}"
            + (f"\n\nFOCUS ELEMENT:\n{json.dumps(focus, indent=1)}" if focus else ""))
    msgs = prompting.messages(index, task)
    hits_before = client.n_cached
    text = call_json(client, cfg, msgs, cfg.seed, model=cfg.synth_model)
    try:
        out = extract_json(text)
    except ValueError:
        out = {"answer": text}
    if not isinstance(out, dict):
        out = {"answer": text}
    ans = out.get("answer", "")
    if isinstance(ans, list):                    # some models return paragraphs as a list
        ans = "\n\n".join(str(a) for a in ans)
    out["answer"] = ans if isinstance(ans, str) else json.dumps(ans)
    for k in ("key_points", "related_ids", "follow_ups", "learn_more", "assumptions"):
        if not isinstance(out.get(k), list):
            out[k] = []
    _, invented = ground_ids(index, out)
    out["related_ids"] = [i for i in out["related_ids"] if i in index.elements]
    out["ungrounded_ids"] = invented
    out["cached"] = client.n_cached > hits_before
    return out
