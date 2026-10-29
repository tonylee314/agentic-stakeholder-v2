"""Deterministic validation of agent output (no LLM calls, so it costs nothing).

    score = 0.5 * grounding + 0.4 * coverage + 0.1 * completeness

grounding     share of cited ids that exist in the parsed model (catches invention)
coverage      share of the pillar's key elements the agent explained
completeness  share of required fields that are present and non-empty

A schema failure (not JSON, or wrong shape) scores 0. Cited ids are rewritten
to their canonical form, so downstream code can trust every id it sees.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from .agents.base import MAX_COVER, extract_json

W_GROUND, W_COVER, W_COMPLETE = 0.5, 0.4, 0.1

# keys whose string values are element ids, wherever they appear in "details"
ID_KEYS = {"id", "ids", "requirement", "satisfied_by", "verified_by", "soi", "parent",
           "children", "between", "from", "to", "src", "dst", "actors", "reading_order",
           "key_elements", "focus_id", "related_ids"}
# "to" may name an external library in package dependencies; those are not checked
EXTERNAL_OK = {"ScalarValues", "ISQ", "SI", "SIPrefixes", "Quantities", "MeasurementReferences",
               "Base", "KerML", "SysML", "ISQBase", "USCustomaryUnits", "Time", "Collections"}


class _Lenient(BaseModel):
    model_config = ConfigDict(extra="allow")


class ElementNote(_Lenient):
    id: str
    role: str = ""
    explanation: str = ""


class RelationNote(_Lenient):
    src: str = ""
    dst: str = ""
    kind: str = ""
    explanation: str = ""


class Finding(_Lenient):
    severity: str = "info"
    text: str = ""
    ids: list[str] = []

    @field_validator("severity")
    @classmethod
    def _sev(cls, v):
        v = (v or "info").lower()
        return v if v in ("info", "warning", "issue") else "info"


class PillarOutput(_Lenient):
    summary: str
    elements: list[ElementNote]
    relations: list[RelationNote] = []
    findings: list[Finding] = []
    details: dict[str, Any] = {}


@dataclass
class Validation:
    passed: bool
    score: float
    grounding: float = 0.0
    coverage: float = 0.0
    completeness: float = 0.0
    invented: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    empty_fields: list = field(default_factory=list)
    error: str = ""
    output: dict | None = None

    def report(self) -> dict:
        d = asdict(self)
        d.pop("output")
        return d

    def feedback(self, threshold: float) -> str:
        lines = [f"Score {self.score:.2f} is below the threshold {threshold:.2f}."]
        if self.error:
            lines.append(f"Your output could not be used: {self.error}. Return ONE valid JSON object "
                         f"with keys summary, elements, relations, findings, details. If the JSON was "
                         f"cut off, shorten every explanation to one sentence.")
        if self.invented:
            lines.append("These ids do NOT exist in the model; remove them or use the exact id from the "
                         "index: " + ", ".join(self.invented[:30]))
        if self.missing:
            lines.append("You did not explain these required elements; add an 'elements' entry for each: "
                         + ", ".join(self.missing[:40]))
        if self.empty_fields:
            lines.append("These fields are missing or empty: " + ", ".join(self.empty_fields))
        return "\n".join(lines)


def _walk_ids(node, out: list, key=None):
    """Collect (container, key, index) handles for every id-valued string."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ID_KEYS and isinstance(v, str):
                out.append((node, k, None))
            elif k in ID_KEYS and isinstance(v, list):
                for i, x in enumerate(v):
                    if isinstance(x, str):
                        out.append((v, i, k))
                    else:
                        _walk_ids(x, out, k)
            else:
                _walk_ids(v, out, k)
    elif isinstance(node, list):
        for x in node:
            _walk_ids(x, out, key)


def ground_ids(index, data: dict, skip_external=True):
    """Canonicalize every cited id in place; return (n_cited, invented ids)."""
    handles = []
    _walk_ids(data, handles)
    invented, n = [], 0
    for cont, k, parent_key in handles:
        val = cont[k]
        if not val or not val.strip():
            continue
        key = parent_key or k
        if skip_external and key == "to" and val.split("::")[0] in EXTERNAL_OK:
            continue
        n += 1
        canon = index.resolve_id(val)
        if canon:
            cont[k] = canon
        else:
            invented.append(val)
    return n, sorted(set(invented))


def _nonempty(v) -> bool:
    return bool(v) and (not isinstance(v, str) or bool(v.strip()))


def validate_pillar(index, spec, text: str, threshold: float) -> Validation:
    try:
        raw = extract_json(text)
        out = PillarOutput.model_validate(raw).model_dump()
    except (ValueError, ValidationError) as e:
        msg = str(e).splitlines()[0][:200]
        return Validation(False, 0.0, error=f"schema: {msg}")

    n_cited, invented = ground_ids(index, out)
    target = index.pillar_ids(spec.name, key_only=True)[:MAX_COVER]
    explained = {e["id"] for e in out["elements"] if _nonempty(e.get("explanation"))}
    missing = [i for i in target if i not in explained]

    coverage = 1.0 if not target else 1 - len(missing) / len(target)
    if n_cited == 0:
        grounding = 1.0 if not target else 0.0
    else:
        grounding = 1 - len(invented) / n_cited

    fields = {"summary": out["summary"], "elements": out["elements"] if target else True}
    for k in spec.required_details:
        fields["details." + k] = out["details"].get(k) if target else True
    empty = [k for k, v in fields.items() if not _nonempty(v)]
    completeness = 1 - len(empty) / len(fields)

    score = round(W_GROUND * grounding + W_COVER * coverage + W_COMPLETE * completeness, 3)
    # drop invented ids from the accepted output so nothing unverified reaches the GUI
    out["elements"] = [e for e in out["elements"] if e["id"] in index.elements]
    out["relations"] = [r for r in out["relations"]
                        if r["src"] in index.elements and r["dst"] in index.elements]
    return Validation(score >= threshold, score, round(grounding, 3), round(coverage, 3),
                      round(completeness, 3), invented, missing, empty, "", out)


# ==========================================================================
# synthesizer output
# ==========================================================================

class SynthOutput(_Lenient):
    soi: dict[str, Any]
    overview: str
    operational_story: list[dict[str, Any]] = []
    cross_checks: list[Finding] = []
    glossary: list[dict[str, Any]] = []
    learning_path: list[dict[str, Any]] = []
    key_elements: list[str] = []


def validate_synthesis(index, text: str, threshold: float) -> Validation:
    try:
        out = SynthOutput.model_validate(extract_json(text)).model_dump()
    except (ValueError, ValidationError) as e:
        return Validation(False, 0.0, error=f"schema: {str(e).splitlines()[0][:200]}")
    n_cited, invented = ground_ids(index, out)
    grounding = 1.0 if n_cited == 0 else 1 - len(invented) / n_cited
    fields = {"overview": out["overview"], "soi.id": out["soi"].get("id"),
              "operational_story": out["operational_story"], "learning_path": out["learning_path"]}
    empty = [k for k, v in fields.items() if not _nonempty(v)]
    completeness = 1 - len(empty) / len(fields)
    soi_ok = out["soi"].get("id") in index.elements
    score = round(0.6 * grounding + 0.3 * completeness + 0.1 * soi_ok, 3)
    return Validation(score >= threshold, score, round(grounding, 3), 1.0, round(completeness, 3),
                      invented, [], empty, "", out)
