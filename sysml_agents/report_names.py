"""Plain names for the Final Report (contract: docs/REPORT_SPEC.md section 4).

Every element a report can name gets a plain label. Source order: the researcher's override file
`report_templates/names/<model file stem>.json`, then one cached model call per model for elements the file does
not cover (shared by all roles), then a rule that splits the technical name. The model's labels pass guard rails;
a rejected label falls back to the rule label. The override file is checked with the same rules, and a violation
is reported, never silently fixed.
"""
from __future__ import annotations

import json
import os
import re

from . import prompting
from .agents.base import call_json, extract_json
from .report import _segments, _sid

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_templates")
NAMES_DIR = os.path.join(TEMPLATE_DIR, "names")
SKIP_KINDS = {"subject", "objective", "start", "other"}      # never named in a report
MAX_WORDS = 4
MAX_ASKED = 200
EXPAND = {"temp": "temperature", "req": "requirement", "max": "maximum", "min": "minimum"}
UNIT_WORDS = {"kg", "mm", "cm", "km", "ms", "hz", "khz", "kw", "ma", "nm", "pa", "kpa", "psi", "rpm", "sec", "volt",
              "volts", "amp", "amps", "watt", "watts", "kelvin", "celsius", "fahrenheit", "degree", "degrees",
              "meter", "meters", "metre", "metres", "gram", "grams", "second", "seconds", "minute", "minutes",
              "hour", "hours", "newton", "newtons", "joule", "joules", "litre", "litres", "liter", "liters",
              "percent"}
_LABEL = re.compile(r"[A-Za-z]+(?:[ '\-][A-Za-z]+)*")

LABELS_RULES = f"""Rules for every label:
- At most {MAX_WORDS} words, lower case unless a word is a proper name; letters, spaces, hyphens and apostrophes only.
- No digits, no unit symbols and no unit words (kg, mm, seconds, volts ...).
- No two elements share a label, except a usage and the definition it is typed by (jug and Jug).
- A plain label a project manager would say aloud: "mains power inlet" for mainsIn, "froth quality" for FrothQualityReq.
- Do not add facts: use only the name, kind, owner and description given for the element."""


def universe(index) -> list:
    """The elements a report can name."""
    return [e for e in index.elements.values() if e.kind not in SKIP_KINDS and not e.name.startswith("<")]


def rule_label(name: str) -> str:
    words = _segments(name.replace("'", ""))
    return " ".join(EXPAND.get(w, w) for w in words) or name


def label_problem(label) -> str:
    """Why a label breaks the guard rails (empty string when it passes). Duplicates are checked separately."""
    if not isinstance(label, str) or not label.strip():
        return "empty"
    label = label.strip()
    if not _LABEL.fullmatch(label):
        return "letters, spaces, hyphens and apostrophes only"
    words = label.split()
    if len(words) > MAX_WORDS:
        return f"more than {MAX_WORDS} words"
    if any(w.lower() in UNIT_WORDS for w in words):
        return "contains a unit word"
    return ""


def _typed(index) -> dict:
    return {r.src: r.dst for r in index.relations if r.kind == "typed_by" and r.resolved}


def may_share(typed: dict, a: str, b: str) -> bool:
    """A usage and the definition it is typed by, or two usages of the same definition, may share a label."""
    return typed.get(a) == b or typed.get(b) == a or (typed.get(a) is not None and typed.get(a) == typed.get(b))


def duplicate_of(typed: dict, ref_id: str, label: str, taken: dict) -> str:
    """The id of an element that already holds `label` and may not share it, or an empty string. `taken`: id -> label."""
    low = label.strip().lower()
    for other, lab in taken.items():
        if other != ref_id and lab.strip().lower() == low and not may_share(typed, ref_id, other):
            return other
    return ""


