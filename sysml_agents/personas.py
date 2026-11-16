"""Stakeholder personas, loaded from markdown files so they can be edited without touching code.

Each `sysml_agents/personas/*.md` describes one audience for the explanation agent:

    ---
    id: pm                          # optional, defaults to the file name
    label: Project Manager
    short: Project Manager          # label for tight spaces in the GUI
    summary: cares about scope, ... # one line, put in the prompt as "who <summary>"
    order: 2                        # optional sort key (default: file order)
    starter_questions:              # shown as one-click questions in the GUI
      - What is at risk for the schedule?
    report_sections:                # section ids of this audience's Final Report, in order (docs/REPORT_SPEC.md)
      - summary
    ---
    Free-form guidance for the explanation agent (what this person needs, how to speak to them).

Fields that a file leaves out fall back to the built-in defaults below. There is no experience level: every
audience gets the same reader baseline (`synthesizer.READER_BASELINE`).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

PERSONA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "personas")


@dataclass
class Persona:
    id: str
    label: str
    short: str = ""
    summary: str = ""
    starters: list = field(default_factory=list)
    body: str = ""
    order: int = 99
    report_sections: list = field(default_factory=list)

    def public(self) -> dict:
        return {"id": self.id, "label": self.label, "short": self.short or self.label,
                "starters": self.starters, "report_sections": self.report_sections}


DEFAULTS = {
    "mechanical": Persona(
        "mechanical", "Mechanical Engineer", "Mechanical Eng.",
        "cares about physical parts, interfaces, loads, heat, materials, tolerances and the equations "
        "behind sizing; wants to know which parts they own and what crosses their boundaries",
        ["Which parts do I own, and what crosses their boundaries?",
         "Which requirements put limits on my parts?",
         "Which equations tie my design variables together?"], order=1,
        report_sections=["summary", "structure", "requirements", "analysis", "behavior", "context", "open_points"]),
    "pm": Persona(
        "pm", "Project Manager", "Project Manager",
        "cares about scope, which requirements are met or at risk, verification status, dependencies "
        "between teams, and what decisions or work remain; avoids deep technical detail",
        ["What is at risk for the schedule?",
         "Which requirements are unsatisfied or unverified?",
         "Can I trust this analysis? What was validated?"], order=2,
        report_sections=["summary", "requirements", "context", "structure", "behavior", "analysis", "open_points"]),
    "se": Persona(
        "se", "Systems Engineer", "Systems Eng.",
        "cares about requirement traceability, interfaces between subsystems, behavior and modes, "
        "consistency across views, and model quality",
        ["Where is traceability broken?",
         "Which interfaces connect which subsystems?",
         "What modes and transitions does the system have?"], order=3,
        report_sections=["summary", "context", "requirements", "structure", "behavior", "analysis", "open_points"]),
}


def _parse(text: str) -> tuple[dict, str]:
    """Split `---` frontmatter (flat `key: value` plus `- item` lists) from the body."""
    text = text.lstrip("﻿")
    if not text.startswith("---"):
        return {}, text.strip()
    lines = text.splitlines()
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, text.strip()
    meta, key = {}, None
    for raw in lines[1:end]:
        line = raw.split(" #", 1)[0].rstrip() if not raw.lstrip().startswith("-") else raw.rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("- ") and key:
            meta.setdefault(key, []).append(line.lstrip()[2:].strip().strip("\"'"))
        elif ":" in line:
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip().strip("\"'")
            meta[key] = val if val else []
    return meta, "\n".join(lines[end + 1:]).strip()


def load_personas(directory: str = PERSONA_DIR) -> dict[str, Persona]:
    """Built-in defaults overridden by the files in `directory`; ordered by `order` then id."""
    out = {k: Persona(**vars(v)) for k, v in DEFAULTS.items()}
    if os.path.isdir(directory):
        for name in sorted(os.listdir(directory)):
            if not name.lower().endswith(".md") or name.startswith("_"):
                continue
            with open(os.path.join(directory, name), encoding="utf-8") as f:
                meta, body = _parse(f.read())
            pid = str(meta.get("id") or os.path.splitext(name)[0]).strip().lower()
            base = out.get(pid) or Persona(pid, pid.replace("_", " ").title())
            base.label = str(meta.get("label") or base.label)
            base.short = str(meta.get("short") or base.short or base.label)
            base.summary = str(meta.get("summary") or base.summary)
            if isinstance(meta.get("starter_questions"), list) and meta["starter_questions"]:
                base.starters = meta["starter_questions"]
            if isinstance(meta.get("report_sections"), list) and meta["report_sections"]:
                base.report_sections = meta["report_sections"]
            try:
                base.order = int(meta.get("order", base.order))
            except (TypeError, ValueError):
                pass
            base.body = body
            out[pid] = base
    return dict(sorted(out.items(), key=lambda kv: (kv[1].order, kv[0])))


def get(role: str, directory: str = PERSONA_DIR) -> Persona:
    people = load_personas(directory)
    return people.get(role) or people.get("se") or next(iter(people.values()))
