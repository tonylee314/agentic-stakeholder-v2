"""Offline stand-in for the LLM (LLM_BACKEND=mock), like the template's
MockClient: no network, deterministic, and good enough to exercise every path
of the pipeline and GUI. On its first attempt the Behavior agent deliberately
skips elements and invents one, so a demo run shows a selective redo.
"""
from __future__ import annotations

import json
import os
import re
import time

from frother.llm import BaseClient


def _section(text, head):
    m = re.search(rf"{re.escape(head)}[^\n]*\n(.*?)(?:\n\n[A-Z][A-Z ()\-,]+:|\Z)", text, re.S)
    return m.group(1) if m else ""


def _ids(block):
    return [m.group(1).strip() for m in re.finditer(r"^- ([^|\n(]+?)(?:\s*\||\s*\(|$)", block, re.M)]


def _kinds(block):
    return {m.group(1).strip(): m.group(2).strip()
            for m in re.finditer(r"^- ([^|\n]+?) \| ([^|\n]+)", block, re.M)}


def _short(i):
    return i.split("::")[-1]


class MockSysmlClient(BaseClient):
    def _chat(self, messages, seed, temperature, max_tokens, json_mode, images, model):
        time.sleep(float(os.environ.get("MOCK_DELAY", "0")))      # lets a demo show the progress screen
        user = messages[-1]["content"]
        task = re.search(r"TASK: (\w+)", user).group(1)
        return json.dumps(getattr(self, "_" + task)(user))

    def _pillar(self, u):
        u = u.split("VALIDATOR FEEDBACK")[0]          # feedback is prose for a real model, not an id list
        pillar = re.search(r"PILLAR: (\w+)", u).group(1)
        attempt = int(re.search(r"ATTEMPT: (\d+)", u).group(1))
        cover = _ids(_section(u, "ELEMENTS TO COVER:"))
        kinds = _kinds(_section(u, "ELEMENT INDEX (this pillar):"))
        if pillar == "behavior" and attempt == 1:
            cover = cover[: len(cover) // 2] + ["Behavior::ImaginaryMode"]
        els = [{"id": i, "role": kinds.get(i, "element"),
                "explanation": f"{_short(i)} is a {kinds.get(i, 'model element')} in the "
                               f"{pillar} view of the system."} for i in cover]
        rels = [m.groups() for m in re.finditer(r"^- (\S+) -(\w+)-> (\S+)", _section(u, "RELATIONS:"), re.M)]
        by_kind = lambda k: [i for i in cover if kinds.get(i, "").startswith(k)]
        details = {
            "requirements": lambda: {"trace": [{"requirement": i,
                                                "satisfied_by": [s for s, k, d in rels if k == "satisfy" and d == i],
                                                "verified_by": [s for s, k, d in rels if k == "verify" and d == i],
                                                "status": "partial", "limit": ""}
                                               for i in by_kind("requirement")],
                                     "themes": ["performance", "safety"]},
            "structure": lambda: {"soi": (by_kind("part def") or cover or [""])[-1],
                                  "decomposition": [{"parent": d, "children": [s for s, k, x in rels
                                                                                if k == "typed_by" and x == d][:6]}
                                                    for d in by_kind("part def")[:6]],
                                  "interfaces": [{"id": s, "between": [s, d], "carries": "energy"}
                                                 for s, k, d in rels if k == "connect"][:6],
                                  "parametrics": [{"id": i, "equation": "see source", "meaning": "trade-off"}
                                                  for i in by_kind("constraint") + by_kind("calc")]},
            "behavior": lambda: {"scenario": [{"step": n + 1, "text": f"The system performs {_short(i)}.",
                                               "ids": [i]} for n, i in enumerate(cover[:6])],
                                 "modes": [{"id": i, "entered_when": "on its trigger"} for i in by_kind("state")[:6]],
                                 "actors": by_kind("actor")},
            "packages": lambda: {"tree": [{"id": i, "purpose": f"Holds the {_short(i)} content.", "children": []}
                                          for i in cover],
                                 "dependencies": [], "reading_order": cover},
        }[pillar]()
        return {"summary": f"Mock {pillar} analysis covering {len(cover)} elements.",
                "elements": els,
                "relations": [{"src": s, "dst": d, "kind": k, "explanation": f"{k} link"}
                              for s, k, d in rels[:8] if k not in ("typed_by",)],
                "findings": [{"severity": "info", "text": f"Mock finding for {pillar}.", "ids": cover[:1]}],
                "details": details}

    def _validate(self, u):
        """First round: reject the Packages pillar once, so a demo shows a validator-triggered redo."""
        rnd = int(re.search(r"ROUND: (\d+)", u).group(1))
        names = re.search(r"PILLARS UNDER REVIEW: (.*)", u).group(1).split(", ")
        out = {}
        for n in names:
            if n == "packages" and rnd == 1:
                out[n] = {"verdict": "revise", "issues": [{
                    "severity": "major", "claim": "The reading order puts behavior before requirements",
                    "ids": [], "problem": "Mock: the source declares the requirements package first."}]}
            else:
                out[n] = {"verdict": "pass", "issues": []}
        return {"verdicts": out}

    def _synthesis(self, u):
        ids = _ids(_section(u, "ALL MODEL IDS:"))
        parts = [i for i in ids if f"- {i} (part def)" in u]
        text = _section(u, "VALIDATED PILLAR ANALYSES:")
        soi = max(parts, key=lambda p: text.count(p)) if parts else (ids or [""])[0]
        key = [i for i in ids if i in text][:8]
        return {"soi": {"id": soi, "name": _short(soi), "purpose": "Mock purpose of the system."},
                "overview": f"Mock overview: {_short(soi)} is the system of interest.",
                "operational_story": [{"step": n + 1, "text": f"Step involving {_short(i)}.", "ids": [i]}
                                      for n, i in enumerate(key[:5])],
                "cross_checks": [{"severity": "info", "text": "Mock cross-pillar check.", "ids": key[:1]}],
                "glossary": [{"term": "Part def", "definition": "A reusable block type."}],
                "learning_path": [{"title": f"Study {_short(i)}", "why": "It is central.", "ids": [i]}
                                  for i in key[:4]],
                "key_elements": key}

    def _claims(self, u):
        """Every sentence of the answer becomes a claim; the advice line about the backend is irrelevant,
        and a sentence with a number is 'unsupported' so the GUI's flagged state can be seen."""
        m = re.search(r"<<<ANSWER\n(.*?)\nANSWER>>>", u, re.S)
        text = re.sub(r"[*>`#_]", "", m.group(1) if m else "")
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 3][:8]
        out = []
        for s in sents:
            verdict = "irrelevant" if "LLM_BACKEND" in s or s.endswith("?") else \
                "unsupported" if re.search(r"\d", s) else "supported"
            out.append({"text": s, "verdict": verdict, "ids": [], "evidence": "mock"})
        return {"claims": out}

    def _report(self, u):
        """The Final Report narrative: every field filled, citing only ids and G numbers that the prompt lists."""
        sections = re.findall(r"^SECTION (\S+): ", u, re.M)
        by_section = {}
        for m in re.finditer(r"^SECTION (\S+): .*?(?=^SECTION |^GAP LIST|\Z)", u, re.M | re.S):
            by_section[m.group(1)] = [i.strip() for line in re.findall(r"\|\| ids: (.*)$", m.group(0), re.M)
                                      for i in line.split(", ") if i.strip()]
        gaps = re.findall(r"^- (G\d+) \| .*?\|\| ids: (.*)$", u, re.M)
        first = [i for s in sections for i in by_section.get(s, [])[:1]]
        role = re.search(r"ROLE: (\w+)", u).group(1)
        return {"bottom_line": {"text": f"Mock summary for the {role} reader: the tables below come from the model file.",
                                "ids": first[:3]},
                "section_notes": [{"section": s, "text": f"Mock note: read the {s} table for this reader.",
                                   "ids": by_section[s][:1]} for s in sections[1:-1] if by_section.get(s)][:6],
                "gap_notes": [{"ref": g, "text": "Mock note: this gap matters to this reader.",
                               "ids": [i for i in ids.split(", ")][:1]} for g, ids in gaps[:3]],
                "questions": [{"text": "Mock question: what closes this gap?", "ref": g, "ids": ids.split(", ")[:1]}
                              for g, ids in gaps[:2]] + [{"text": "Mock question: what does the model leave open?",
                                                          "ref": "", "ids": first[:1]}]}

    def _quiz_explain(self, u):
        picked = re.search(r"PICKED: (.*)", u).group(1)
        right = re.search(r"CORRECT: (.*)", u).group(1)
        return {"explanation": f"Mock explanation: '{picked}' does not match what the file says; look at the source line "
                               f"shown under the correct choice, '{right}'."}

    def _qa(self, u):
        q = re.search(r"QUESTION: (.*)", u).group(1)
        if "according to the model" in q:
            return {"answer_ids": [], "answer_text": "The model does not specify this.", "abstain": True}
        names = re.findall(r"'([^']+)'", q)
        return {"answer_ids": [names[-1].split(".")[-1]] if names else [], "answer_text": "mock", "abstain": False}

    def _explain(self, u):
        role = re.search(r"ROLE: (\w+)", u).group(1)
        q = re.search(r"QUESTION: (.*)", u).group(1)
        return {"answer": f"**Mock answer** for a *{role}*.\n\n> {q}\n\n"
                          f"Connect `LLM_BACKEND=openai` with your ARC key for real explanations.",
                "key_points": ["This is offline mock output.", "Validation and caching still run."],
                "related_ids": [], "follow_ups": ["What does the system do first?",
                                                  "Which requirement is most at risk?"],
                "learn_more": [{"topic": "SysML v2 part definitions", "why": "They describe the blocks."}],
                "assumptions": ["Mock: the model does not say how long one frothing cycle takes in practice."]}