def load_override(stem: str, names_dir: str | None = None) -> dict:
    """{ref: label} from names/<stem>.json, or {} when there is no file."""
    path = os.path.join(names_dir or NAMES_DIR, f"{stem}.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    labels = data.get("labels") if isinstance(data, dict) else None
    return {str(k): str(v) for k, v in (labels or {}).items()}


def load_equation_notes(stem: str, names_dir: str | None = None) -> dict:
    """{equation ref: {"constants": {number: meaning}, "units": {param name: unit}}} from the `equations` block of
    names/<stem>.json, or {} when there is no file or no block. The researcher writes these; the model file does not
    say what a number inside an equation stands for or which unit an untyped parameter has."""
    path = os.path.join(names_dir or NAMES_DIR, f"{stem}.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    block = data.get("equations") if isinstance(data, dict) else None
    out = {}
    for ref, entry in (block or {}).items():
        if not isinstance(entry, dict):
            continue
        out[str(ref)] = {"constants": {str(k): str(v) for k, v in (entry.get("constants") or {}).items()},
                         "units": {str(k): str(v) for k, v in (entry.get("units") or {}).items()}}
    return out


def check_equation_notes(index, notes: dict) -> list:
    """Problems in the `equations` block: {ref, item, reason}. An unknown equation, a parameter the equation does not
    have and a number that is not in its expression are reported, never silently dropped."""
    from .report import _equation
    from .report_facts import constants_in
    by_ref = {_sid(index, e.id): e for e in index.elements.values() if e.kind in ("constraint def", "calc def")}
    out = []
    for ref, entry in notes.items():
        d = by_ref.get(ref)
        if d is None:
            out.append({"ref": ref, "item": "", "reason": "no such equation in the model"})
            continue
        params = {index.elements[c].name for c in d.children if index.elements[c].kind == "attribute"}
        consts = set(constants_in(_equation(index, d.id)))
        for k in entry["units"]:
            if k not in params:
                out.append({"ref": ref, "item": k, "reason": "the equation has no parameter of this name"})
        for k in entry["constants"]:
            if k not in consts:
                out.append({"ref": ref, "item": k, "reason": "this number is not in the equation"})
    return out


def check_override(index, override: dict) -> list:
    """Guard-rail violations of the override file: {ref, label, reason}. Unknown refs are reported too."""
    by_ref = {_sid(index, e.id): e.id for e in universe(index)}
    typed, taken, out = _typed(index), {}, []
    for ref, label in override.items():
        eid = by_ref.get(ref)
        why = "no such element in the model" if eid is None else label_problem(label)
        if not why and eid:
            other = duplicate_of(typed, eid, label, taken)
            why = f"same label as {_sid(index, other)}" if other else ""
        if why:
            out.append({"ref": ref, "label": label, "reason": why})
        elif eid:
            taken[eid] = label
    return out


def _labels_prompt(index, missing) -> list:
    lines = []
    for e in missing:
        owner = index.elements[e.parent].name if e.parent else ""
        lines.append(f"- {_sid(index, e.id)} | {e.name} | {e.kind} | {owner} | {' '.join(e.doc.split())[:100]}")
    task = ("TASK: labels\n"
            "You write plain labels for the elements of a SysML v2 model, for a report that leaders read.\n"
            f"{LABELS_RULES}\n\nELEMENTS (ref | name | kind | owner | description):\n" + "\n".join(lines)
            + '\n\nReturn one JSON object: {"labels": [{"ref": "<ref as written above>", "label": "<plain label>"}]}')
    return prompting.messages(index, task)


def resolve_labels(index, stem: str, client, cfg, names_dir: str | None = None) -> tuple[dict, dict]:
    """({ref: {"label", "source"}}, checks). `source` is "override", "model" or "rule". With a complete override
    file no model call is made."""
    checks = {"names_file_violations": [], "labels_rejected": [], "labels_error": ""}
    override = load_override(stem, names_dir)
    checks["names_file_violations"] = check_override(index, override)
    elements = universe(index)
    labels = {_sid(index, e.id): {"label": override[_sid(index, e.id)], "source": "override"}
              for e in elements if _sid(index, e.id) in override}
    missing = [e for e in elements if _sid(index, e.id) not in labels]
    if missing and client is not None:
        asked = missing[:MAX_ASKED]
        wanted = {_sid(index, e.id): e for e in asked}
        try:
            raw = extract_json(call_json(client, cfg, _labels_prompt(index, asked), cfg.seed + 59, model=cfg.synth_model))
            items = raw.get("labels") if isinstance(raw, dict) else None
            if not isinstance(items, list):
                raise ValueError("the reply has no labels list")
        except Exception as e:                                   # noqa: BLE001 - the rule labels still work
            checks["labels_error"] = f"plain-name call unavailable: {str(e)[:160]}"
            items = []
        typed = _typed(index)
        taken = {e.id: labels[_sid(index, e.id)]["label"] for e in elements if _sid(index, e.id) in labels}
        for it in items:
            ref = it.get("ref") if isinstance(it, dict) else None
            if ref not in wanted or ref in labels:
                continue
            label = " ".join(str(it.get("label", "")).split())
            eid = wanted[ref].id
            why = label_problem(label)
            if not why:
                other = duplicate_of(typed, eid, label, taken)
                why = f"same label as {_sid(index, other)}" if other else ""
            if why:
                checks["labels_rejected"].append({"ref": ref, "label": label, "reason": why})
            else:
                labels[ref] = {"label": label, "source": "model"}
                taken[eid] = label
    for e in elements:
        labels.setdefault(_sid(index, e.id), {"label": rule_label(e.name), "source": "rule"})
    return labels, checks


def count_sources(labels: dict) -> dict:
    out = {"override": 0, "model": 0, "rule": 0}
    for v in labels.values():
        out[v["source"]] += 1
    return out
