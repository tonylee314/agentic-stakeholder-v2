"""Final Report: one document per role per analyzed model (contract: docs/REPORT_SPEC.md).

Tables, counts and checks are built from the parser with no model call. One model call per role writes a short
narrative (bottom line, one note per role section, gap notes, questions). That text is length-limited, grounded to
ids that appear in the report, filtered (project manager), and fact-checked claim by claim. A failed or malformed
model reply never breaks the report: the tables are still returned and the error is recorded under `checks`.

Public functions: the pure parser helpers (`part_tree`, `interfaces`, `limit_checks`, `quality_checks`, `gap_list`,
`not_in_model`, `glossary`), `build_report` and `to_markdown`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from collections import OrderedDict, defaultdict

from . import prompting
from .agents.base import call_json, extract_json
from .claims import MAX_CLAIMS, check_claims
from .personas import get as get_persona
from .synthesizer import READER_BASELINE

# What the report header tells the reader. READER_BASELINE is an instruction to the model, so it is not shown as is.
READER_LINE = "competent in their own discipline, with basic modeling literacy; SysML terms are explained once"
from .validate import ground_ids
from .validator import numeric_hints
from .parser import KEY_KINDS
from .views import guess_soi, package_tree, parametrics, requirement_table, rule_checks, snippet
from .views import _type_def as type_def

SPEC_VERSION = "1"
ROLES = ("mechanical", "pm", "se")
MAX_TREE_DEPTH = 4
SUMMARY_UNAVAILABLE = "Summary unavailable; the tables below are complete."
NO_QUESTIONS = "No questions generated."
TRUST_LINE = ("Tables and counts come straight from the model file. Text marked *written by the model* "
              "was checked claim by claim.")
LIMITS = {"bottom_line": 420, "section_note": 200, "gap_note": 200, "question": 170}
ID_CAPS = {"bottom_line": 6, "section_note": 4, "gap_note": 4, "question": 4}

_SYNTH_LOCK = threading.Lock()      # three roles asked at once: the first one's check fills the cache for the others


# ==========================================================================
# small helpers
# ==========================================================================

def _name(index, i) -> str:
    e = index.elements.get(i)
    return e.name if e else str(i).split("::")[-1]


def _root_prefix(index) -> str:
    p = getattr(index, "_report_root", None)
    if p is None:
        tops = [k for k, e in index.elements.items() if e.parent is None]
        p = tops[0] + "::" if len(tops) == 1 and index.elements[tops[0]].kind == "package" else ""
        index._report_root = p
    return p


def _sid(index, i) -> str:
    """Element id as shown to readers: without the single root package that holds the whole model."""
    p = _root_prefix(index)
    return i[len(p):] if p and i.startswith(p) else i


def _is_quantity(t) -> bool:
    if not t:
        return False
    t = t.replace("'", "")
    return t.split("::")[-1].endswith("Value") or t.split("::")[0] in ("ISQ", "SI")


def _plain_number(s) -> float | None:
    if s is not None and re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", str(s)):
        return float(s)
    return None


def _join_and(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _names_cell(names, limit=6) -> str:
    names = list(dict.fromkeys(names))
    if len(names) <= limit:
        return ", ".join(names) or "none"
    return ", ".join(names[:limit]) + f" (and {len(names) - limit} more)"


def _dedupe(seq) -> list:
    return list(dict.fromkeys(x for x in seq if x))


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s]


def _kind_plural(kind: str, n: int) -> str:
    base = kind.replace(" def", " definition").replace("calc", "calculation")
    return f"{n} {base}{'' if n == 1 else 's'}"


def _text(text, prov, ids=None, source="", **extra) -> dict:
    return {"type": "text", "text": text, "prov": prov, "ids": _dedupe(ids or []), "source": source, **extra}


def _empty(text) -> dict:
    return {"type": "empty", "text": text, "prov": "static"}


def _table(columns, rows, source, caption="") -> dict:
    return {"type": "table", "caption": caption, "columns": list(columns), "prov": "parser", "source": source,
            "rows": [{"cells": [str(c) for c in cells], "ids": _dedupe(ids)} for cells, ids in rows]}


def _attr_groups(index):
    """Design attributes (owned by part, port and item definitions), analysis parameters (owned by constraints and
    calculations) and requirement attributes (limits)."""
    design, analysis, requirement = [], [], []
    for e in index.elements.values():
        if e.kind != "attribute" or e.name.startswith("<") or not e.parent:
            continue
        pk = index.elements[e.parent].kind
        if pk in ("part def", "port def", "item def"):
            design.append(e)
        elif pk in ("constraint def", "calc def", "constraint", "calc"):
            analysis.append(e)
        elif pk in ("requirement def", "requirement"):
            requirement.append(e)
    return design, analysis, requirement


def _behavior_links(index) -> list:
    return [r for r in index.relations if r.kind in ("performs", "exhibits", "allocate") and r.resolved]


def _state_machines(index) -> list:
    """[(owner id, state ids, relations)] from the same logic as views.rule_checks and views_text.behavior_view."""
    out = OrderedDict()
    for r in index.relations:
        if r.kind in ("initial", "transition") and r.resolved and r.dst in index.elements:
            out.setdefault(index.elements[r.dst].parent, []).append(r)
    res = []
    for owner, rels in out.items():
        states = [c for c in index.elements[owner].children if index.elements[c].kind == "state"] if owner else []
        res.append((owner, states, rels))
    return res


# ==========================================================================
# parser helper 1: part tree
# ==========================================================================

def part_tree(index, soi) -> list:
    """The system of interest and its nested parts (same walk as `views.ibd`). One dict per part: path from the
    system of interest, definition, attributes, ports, doc, children names and the element ids it rests on."""
    if not soi or soi not in index.elements:
        return []
    rows = []

    def add(def_id, usage_id, path, depth, chain):
        d = index.elements.get(def_id) if def_id else None
        u = index.elements.get(usage_id) if usage_id else None
        owners = [o for o in (d, u) if o]
        attrs, ports, parts = OrderedDict(), OrderedDict(), OrderedDict()
        for o in owners:                                    # the usage's own redefinitions override the definition
            for c in o.children:
                ce = index.elements[c]
                if ce.name.startswith("<"):
                    continue
                if ce.kind == "attribute":
                    attrs[ce.name] = ce
                elif ce.kind == "port":
                    ports.setdefault(ce.name, ce)
                elif ce.kind == "part":
                    parts.setdefault(ce.name, ce)
        name = (u or d).name
        rows.append({"path": path or name, "name": name, "depth": depth, "usage": usage_id, "def": def_id,
                     "mult": (u.multiplicity if u else None), "contains": list(parts),
                     "attributes": [{"id": a.id, "name": a.name, "type": a.type, "value": a.value}
                                    for a in attrs.values()],
                     "ports": [p.name for p in ports.values()], "port_ids": [p.id for p in ports.values()],
                     "doc": d.doc if d else "",
                     "ids": _dedupe([usage_id, def_id] + [a.id for a in attrs.values()]
                                    + [p.id for p in ports.values()])})
        for c, ce in ((x.id, x) for x in parts.values()):
            t = type_def(index, ce)
            child_path = ce.name if depth == 0 else f"{path}.{ce.name}"
            if t and t not in chain and depth < MAX_TREE_DEPTH:
                add(t, c, child_path, depth + 1, chain + (t,))
            else:
                add(t, c, child_path, depth + 1, chain)

    add(soi, None, "", 0, (soi,))
    return rows


def _outside_tree(index, tree) -> list:
    """Part definitions and part usages that are not under the system of interest, with their role."""
    in_defs = {r["def"] for r in tree if r["def"]}
    in_usages = {r["usage"] for r in tree if r["usage"]}
    actors = defaultdict(list)
    for r in index.relations:
        if r.kind == "actor" and r.resolved:
            actors[r.dst].append(_name(index, r.src))
    out = []
    for k, e in index.elements.items():
        if e.kind == "part def" and k not in in_defs:
            where = actors.get(k)
            out.append((k, f"{e.name} (actor in {_join_and(where)})" if where else f"{e.name} (not used in the system tree)"))
        elif e.kind == "part" and k not in in_usages and not _under(index, k, in_usages):
            t = type_def(index, e)
            soi_def = tree[0]["def"] if tree else None
            role = (f"analysis context defined by {_name(index, t)}" if t and t == soi_def
                    else f"part defined by {_name(index, t) if t else 'no definition'}")
            out.append((k, f"{e.name} ({role}, in {_name(index, e.parent) if e.parent else 'the model'})"))
    return out


def _under(index, eid, ancestors) -> bool:
    p = index.elements[eid].parent
    while p:
        if p in ancestors:
            return True
        p = index.elements[p].parent
    return False


# ==========================================================================
# parser helper 2: interfaces
# ==========================================================================

def _port_def(index, port_id):
    e = index.elements.get(port_id)
    return type_def(index, e) if e and e.kind == "port" else None


def _payload(index, def_id, flip=False) -> list:
    """Attributes a port or item definition carries, with the direction seen from the end that owns it."""
    out = []
    d = index.elements.get(def_id) if def_id else None
    for c in (d.children if d else []):
        a = index.elements[c]
        if a.kind == "attribute" and not a.name.startswith("<"):
            direction = a.direction
            if flip and direction in ("in", "out"):
                direction = "out" if direction == "in" else "in"
            out.append({"id": a.id, "name": a.name, "direction": direction, "value": a.value})
    return out


def _payload_text(items, owner_label="the part") -> str:
    bits = []
    for p in items:
        d = {"out": f"out of {owner_label}", "in": f"into {owner_label}"}.get(p["direction"], "")
        bits.append(", ".join(x for x in (p["name"], d, f"value {p['value']}" if p["value"] else "no value") if x))
    return "; ".join(bits)


def interfaces(index, soi) -> list:
    """Connections and flows between parts, resolved to the parts of the part tree. Each item has its two ends,
    the payload, and `src_top` and `dst_top`, the top-level part (a direct part of the system of interest) each end
    belongs to, or None when the end is not inside the system tree."""
    tree = part_tree(index, soi)
    by_usage = {r["usage"]: r for r in tree if r["usage"]}

    def row_of(end_id, part_id):
        cand = part_id
        if not cand:
            e = index.elements.get(end_id)
            cand = end_id if e and e.kind == "part" else (e.parent if e else None)
        while cand and cand not in by_usage:
            cand = index.elements[cand].parent if cand in index.elements else None
        return by_usage.get(cand)

    def top(row):
        return row["path"].split(".")[0] if row else None

    def end_label(row, end_id):
        e = index.elements.get(end_id)
        if e and e.kind == "port":
            return f"{row['path']}.{e.name}" if row else f"{_name(index, e.parent)}.{e.name}"
        return row["path"] if row else _name(index, end_id)

    out = []
    for r in index.relations:
        if r.kind not in ("connect", "flow") or not r.resolved:
            continue
        a, b = row_of(r.src, r.src_part), row_of(r.dst, r.dst_part)
        item = {"kind": "connection" if r.kind == "connect" else "flow", "src": r.src, "dst": r.dst,
                "src_top": top(a), "dst_top": top(b), "src_label": end_label(a, r.src), "dst_label": end_label(b, r.dst),
                "src_port": _name(index, r.src) if index.elements.get(r.src) and index.elements[r.src].kind == "port" else "",
                "dst_port": _name(index, r.dst) if index.elements.get(r.dst) and index.elements[r.dst].kind == "port" else "",
                "dst_conjugated": bool(index.elements.get(r.dst) and index.elements[r.dst].conjugated)}
        ids = [r.src, r.dst, r.src_part, r.dst_part]
        if r.kind == "connect":
            pd = _port_def(index, r.src)
            src_e = index.elements.get(r.src)
            item.update(name=r.label or "(unnamed)", port_def=_name(index, pd) if pd else
                        (src_e.type if src_e and src_e.type else "none"),
                        payload=_payload(index, pd, flip=bool(src_e and src_e.conjugated)), item_def=None)
            ids.append(pd)
        else:
            head = re.split(r"\s*:\s*", r.label or "")[0].strip()
            it = index.resolve_id(head) if head else None
            if it and index.elements[it].kind not in ("item def", "attribute def"):
                it = None
            item.update(name="(unnamed)", port_def="none (part to part)", item_name=head,
                        payload=_payload(index, it), item_def=it)
            ids.append(it)
        item["ids"] = _dedupe(ids)
        out.append(item)
    return out


def _cell_text(it) -> str:
    if it["kind"] == "flow":
        return f"{it.get('item_name') or 'item'} (flow)"
    nm = "" if it["name"] == "(unnamed)" else f"{it['name']}: "
    return f"{nm}{it['src_port']} to {it['dst_port']} ({it['port_def']})"


# ==========================================================================
# parser helper 3: limit checks
# ==========================================================================

def _req_parts(index, row):
    chain = [row["id"]] + ([row["defined_by"]] if row.get("defined_by") else [])
    owned = [index.elements[c] for i in chain if i in index.elements for c in index.elements[i].children]
    limits = [a for a in owned if a.kind == "attribute" and a.value]
    subject = next((a for a in owned if a.kind == "subject"), None)
    cons = [a for a in owned if a.kind == "constraint"]
    return limits, subject, cons


_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "=="}
_CMP = re.compile(r"([\w.']+)\s*(<=|>=|==|<|>)\s*([\w.']+)")


def _constraint_body(index, cid) -> str:
    s = snippet(index, cid, max_lines=40)
    if "{" in s and "}" in s:
        return " ".join(s[s.index("{") + 1:s.rindex("}")].split())
    return ""


def _compare(op, left, right) -> bool:
    return {"<": left < right, "<=": left <= right, ">": left > right, ">=": left >= right,
            "==": left == right}[op]


def limit_checks(index) -> list:
    """One row per requirement limit. A constraint of the form `<subject>.<attr> <op> <limit>` ties the limit to a
    design attribute of the subject's definition. The check is computed only when both sides are plain numbers."""
    rows = []
    for req in requirement_table(index):
        limits, subject, cons = _req_parts(index, req)
        subj_def = type_def(index, subject) if subject else None
        for lim in limits:
            row = {"requirement": req["name"], "id": req["id"], "limit_name": lim.name, "limit_id": lim.id,
                   "limit": f"{lim.name} = {lim.value}", "attribute": None, "attribute_id": None, "expression": "",
                   "value": None, "check": "", "ids": [req["id"], lim.id]}
            for c in cons:
                body = _constraint_body(index, c.id)
                for left, op, right in _CMP.findall(body):
                    ends = [(left, op, right), (right, _FLIP[op], left)]
                    for subj_side, o, other in ends:
                        parts = subj_side.split(".")
                        if subject and len(parts) == 2 and parts[0] == subject.name and other == lim.name and subj_def:
                            attr = next((index.elements[x] for x in index.elements[subj_def].children
                                         if index.elements[x].name == parts[1]
                                         and index.elements[x].kind == "attribute"), None)
                            if attr and not row["attribute"]:
                                row.update(attribute=f"{_name(index, subj_def)}.{attr.name}", attribute_id=attr.id,
                                           expression=body, value=attr.value, op=o)
                                row["ids"].append(attr.id)
            if not row["attribute"]:
                row["check"] = "not computable: no constraint names a design attribute"
            elif _plain_number(row["value"]) is None:
                short = row["attribute"].split(".")[-1]
                row["check"] = (f"not computable: {short} has no value" if not row["value"]
                                else f"not computable: {short} is not a plain number")
            elif _plain_number(lim.value) is None:
                row["check"] = "not computable: the limit is not a plain number"
            else:
                ok = _compare(row["op"], float(row["value"]), float(lim.value))
                row["check"] = ("meets" if ok else "does not meet") + f" ({row['value']} {row['op']} {lim.value})"
            rows.append(row)
    return rows


# ==========================================================================
# parser helper 4: quality checks
# ==========================================================================

def _res(k, n) -> str:
    return "info" if n == 0 else "pass" if k == n else "fail"


def _verification_methods(index, verifier_id) -> list:
    """Verification method named by SysML v2 metadata in the verifying element's source text: the library enum
    `VerificationMethodKind` with the values inspect, analyze, demo and test. Only these are read."""
    s = snippet(index, verifier_id, max_lines=300)
    s = re.sub(r"/\*.*?\*/|//[^\n]*", "", s, flags=re.S)
    found = re.findall(r"VerificationMethodKind\s*::\s*(inspect|analyze|demo|test)\b", s)
    for block in re.findall(r"VerificationMethod\b[^{;]*\{([^}]*)\}", s):
        found += re.findall(r"\bkind\s*=\s*(inspect|analyze|demo|test)\b", block)
    return _dedupe(found)


def _quality_counts(index, tree=None, soi=None) -> dict:
    soi = soi if soi is not None else guess_soi(index)
    tree = tree if tree is not None else part_tree(index, soi)
    reqs = requirement_table(index)
    design, _, _ = _attr_groups(index)
    rules = rule_checks(index)
    open_ports = [i["ids"][0] for i in rules if i["text"].endswith("is never connected.") and i["ids"]]
    ports = [e for e in index.elements.values() if e.kind == "port" and index.elements[e.parent].kind == "part def"]
    all_ports = [e for e in index.elements.values() if e.kind == "port"]
    flows = [r for r in index.relations if r.kind == "flow" and r.resolved]
    typed_flows = 0
    for r in flows:
        head = re.split(r"\s*:\s*", r.label or "")[0].strip()
        it = index.resolve_id(head) if head else None
        typed_flows += bool(it and index.elements[it].kind in ("item def", "attribute def"))
    port_attrs = [e for e in index.elements.values() if e.kind == "attribute" and e.parent
                  and index.elements[e.parent].kind == "port def" and not e.name.startswith("<")]
    machines = [m for m in _state_machines(index) if m[0] and index.elements[m[0]].kind in ("state def", "state")]
    states = [s for _, st, _ in machines for s in st]
    reach = {r.dst for _, st, rels in machines for r in rels if r.dst in st}
    outgoing = {r.src for r in index.relations if r.kind == "transition"}
    behavior = [e for e in index.elements.values() if e.kind in ("action def", "state def")]
    links = _behavior_links(index)
    link_ids = {x for r in links for x in (r.src, r.dst)}
    linked_def = [b for b in behavior if b.id in link_ids or any(
        r.kind == "typed_by" and r.dst == b.id and r.src in link_ids for r in index.relations)]
    performing = sum(1 for r in tree if any(x in link_ids for x in (r["usage"], r["def"])))
    key_els = [e for e in index.elements.values() if e.kind in KEY_KINDS and not e.name.startswith("<")]
    hier = sum(1 for q in reqs if any(index.elements[c].kind in ("requirement", "requirement def")
                                      for c in index.elements[q["id"]].children)
               or index.elements[index.elements[q["id"]].parent].kind in ("requirement", "requirement def"))
    return {"reqs": len(reqs), "satisfied": sum(1 for q in reqs if q["satisfied_by"]),
            "verified": sum(1 for q in reqs if q["verified_by"]), "hier": hier, "tree_parts": len(tree),
            "performing": performing, "ports": len(ports), "open_ports": len(open_ports),
            "ports_typed": sum(1 for e in all_ports if (_port_def(index, e.id) or "") in index.elements),
            "all_ports": len(all_ports), "flows": len(flows), "flows_typed": typed_flows,
            "port_attrs": len(port_attrs), "port_attrs_units": sum(1 for e in port_attrs if _is_quantity(e.type)),
            "design": len(design), "design_valued": sum(1 for e in design if e.value),
            "states": len(states), "reachable": sum(1 for s in states if s in reach),
            "terminal": sum(1 for s in states if s in reach and s not in outgoing),
            "key": len(key_els), "key_doc": sum(1 for e in key_els if e.doc),
            "warnings": len(index.warnings), "links": len(links), "behavior": len(behavior),
            "behavior_linked": len(linked_def)}


def quality_checks(index) -> dict:
    """{"rows": the se.quality rows Q1..Q11, "readiness": the pm.readiness rows, "counts": raw counts}."""
    c = _quality_counts(index)
    pf = lambda k, n: f"{k} of {n}"           # noqa: E731
    flow_word = "flow" if c["flows"] == 1 else "flows"
    q = [("Q1", "Does each requirement have a parent or child requirement?",
          f"{pf(c['hier'], c['reqs'])} (containment only is parsed)", _res(c["hier"], c["reqs"]), "S06 Table 19"),
         ("Q2", "Is each requirement allocated to structure (satisfied)?", pf(c["satisfied"], c["reqs"]),
          _res(c["satisfied"], c["reqs"]), "S06 Table 19; S02 Table G-6 criterion 2"),
         ("Q3", "Is each requirement verified?", pf(c["verified"], c["reqs"]), _res(c["verified"], c["reqs"]),
          "S01 Table D-1"),
         ("Q4", "Does each part perform a function (action or state)?", pf(c["performing"], c["tree_parts"]),
          _res(c["performing"], c["tree_parts"]), "S06 Table 22"),
         ("Q5", "Are all ports connected?", pf(c["ports"] - c["open_ports"], c["ports"]),
          _res(c["ports"] - c["open_ports"], c["ports"]), "S06 Table 29"),
         ("Q6", "Are all ports and flows typed?",
          f"{pf(c['ports_typed'], c['all_ports'])} ports, {pf(c['flows_typed'], c['flows'])} {flow_word}",
          _res(c["ports_typed"] + c["flows_typed"], c["all_ports"] + c["flows"]), "S06 Table 29"),
         ("Q7", "Do interface quantities have units?", f"{pf(c['port_attrs_units'], c['port_attrs'])} port attributes",
          _res(c["port_attrs_units"], c["port_attrs"]), "S06 Table 29; S01 App L 3.1.4"),
         ("Q8", "Design attributes without a value (TBD proxy)", pf(c["design"] - c["design_valued"], c["design"]),
          "info", "S02 Table G-6 criterion 13"),
         ("Q9", "Are all states reachable, with no dead ends?",
          f"{pf(c['reachable'], c['states'])} reachable, {c['terminal']} terminal",
          "info" if c["states"] == 0 else "pass" if c["reachable"] == c["states"] and c["terminal"] == 0 else "fail",
          "parser rule"),
         ("Q10", "Are key elements documented?", pf(c["key_doc"], c["key"]), "info", "design judgment"),
         ("Q11", "Did the parser read every construct?", f"{c['warnings']} warnings",
          "pass" if c["warnings"] == 0 else "fail", "parser")]
    rows = [{"n": n, "question": qq, "count": cnt, "result": res, "source": src} for n, qq, cnt, res, src in q]

    def ready(label, k, n, text=None):
        return {"check": label, "count": text or pf(k, n),
                "complete": "not applicable" if n == 0 else "yes" if k == n else "no"}
    readiness = [ready("Requirements with a design element", c["satisfied"], c["reqs"]),
                 ready("Requirements with a verification case", c["verified"], c["reqs"]),
                 ready("Ports connected", c["ports"] - c["open_ports"], c["ports"]),
                 ready("Ports typed by a port definition", c["ports_typed"], c["all_ports"]),
                 ready("Design attributes with a value", c["design_valued"], c["design"]),
                 ready("Behavior linked to parts", c["behavior_linked"], c["behavior"],
                       f"{c['links']} link{'' if c['links'] == 1 else 's'}")]
    return {"rows": rows, "readiness": readiness, "counts": c}


# ==========================================================================
# parser helper 5: ranked gap list
# ==========================================================================

ALL_ROLES = ("mechanical", "pm", "se")
GAP_TYPES = {
    1: ("requirement not satisfied", ALL_ROLES, "A requirement with no design element has nothing accountable for it."),
    2: ("requirement not verified", ALL_ROLES, "A requirement with no verification case has no planned evidence."),
    3: ("port never connected", ALL_ROLES, "An open port blocks integration."),
    4: ("analysis input not bound", ALL_ROLES, "Unbound analysis inputs block sizing."),
    5: ("behavior not linked to structure", ("pm", "se"), "Behavior that no part carries has no accountable owner."),
    6: ("attributes without values", ALL_ROLES, "Missing values are the most numerous and least specific gaps."),
    7: ("no units", ("mechanical", "se"), "Without quantity types the units of a value are not stated."),
}
RANK_RULE = ("Ranking rule: gaps are ordered by type, then by line in the model file. Type order: requirement not "
             "satisfied, requirement not verified, port never connected, analysis input not bound, behavior not "
             "linked to structure, attributes without values, no units. The order is design judgment: a requirement "
             "with no design element has nothing accountable for it; one with no verification case has no planned "
             "evidence; an open port blocks integration; unbound analysis inputs block sizing; missing values are the "
             "most numerous and least specific. These are gaps in the model, not a risk assessment.")


def _port_label(index, tree, port_id) -> str:
    e = index.elements[port_id]
    row = next((r for r in tree if r["def"] == e.parent and r["usage"]), None)
    return f"{row['path']}.{e.name}" if row else f"{_name(index, e.parent)}.{e.name}"


def _unbound_analysis(index) -> list:
    """Constraint and calculation usages typed by a definition whose `in` parameters no `bind` reaches."""
    binds = [r for r in index.relations if r.kind == "bind" and r.resolved]
    out = []
    for u in index.elements.values():
        if u.kind not in ("constraint", "calc") or u.name.startswith("<"):
            continue
        d = type_def(index, u)
        if not d:
            continue
        own = {index.elements[c].name: index.elements[c] for c in u.children if index.elements[c].kind == "attribute"}
        free = []
        for c in index.elements[d].children:
            p = index.elements[c]
            if p.kind != "attribute" or p.direction != "in":
                continue
            bound = any((r.src == p.id and r.src_part == u.id) or (r.dst == p.id and r.dst_part == u.id)
                        for r in binds) or bool(own.get(p.name) and own[p.name].value)
            if not bound:
                free.append(p)
        if free:
            out.append({"usage": u, "def": d, "params": free})
    return out


def gap_list(index) -> list:
    """Ranked model gaps G1, G2, ... shared by all roles (a role sees the types listed in GAP_TYPES). Gaps are
    model gaps, not risks: no likelihood, consequence, owner or date."""
    soi = guess_soi(index)
    tree = part_tree(index, soi)
    raw = []                                        # (type, line, text, names, ids, action)

    def add(t, line, text, names, ids, action):
        raw.append((t, line, text, names, _dedupe(ids), action))

    for q in requirement_table(index):
        if not q["satisfied_by"]:
            add(1, q["line"], f"{q['name']} has no design element", [q["name"]], [q["id"]],
                f"add a satisfy link from a part to {q['name']}, or record why none applies")
        elif not q["verified_by"]:
            add(2, q["line"], f"{q['name']} has no verification case", [q["name"]], [q["id"]],
                f"add a verification case for {q['name']} and name its method")
    for item in rule_checks(index):
        if item["text"].endswith("is never connected.") and item["ids"]:
            pid = item["ids"][0]
            lab = _port_label(index, tree, pid)
            add(3, index.elements[pid].line, f"{lab} is never connected", [lab], [pid],
                f"connect {lab} or state what it connects to outside the system")
    for g in _unbound_analysis(index):
        u, names = g["usage"], [p.name for p in g["params"]]
        add(4, u.line, f"inputs {', '.join(names)} of {u.name} are not bound to design attributes", [u.name],
            [u.id] + [p.id for p in g["params"]], f"bind {', '.join(names)} of {u.name} to design attributes")
    behavior = [e for e in index.elements.values() if e.kind in ("action def", "state def")]
    if behavior and not _behavior_links(index):
        add(5, min(e.line for e in behavior), "no action or state is assigned to a part",
            [e.name for e in behavior], [e.id for e in behavior],
            "assign actions or states to the parts that carry them")
    design, _, _ = _attr_groups(index)
    empty = [a for a in design if not a.value]
    if empty:
        labels = [f"{_name(index, a.parent)}.{a.name}" for a in empty]
        add(6, min(a.line for a in empty), f"{len(empty)} of {len(design)} design attributes have no value",
            labels, [a.id for a in empty], f"give values with units to {', '.join(labels[:5])}")
    every = [e for e in index.elements.values() if e.kind == "attribute" and not e.name.startswith("<")]
    unitless = [a for a in every if not _is_quantity(a.type)]
    if unitless:
        add(7, min(a.line for a in unitless), f"{len(unitless)} of {len(every)} attributes are not typed by a "
            "quantity type", [f"{_name(index, a.parent)}.{a.name}" for a in unitless[:10]],
            [a.id for a in unitless], "type attributes with quantity types so units are stated")
    raw.sort(key=lambda x: (x[0], x[1]))
    gaps = []
    for n, (t, line, text, names, ids, action) in enumerate(raw, 1):
        label, roles, why = GAP_TYPES[t]
        gaps.append({"ref": f"G{n}", "rank": t, "type": label, "text": text, "names": names, "ids": ids,
                     "action": action, "line": line, "roles": list(roles), "why": why})
    return gaps


def _action_sentence(gap, role) -> str:
    if role == "se":
        return gap["action"][:1].upper() + gap["action"][1:] + "."
    return f"Ask the systems engineer to {gap['action']}."


# ==========================================================================
# parser helper 6: "not in the model" checklist
# ==========================================================================

def _segments(name: str) -> list[str]:
    return [s.lower() for s in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", name)]


def _matches(attr, keywords, type_suffix=None) -> bool:
    segs = _segments(attr.name)
    if any(s == k or s.startswith(k) for s in segs for k in keywords):
        return True
    return bool(type_suffix and attr.type and attr.type.replace("'", "").split("::")[-1].endswith(type_suffix))


# item id, label per role, keywords, roles, groups searched, why, evidence
_NIM = [
    ("mass", "Mass properties", ("mass", "weight", "inertia"), ("mechanical", "pm"),
     "Sizing, structural analysis and mass budgets start from the mass of each part.", "S01 App L 3.2.1; S06 Table 10"),
    ("coord", "Coordinate systems", ("coordinate", "frame", "origin", "axis"), ("mechanical",),
     "Geometry and loads need a stated reference frame.", "S01 App L 3.1.3"),
    ("units", "Units", None, ("mechanical", "se"),
     "A value without a unit cannot be checked against a limit or exchanged between teams.",
     "S01 App L 3.1.4; S06 Table 29"),
    ("tol", "Tolerances", ("tolerance", "tol"), ("mechanical",),
     "Fits and manufacturing limits depend on stated tolerances.", "S01 App L 3.1.4"),
    ("dim", "Dimensions", ("length", "width", "height", "diameter", "radius", "thickness"), ("mechanical",),
     "Packaging and drawings need stated dimensions.", "S02 Table G-6 entrance 6"),
    ("mat", "Materials", ("material",), ("mechanical",),
     "Strength, thermal and mass analyses depend on the material.", "S02 Table G-7 criterion 13"),
    ("load", "Structural and mechanical loads", ("load", "force", "torque", "stress", "stiffness", "pressure"),
     ("mechanical",), "Structural sizing needs the loads each part must carry.", "S01 App L 3.2; S05 PDR, CDR"),
    ("therm", "Thermal and environments", ("temp", "heat", "thermal", "environment", "humidity", "vibration"),
     ("mechanical",), "Thermal and environmental conditions set what the design must withstand.", "S01 App L 3.2; S05"),
    ("elec", "Electrical power", ("voltage", "current", "power"), ("mechanical",),
     "Power supply and wiring need stated voltage, current and power.", "S01 App L 3.2"),
    ("iface", "Interface responsibilities", None, ("mechanical", "se"),
     "Each interface needs a named owner on each side.", "S01 App L 3.1.2"),
    ("analyses", "Analyses expected at review (stress, thermal, margins)", None, ("mechanical",),
     "A design review expects the analyses that show the limits are met.", "S05; S02 Table G-7 criterion 13"),
    ("margin", "Margins and allowances", ("margin", "allowance", "contingency"), ("mechanical", "pm"),
     "A review asks how much margin remains between design values and limits.", "S01 App J 7.4; S04 p.169"),
    ("vmethod", "Verification method", None, ("se",),
     "Each requirement needs a stated verification method.", "S01 Table D-1"),
    ("vresults", None, None, ("mechanical", "se"),
     "Closing a requirement needs recorded verification data.", "S01 Table D-1"),
    ("owner", "Requirement owner, rationale, verification lead and level", ("owner", "rationale"), ("se",),
     "A change to a requirement needs someone who owns it and a recorded reason.", "S01 Table 4.2-2"),
    ("sched", "Schedule, milestones, dates", None, ("pm",),
     "Review planning needs dates; the model carries none.", "S03 App H 2.3 to 2.5"),
    ("cost", "Cost, budget, staffing", None, ("pm",),
     "Planning needs cost and staffing; the model carries none.", "S03 App H 2.3 to 2.5"),
    ("risk", "Risk likelihood, consequence, owner, closure date, mitigation", None, ("pm",),
     "Risk management needs these fields; the model carries none.", "S08 2.3.4"),
    ("wbs", "Work breakdown structure", None, ("pm",),
     "Work is planned against a work breakdown structure; the part tree is not one.", "S03 App H 2.2; S06 p.17"),
    ("trend", "Trends (requirement, interface, verification)", None, ("pm",),
     "Trends show progress between reviews.", "S03 App H; S04 p.169"),
    ("icd", "ICD approval status, TBD and TBR burn-down", None, ("pm", "se"),
     "Interface agreements and open values are tracked to closure before a review.",
     "S04 p.169; S02 Table G-6 criterion 13"),
    ("alloc", "Allocation history", None, ("se",),
     "Seeing how allocations changed needs earlier model versions.", "S07 p.111"),
]


def _aname(index, a) -> str:
    return f"{_name(index, a.parent)}::{a.name}"


def not_in_model(index, role) -> list:
    """Checklist rows for a role. Detection is keyword matching on attribute names (and type names for mass), so the
    wording is "not found", never "absent". Rows: item, status, detail, ids, names, why, evidence."""
    design, analysis, requirement = _attr_groups(index)
    every = [e for e in index.elements.values() if e.kind == "attribute" and not e.name.startswith("<")]
    reqs = requirement_table(index)
    rows = []
    for key, label, kws, roles, why, evidence in _NIM:
        if role not in roles:
            continue
        status, detail, ids, names = "not in the model", "", [], []
        if key == "vresults":
            label = "Verification results" if role == "mechanical" else \
                "Verification success criteria, facility, phase, performing organization, results"
            status, detail = "not in the model", ""
        elif key in ("sched", "cost", "risk", "wbs", "iface"):
            status = "not in the model"
        elif key in ("trend", "alloc"):
            status = "needs a second model version"
        elif key == "icd":
            d = _attr_groups(index)[0]
            status = "not in the model"
            detail = f"{sum(1 for a in d if not a.value)} of {len(d)} design attributes have no value (proxy count)"
        elif key == "analyses":
            defs = [e for e in index.elements.values() if e.kind in ("constraint def", "calc def")]
            detail = ("the model has " + _join_and(e.name for e in defs)) if defs else "the model has no constraints or calculations"
            ids = [e.id for e in defs]
        elif key == "units":
            k = sum(1 for a in every if _is_quantity(a.type))
            status = "found" if every and k == len(every) else "partial" if k else "not found"
            detail = f"{k} of {len(every)} attributes are typed by a quantity type"
        elif key == "vmethod":
            verifiers = _dedupe(v for q in reqs for v in q["verified_by"])
            stated = [v for v in verifiers if _verification_methods(index, v)]
            status = ("found" if verifiers and len(stated) == len(verifiers) else "partial" if stated
                      else "not found")
            detail = (f"{len(stated)} of {len(verifiers)} verification cases state a method" if verifiers
                      else "the model has no verification case")
            ids = verifiers
        else:
            groups = (design, analysis, requirement) if key == "owner" else (design, analysis)
            tsuf = "MassValue" if key == "mass" else None
            hit = [[a for a in g if _matches(a, kws, tsuf)] for g in groups]
            d_hit, a_hit = hit[0], hit[1]
            r_hit = hit[2] if key == "owner" else []
            valued = [a for a in d_hit + r_hit if a.value]
            ids = [a.id for g in hit for a in g]
            names = [_aname(index, a) for g in hit for a in g]
            if valued:
                status, detail = "found", "values given for " + ", ".join(_aname(index, a) for a in valued)
            elif d_hit or r_hit:
                status, detail = "partial", "matching attributes have no value"
                if a_hit:
                    detail += "; also analysis parameters " + ", ".join(_aname(index, a) for a in a_hit)
            elif a_hit:
                status = "partial"
                detail = "only as analysis parameters; no design attribute matches"
            else:
                status = "not found"
        cell = status + (f": {detail}" if detail else "")
        rows.append({"item": label, "status": status, "detail": detail, "found": cell, "ids": _dedupe(ids),
                     "names": names, "why": why, "evidence": evidence})
    return rows


# ==========================================================================
# parser helper 7: glossary
# ==========================================================================

_GLOSSARY = [
    ("part definition and part", (r"part definitions?", r"parts?"),
     "A part definition is a reusable kind of component; a part is one use of it inside something else (the jug is a "
     "part defined by Jug)."),
    ("attribute", (r"attributes?",), "A named property of a part or port, optionally with a value."),
    ("port", (r"ports?",), "A named point on a part's boundary where something crosses."),
    ("port definition", (r"port definitions?",), "The kind of a port: what it carries and in which direction."),
    ("conjugated port", (r"conjugated",),
     "A port that mirrors its definition, so what flows out of the definition flows in here."),
    ("connection and interface", (r"connections?", r"interfaces?"),
     "A link between two ports; an interface is a connection with a name."),
    ("flow", (r"flows?",), "Something (an item) that moves from one part to another."),
    ("item", (r"items?",), "A thing that moves or is stored, such as milk."),
    ("requirement", (r"requirements?",), "A statement the system shall meet, optionally with limit values."),
    ("satisfy", (r"satisf(?:y|ies|ied)",), "A link saying which design element is meant to meet a requirement."),
    ("verification case", (r"verification cases?",), "A planned check that a requirement is met."),
    ("verify", (r"verif(?:y|ies|ied)",), "A link from a verification case to the requirement it checks."),
    ("constraint", (r"constraints?",), "An equation or condition that values must obey."),
    ("calculation", (r"calculations?",), "A formula that computes a value from inputs."),
    ("bind", (r"bind(?:s|ing)?", r"bound"), "A link that makes two values equal, such as a formula output and a part "
     "attribute."),
    ("state, transition and trigger", (r"states?", r"transitions?", r"triggers?"),
     "A state is an operating mode; a transition moves between modes when its trigger event occurs."),
    ("action", (r"actions?",), "A step of behavior; actions in sequence form an activity."),
    ("use case", (r"use cases?",), "A goal a user reaches with the system."),
    ("package", (r"packages?",), "A folder that groups model elements."),
]


def glossary(rendered_text: str) -> list:
    """Dictionary entries (docs/REPORT_SPEC.md 2.5) whose term occurs in the rendered report text."""
    out = []
    for term, pats, definition in _GLOSSARY:
        if any(re.search(rf"\b{p}\b", rendered_text or "", re.I) for p in pats):
            out.append({"term": term, "definition": definition})
    return out


# ==========================================================================
# the facts every section builder reads (computed once per report)
# ==========================================================================

class Facts:
    def __init__(self, index):
        self.index = index
        self.soi = guess_soi(index)
        self.tree = part_tree(index, self.soi)
        self.reqs = requirement_table(index)
        self.params = parametrics(index)
        self.rules = rule_checks(index)
        self.ifaces = interfaces(index, self.soi)
        self.gaps = gap_list(index)
        self.quality = quality_checks(index)
        self.limits = limit_checks(index)
        self.links = _behavior_links(index)
        self.top = [r for r in self.tree if r["depth"] == 1]

    def sid(self, i):
        return _sid(self.index, i)

    def name(self, i):
        return _name(self.index, i)

    def covered(self, sat_id) -> set:
        """Paths of the tree parts a satisfier stands for: the part itself and everything inside it."""
        cov = set()
        for m in (r for r in self.tree if sat_id in (r["usage"], r["def"])):
            if m["depth"] == 0:
                return {r["path"] for r in self.tree}
            cov |= {r["path"] for r in self.tree if r["path"] == m["path"] or r["path"].startswith(m["path"] + ".")}
        return cov

    def open_ports(self):
        return [i["ids"][0] for i in self.rules if i["text"].endswith("is never connected.") and i["ids"]]

    def assigned_label(self, sat_id):
        """(label, sort rank) of the part a satisfy link names."""
        for n, r in enumerate(self.tree):
            if r["depth"] == 0 and sat_id == r["def"]:
                return f"{r['name']} (whole system)", 0
        rows = [(n, r) for n, r in enumerate(self.tree) if r["depth"] > 0 and sat_id in (r["usage"], r["def"])]
        if rows:
            return ", ".join(r["path"] for _, r in rows), 1 + rows[0][0]
        return _sid(self.index, sat_id), 1000

    def verify_text(self, row):
        methods = _dedupe(m for v in row["verified_by"] for m in _verification_methods(self.index, v))
        return ", ".join(methods) if methods else "not stated"

    def part_label(self, port_id):
        return _port_label(self.index, self.tree, port_id)


# ==========================================================================
# section builders (blocks tagged with prov and ids)
# ==========================================================================

def _attr_text(a) -> str:
    t = a["type"]
    head = a["name"] + (f" : {t}" if t and t.split("::")[-1] not in ("Real", "Integer") else "")
    return f"{head} = {a['value']}" if a["value"] else f"{head} (no value)"


def _b_me_parts(F, final):
    if not F.tree:
        return [_empty("The model defines no parts under the system of interest.")]
    rows = []
    for r in F.tree:
        label = f"{r['name']} (system)" if r["depth"] == 0 else r["path"] + (f" [{r['mult']}]" if r["mult"] else "")
        rows.append(([label, F.name(r["def"]) if r["def"] else "none", ", ".join(r["contains"]) or "none",
                      "; ".join(_attr_text(a) for a in r["attributes"]) or "none", ", ".join(r["ports"]) or "none",
                      r["doc"] or "none"], r["ids"]))
    attrs = [a for r in F.tree for a in r["attributes"]]
    n, v, u = len(F.tree), sum(1 for a in attrs if a["value"]), sum(1 for a in attrs if _is_quantity(a["type"]))
    blocks = [_table(["Part", "Defined by", "Contains", "Attributes", "Ports", "Description"], rows, "part_tree"),
              _text(f"{n} parts; {len(attrs)} part attributes, {v} with a value; {u} typed with units.", "parser",
                    source="part_tree")]
    outside = _outside_tree(F.index, F.tree)
    if outside:
        blocks.append(_text("Outside the system tree: " + "; ".join(t for _, t in outside) + ".", "parser",
                            [i for i, _ in outside], "part_tree"))
    return blocks


def _matrix(F):
    names = [r["path"] for r in F.top]
    rows = []
    for a in F.top:
        cells, ids = [a["path"]], []
        for b in F.top:
            items = [i for i in F.ifaces if i["src_top"] == a["path"] and i["dst_top"] == b["path"]]
            cells.append("; ".join(_cell_text(i) for i in items))
            ids += [x for i in items for x in i["ids"]]
        rows.append((cells, ids + [a["usage"]]))
    return _table(["from \\ to"] + names, rows, "interfaces", "Interface matrix (row gives to column)")


def _b_me_interfaces(F, final):
    blocks = []
    if not F.ifaces:
        blocks.append(_empty("No connections or flows between parts are modeled."))
    else:
        if len(F.top) >= 1:
            blocks.append(_matrix(F))
        rows = []
        for i in F.ifaces:
            owner = i["src_top"] or "the part"
            if i["kind"] == "connection":
                crosses = _payload_text(i["payload"], owner) or "the port definition declares no attributes"
            else:
                crosses = ((i.get("item_name") or "item") + (": " + ", ".join(p["name"] for p in i["payload"])
                           + (", no values" if all(not p["value"] for p in i["payload"]) else "")
                           if i["payload"] else ""))
            rows.append(([i["src_label"], i["dst_label"] + (" (conjugated)" if i["dst_conjugated"] else ""), i["name"],
                          i["kind"], crosses, i["port_def"]], i["ids"]))
        blocks.append(_table(["From", "To", "Name", "Kind", "What crosses", "Port definition"], rows, "interfaces",
                             "Interfaces"))
    open_ids = F.open_ports()
    if open_ids:
        rows = []
        for pid in open_ids:
            e = F.index.elements[pid]
            pd = _port_def(F.index, pid)
            lab = F.part_label(pid)
            owner = lab.split(".")[0]
            rows.append(([lab, F.name(pd) if pd else (e.type or "none"),
                          _payload_text(_payload(F.index, pd, flip=e.conjugated), owner) or "nothing declared"],
                         [pid, pd]))
        blocks.append(_table(["Port", "Port definition", "Would carry"], rows, "rule_checks", "Open ports"))
    elif any(e.kind == "port" for e in F.index.elements.values()):
        blocks.append(_empty("Every port is connected."))
    return blocks


def _b_me_requirements(F, final):
    if not F.reqs:
        return [_empty("The model has no requirements.")]
    entries = []
    for n, q in enumerate(F.reqs):
        sats = q["satisfied_by"] or [None]
        for s in sats:
            label, rank = F.assigned_label(s) if s else ("No part assigned", 2000)
            entries.append((rank, label, n, q, s))
    entries.sort(key=lambda x: (x[0], x[1], x[2]))
    rows = []
    for rank, label, n, q, s in entries:
        ver = ", ".join(F.name(v) for v in q["verified_by"]) or "not verified"
        rows.append(([label, q["name"], q["doc"] or "none", "; ".join(q["limits"]) or "none", ver, F.verify_text(q)],
                     [q["id"], s] + q["verified_by"]))
    assigned = {r["path"] for q in F.reqs for s in q["satisfied_by"] for r in F.tree if s in (r["usage"], r["def"])}
    free = [r for r in F.tree if r["path"] not in assigned]
    blocks = [_table(["Assigned to", "Requirement", "Statement", "Limit", "Verified by", "Verification method"], rows,
                     "requirement_table")]
    if free:
        blocks.append(_text(f"No requirement is assigned directly to {_join_and(r['path'] for r in free)}.", "parser",
                            [r["usage"] or r["def"] for r in free], "requirement_table"))
    return blocks


def _equation(index, def_id) -> str:
    lines = snippet(index, def_id, max_lines=200).splitlines()[1:]
    out = []
    for ln in lines:
        s = ln.strip()
        if not s or s in ("{", "}") or s.startswith(("/*", "*", "//")) or re.match(r"(in|out|inout|attribute|doc)\b", s):
            continue
        m = re.match(r"return\s+(\w+)\s*(?::[^=;]+)?=\s*(.*?);?$", s)
        out.append(f"{m.group(1)} = {m.group(2)}" if m else s.rstrip(";").rstrip("}").strip())
    return " ".join(x for x in out if x) or "not stated"


def _b_me_equations(F, final):
    idx = F.index
    defs = [r for r in F.params["rows"] if r["kind"] in ("constraint def", "calc def")]
    binds = [r for r in idx.relations if r.kind == "bind" and r.resolved]
    blocks, rows = [], []
    for r in defs:
        params = r["params"]
        ins = [p["name"] for p in params if p["dir"] == "in"]
        outs = [p["name"] for p in params if p["dir"] == "out"]
        used = [f"{_name(idx, x.parent)}.{x.name}" for x in idx.elements.values()
                if x.kind in ("constraint", "calc") and x.type and type_def(idx, x) == r["id"]]
        pids = {p["name"]: f"{r['id']}::{p['name']}" for p in params}
        bound = []
        for p in params:
            pid = pids[p["name"]]
            for b in binds:
                if b.src == pid or b.dst == pid:
                    other = b.dst if b.src == pid else b.src
                    bound.append((p["name"], f"{_name(idx, idx.elements[other].parent)}.{_name(idx, other)}"
                                  if other in idx.elements and idx.elements[other].parent else _name(idx, other)))
        bound_names = {n for n, _ in bound}
        unbound = [n for n in ins if n not in bound_names]
        text = [f"{n} to {o}" for n, o in bound]
        if unbound and not bound and len(unbound) == len(ins):
            text.append("no input is bound")
        elif unbound:
            text.append(f"{_join_and(unbound)} not bound")
        rows.append(([r["name"], r["kind"].replace(" def", "").replace("calc", "calculation"), _equation(idx, r["id"]), ", ".join(ins) or "none",
                      ", ".join(outs) or "none", ", ".join(used) or "none", "; ".join(text) or "none"],
                     [r["id"]] + [x for x in pids.values() if x in idx.elements]))
    if rows:
        blocks.append(_table(["Name", "Kind", "Equation", "Inputs", "Output", "Used in", "Bound to design attributes"],
                             rows, "parametrics", "Equations"))
        blocks.append(_text("Constants inside equations are shown as written in the model and are not interpreted.",
                            "static"))
    else:
        blocks.append(_empty("The model has no constraints or calculations."))
    if F.limits:
        lrows = []
        for c in F.limits:
            attr = (f"{c['attribute']} (from `{c['expression']}`)" if c["attribute"]
                    else "no constraint names a design attribute")
            lrows.append(([c["requirement"], c["limit"], attr, c["value"] or "none", c["check"]], c["ids"]))
        blocks.append(_table(["Requirement", "Limit", "Constrained attribute", "Design value", "Check"], lrows,
                             "limit_checks", "Limit checks"))
    else:
        blocks.append(_empty("No requirement states a limit value."))
    return blocks


def _mode_tables(F):
    out = []
    for owner, states, rels in _state_machines(F.index):
        rows = []
        for r in rels:
            src = "(start)" if r.kind == "initial" else F.name(r.src)
            rows.append(([src, r.label or "none", F.name(r.dst)], [r.src if r.kind != "initial" else None, r.dst]))
        out.append((owner, rows))
    return out


def _b_me_modes(F, final):
    tables = _mode_tables(F)
    if not tables:
        return [_empty("The model defines no operating modes.")]
    blocks = [_table(["From", "Trigger", "To"], rows, "views_text.behavior_view",
                     F.name(o) if len(tables) > 1 and o else "") for o, rows in tables]
    if not F.links:
        blocks.append(_text("No state or action is assigned to a part.", "parser", source="relations"))
    return blocks


def _b_pm_scope(F, final):
    idx = F.index
    if not F.tree and not F.reqs:
        return [_empty("The model contains no parts or requirements.")]

    def row(label, names, ids, count=None):
        n = len(names) if count is None else count
        return ([label, str(n), ", ".join(names) if n and len(names) <= 6 and count is None else ""], ids)
    top = [r["path"] for r in F.top]
    allp = [r["path"] if r["depth"] else r["name"] for r in F.tree]
    kinds = lambda ks: [e for e in idx.elements.values() if e.kind in ks and not e.name.startswith("<")]  # noqa: E731
    ver, uc = kinds(("verification def", "verification")), kinds(("use case def", "use case"))
    states = [e for e in idx.elements.values() if e.kind == "state" and e.parent
              and idx.elements[e.parent].kind in ("state def", "state")]
    nconn = sum(1 for i in F.ifaces if i["kind"] == "connection")
    nflow = len(F.ifaces) - nconn
    rows = [row("Top-level parts", top, [r["usage"] for r in F.top]),
            row("All parts in the system tree", allp, [r["usage"] or r["def"] for r in F.tree]),
            row("Requirements", [q["name"] for q in F.reqs], [q["id"] for q in F.reqs]),
            ([ "Interfaces", str(len(F.ifaces)), f"{nconn} connection{'' if nconn == 1 else 's'}, "
               f"{nflow} flow{'' if nflow == 1 else 's'}" if F.ifaces else ""], [x for i in F.ifaces for x in i["ids"]]),
            row("Verification cases", [e.name for e in ver], [e.id for e in ver]),
            row("Use cases", [e.name for e in uc], [e.id for e in uc]),
            row("Operating modes", [e.name for e in states], [e.id for e in states])]
    return [_text("This is the model's structure, not a work breakdown structure.", "static"),
            _table(["Item", "Count", "Names"], rows, "part_tree, requirement_table, interfaces"),
            _text("Counts as of this model file. Trends need a second model version.", "static")]


def _b_pm_scorecard(F, final):
    if not F.reqs:
        return [_empty("The model has no requirements.")]
    both = sat_only = ver_only = neither = 0
    rows = []
    for q in F.reqs:
        s, v = bool(q["satisfied_by"]), bool(q["verified_by"])
        both, sat_only, ver_only, neither = (both + (s and v), sat_only + (s and not v),
                                             ver_only + (v and not s), neither + (not s and not v))
        rows.append(([q["name"], q["doc"] or "none",
                      "yes (" + ", ".join(F.name(x) for x in q["satisfied_by"]) + ")" if s else "no",
                      "yes (" + ", ".join(F.name(x) for x in q["verified_by"]) + ")" if v else "no"],
                     [q["id"]] + q["satisfied_by"] + q["verified_by"]))
    rows.append((["Totals", f"both {both} · design element only {sat_only} · verification only {ver_only} · "
                  f"neither {neither}", "", ""], []))
    return [_table(["Requirement", "Statement", "Design element assigned", "Verification case"], rows,
                   "requirement_table")]


def _b_pm_readiness(F, final):
    rows = [([r["check"], r["count"], r["complete"]], []) for r in F.quality["readiness"]]
    return [_table(["Check", "Count", "Complete"], rows, "quality_checks")]


def _gap_names(g):
    return _names_cell(g["names"], 5)


def _b_pm_gaps(F, final):
    mine = [g for g in F.gaps if "pm" in g["roles"]]
    if not mine:
        return [_empty("The parser found no model gaps of the listed kinds.")]
    rows = [([g["ref"], g["text"], _gap_names(g), g["type"], g["why"]], g["ids"]) for g in mine]
    return [_table(["Rank", "Gap", "Elements", "Gap type", "Why this kind of gap matters"], rows, "gap_list"),
            _text(RANK_RULE, "static")]


def _b_pm_dependencies(F, final):
    if not F.ifaces or not F.top:
        return [_empty("No connections or flows between parts are modeled.")]
    gives, gets = defaultdict(list), defaultdict(list)
    ids = defaultdict(list)
    for i in F.ifaces:
        a, b = i["src_top"], i["dst_top"]
        if not a or not b or a == b:
            continue
        what = i.get("item_name") or i["port_def"]
        if i["kind"] == "flow":
            gives[a].append(f"{b} ({what})")
            gets[b].append(f"{a} ({what})")
        else:
            dirs = {p["direction"] for p in i["payload"]}
            if "out" in dirs or not dirs - {None}:
                gives[a].append(f"{b} ({what})" + ("" if "out" in dirs else " (direction not stated)"))
                gets[b].append(f"{a} ({what})" + ("" if "out" in dirs else " (direction not stated)"))
            if "in" in dirs:
                gets[a].append(f"{b} ({what})")
                gives[b].append(f"{a} ({what})")
        for p in (a, b):
            ids[p] += i["ids"]
    open_by = defaultdict(list)
    for pid in F.open_ports():
        e = F.index.elements[pid]
        lab = F.part_label(pid)
        pd = _port_def(F.index, pid)
        eff = _payload(F.index, pd, flip=e.conjugated)
        col = "gives" if eff and eff[0]["direction"] == "out" else "gets"
        open_by[(lab.split(".")[0], col)].append(e.name)
        ids[lab.split(".")[0]].append(pid)
    rows = []
    for r in F.top:
        p = r["path"]
        recv = ", ".join(_dedupe(gets[p])) or "nothing in the model"
        give = ", ".join(_dedupe(gives[p])) or "nothing in the model"
        if open_by.get((p, "gets")):
            recv += f" ({_join_and(open_by[(p, 'gets')])} {'is' if len(open_by[(p, 'gets')]) == 1 else 'are'} open)"
        if open_by.get((p, "gives")):
            give += f" ({_join_and(open_by[(p, 'gives')])} {'is' if len(open_by[(p, 'gives')]) == 1 else 'are'} open)"
        rows.append(([p, recv, give], [r["usage"]] + ids[p]))
    return [_table(["Part", "Receives from", "Gives to"], rows, "interfaces")]


def _verifier_orphans(q):
    flags = []
    if not q["satisfied_by"]:
        flags.append("no design element")
    if not q["verified_by"]:
        flags.append("no verification")
    return ", ".join(flags) or "none"


def _b_se_trace(F, final):
    if not F.reqs:
        return [_empty("The model has no requirements.")]
    rows = []
    for q in F.reqs:
        rows.append(([F.sid(q["id"]), F.name(q["defined_by"]) if q["defined_by"] else "none", q["doc"] or "none",
                      "; ".join(q["limits"]) or "none", q["subject"] or "none",
                      ", ".join(F.sid(x) for x in q["satisfied_by"]) or "none",
                      ", ".join(F.sid(x) for x in q["verified_by"]) or "none", F.verify_text(q),
                      _verifier_orphans(q)],
                     [q["id"], q["defined_by"]] + q["satisfied_by"] + q["verified_by"]))
    contained = sum(1 for q in F.reqs if F.index.elements[q["id"]].parent
                    and F.index.elements[F.index.elements[q["id"]].parent].kind in ("requirement", "requirement def"))
    return [_table(["Requirement", "Defined by", "Statement", "Limits", "Subject", "Satisfied by", "Verified by",
                    "Verification method", "Orphan flags"], rows, "requirement_table"),
            _text("The parser records requirement containment only (no derive or refine links are read); "
                  f"{contained} requirement{'' if contained == 1 else 's'} sit inside another requirement.",
                  "parser", source="requirement_table")]


def _b_se_interfaces(F, final):
    idx = F.index
    ports = [e for e in idx.elements.values() if e.kind == "port"]
    flows = [i for i in F.ifaces if i["kind"] == "flow"]
    if not ports and not flows:
        return [_empty("The model has no ports.")]
    conns = defaultdict(list)
    for r in idx.relations:
        if r.kind == "connect" and r.resolved:
            conns[r.src].append((r.dst, r.label))
            conns[r.dst].append((r.src, r.label))
    rows = []
    for e in ports:
        pd = _port_def(idx, e.id)
        payload = _payload(idx, pd)
        carries = "; ".join(f"{p['name']} ({', '.join(x for x in (p['direction'], 'conjugated' if e.conjugated else '') if x)})"
                            if (p["direction"] or e.conjugated) else p["name"] for p in payload) or "nothing declared"
        other = "; ".join(f"{_name(idx, idx.elements[o].parent)}::{_name(idx, o)}" + (f" via {lab}" if lab else "")
                          for o, lab in conns[e.id]) or "none"
        units = ("no attributes" if not payload else "units" if all(_is_quantity(p_e.type) for p_e in
                 (idx.elements[p["id"]] for p in payload)) else "no units")
        checks = "; ".join(["connected" if conns[e.id] else "not connected", "typed" if pd else "not typed", units])
        rows.append(([f"{_name(idx, e.parent)}::{e.name}", ("~" if e.conjugated else "") + (F.name(pd) if pd else (e.type or "none")),
                      carries, other, checks], [e.id, pd] + [o for o, _ in conns[e.id]]))
    for i in flows:
        item = i.get("item_name") or "none"
        names = ", ".join(p["name"] for p in i["payload"]) or "nothing declared"
        units = "no attributes" if not i["payload"] else "no units" if not all(
            _is_quantity(idx.elements[p["id"]].type) for p in i["payload"]) else "units"
        rows.append(([f"flow {i['src_label']} to {i['dst_label']}", f"item {item}", names, "not via ports",
                      ("typed by item; " if i["item_def"] else "not typed; ") + units], i["ids"]))
    return [_table(["Port", "Port definition", "Carries", "Connected to", "Checks"], rows, "interfaces, rule_checks")]


def _chain_text(F, rels) -> str:
    nxt = OrderedDict()
    for r in rels:
        nxt.setdefault(r.src, []).append(r.dst)
    dsts = {d for v in nxt.values() for d in v}
    heads = [s for s in nxt if s not in dsts]
    if len(heads) == 1 and all(len(v) == 1 for v in nxt.values()):
        chain, seen = [heads[0]], {heads[0]}
        while chain[-1] in nxt and nxt[chain[-1]][0] not in seen:
            chain.append(nxt[chain[-1]][0])
            seen.add(chain[-1])
        return ", then ".join(F.name(c) for c in chain)
    return "; ".join(f"{F.name(r.src)} then {F.name(r.dst)}" for r in rels)


def _activities(F):
    owners = OrderedDict()
    for r in F.index.relations:
        if r.kind == "succession" and r.resolved and r.dst in F.index.elements:
            owners.setdefault(F.index.elements[r.dst].parent, []).append(r)
    return owners


def _b_se_behavior(F, final):
    idx = F.index
    blocks = []
    machines = [m for m in _state_machines(idx) if m[0]]
    outgoing = defaultdict(list)
    for r in idx.relations:
        if r.kind == "transition" and r.resolved:
            outgoing[r.src].append(r)
    for owner, states, rels in machines:
        rows, reach = [], {r.dst for r in rels}
        for s in states:
            inc = [("initial" if r.kind == "initial" else f"{F.name(r.src)}" + (f" on {r.label}" if r.label else " (no trigger)"))
                   for r in rels if r.dst == s]
            out = [f"{F.name(r.dst)}" + (f" on {r.label}" if r.label else " (no trigger)") for r in outgoing[s]]
            rows.append(([F.name(s), "; ".join(inc) or "none", "; ".join(out) or "none",
                          "yes" if s in reach else "no", "no" if outgoing[s] else "yes"],
                         [s] + [r.src for r in rels if r.dst == s] + [r.dst for r in outgoing[s]]))
        if rows:
            blocks.append(_table(["State", "Incoming (from, trigger)", "Outgoing (to, trigger)", "Reachable", "Terminal"],
                                 rows, "views_text.behavior_view, rule_checks", f"State machine {F.name(owner)}"))
    acts = _activities(F)
    if acts:
        rows = [([F.name(o), _chain_text(F, rels)], [o] + [x for r in rels for x in (r.src, r.dst)])
                for o, rels in acts.items()]
        blocks.append(_table(["Activity", "Action chain"], rows, "views_text.behavior_view"))
    ucs = [e for e in idx.elements.values() if e.kind in ("use case def", "use case") and not e.name.startswith("<")]
    if ucs:
        rows = []
        for u in ucs:
            kids = [idx.elements[c] for c in u.children]
            subj = ", ".join((k.type or k.name).split("::")[-1] for k in kids if k.kind == "subject") or "none"
            actors = ", ".join(f"{k.name}" + (f" : {k.type}" if k.type else "") for k in kids if k.kind == "actor") or "none"
            linked = [r for r in idx.relations if r.kind in ("includes", "performs") and r.src == u.id and r.resolved]
            rows.append(([u.name, subj, actors, ", ".join(F.name(r.dst) for r in linked) or "none"],
                         [u.id] + [r.dst for r in linked]))
        blocks.append(_table(["Use case", "Subject", "Actors", "Linked behavior"], rows, "views_text.behavior_view"))
    if not blocks:
        return [_empty("The model has no behavior.")]
    k = lambda kind: sum(1 for r in F.links if r.kind == kind)  # noqa: E731
    blocks.append(_text(f"Links between behavior and structure: {k('performs')} perform, {k('exhibits')} exhibit, "
                        f"{k('allocate')} allocate.", "parser", source="relations"))
    return blocks


def _consistency(F):
    """[(finding, names, rule, ids)] from the parser rules of docs/REPORT_SPEC.md 4.3."""
    idx, out = F.index, []
    unsat = [q for q in F.reqs if not q["satisfied_by"]]
    if unsat:
        out.append(("Requirement has no design element", [q["name"] for q in unsat], "requirement not satisfied",
                    [q["id"] for q in unsat]))
    for q in F.reqs:
        named = []
        for r in F.tree[1:]:
            part = r["path"].split(".")[-1]
            if q["doc"] and re.search(rf"\b{re.escape(part)}\b", q["doc"], re.I) and not any(
                    r["path"] in F.covered(s) for s in q["satisfied_by"]):
                named.append(r)
        if named:
            out.append((f"{q['name']}: requirement text names parts that do not satisfy it ("
                        + ", ".join(f'"{r["path"].split(".")[-1]}"' for r in named) + ")",
                        [q["name"]] + [r["path"] for r in named], "text mention",
                        [q["id"]] + [r["usage"] for r in named]))
    behavior = [e for e in idx.elements.values() if e.kind in ("action def", "state def")]
    if behavior and not F.links:
        out.append(("Behavior is not linked to structure", [e.name for e in behavior],
                    "no perform, exhibit or allocate", [e.id for e in behavior]))
    ucs = [e for e in idx.elements.values() if e.kind in ("use case def", "use case") and not e.name.startswith("<")]
    unlinked = [u for u in ucs if not any(r.kind in ("includes", "performs") and r.src == u.id and r.resolved
                                          for r in idx.relations)]
    if unlinked:
        out.append(("Use cases link to no action or state", [u.name for u in unlinked], "no include or perform",
                    [u.id for u in unlinked]))
    for g in _unbound_analysis(idx):
        u = g["usage"]
        kind = "Constraint" if u.kind == "constraint" else "Calculation"
        names = [p.name for p in g["params"]]
        out.append((f"{kind} inputs not bound", [f"{F.sid(u.id)} ({', '.join(names)})"], "analysis input not bound",
                    [u.id] + [p.id for p in g["params"]]))
    loose = [c for c in F.limits if not c["attribute"]]
    if loose:
        out.append(("Requirement limits named in no constraint", [c["limit_name"] for c in loose],
                    "limit not constrained", [c["limit_id"] for c in loose]))
    return out


def _b_se_consistency(F, final):
    rows = _consistency(F)
    blocks = []
    if rows:
        blocks.append(_table(["Finding", "Elements", "Rule"],
                             [([f, _names_cell(n, 6), r], ids) for f, n, r, ids in rows], "consistency rules"))
    synth = _synthesis(final)
    parser_ids = [set(ids) for *_, ids in rows]
    extra = []
    for c in (synth.get("cross_checks") or []) if synth else []:
        ids = [i for i in (c.get("ids") or []) if i in F.index.elements]
        text = " ".join(str(c.get("text", "")).split())
        if text and not (ids and any(set(ids) <= p for p in parser_ids)):
            extra.append(_text(text, "synthesis", ids, "synthesis.cross_checks"))
    if not rows and not extra:
        return [_empty("No cross-view inconsistencies found by the parser rules.")]
    return blocks + extra


def _b_se_quality(F, final):
    rows = [([r["n"], r["question"], r["count"], r["result"], r["source"]], []) for r in F.quality["rows"]]
    return [_table(["#", "Question", "Model count", "Result", "Source"], rows, "quality_checks")]


def _b_se_packages(F, final):
    idx = F.index
    pkgs = [e for e in idx.elements.values() if e.kind == "package"]
    if not pkgs:
        return [_empty("The model has no packages.")]
    rows = []
    for p in pkgs:
        kids = [idx.elements[c] for c in p.children if not idx.elements[c].name.startswith("<")]
        counts = OrderedDict()
        for k in kids:
            counts[k.kind] = counts.get(k.kind, 0) + 1
        rows.append(([F.sid(p.id) if F.sid(p.id) != p.id else p.name, str(len(kids)),
                      ", ".join(_kind_plural(k, n) for k, n in counts.items()) or "none"], [p.id]))
    blocks = [_table(["Package", "Members", "Kinds of members"], rows, "package_tree")]
    imps = package_tree(idx)["imports"]
    if imps:
        text = ", ".join(i["to"] + ("" if i["resolved"] else " (library)") for i in imps)
        blocks.append(_text(f"Imports: {text}.", "parser", source="package_tree"))
        if any(i["to"] == "ISQ" for i in imps) and not any(_is_quantity(a.type) for a in idx.elements.values()
                                                             if a.kind == "attribute"):
            blocks.append(_text("ISQ is imported but no attribute is typed by a quantity type.", "parser",
                                source="package_tree"))
    return blocks


SECTIONS = {   # id: (title, purpose, builder)
    "me.parts": ("Parts and their properties",
                 "Show the product breakdown and every value the model gives for each part.", _b_me_parts),
    "me.interfaces": ("What crosses each boundary",
                      "Show every part-to-part interface and every open port.", _b_me_interfaces),
    "me.requirements": ("Requirements on each part",
                        "Show which limits apply to which part and whether each is verified.", _b_me_requirements),
    "me.equations": ("Equations and limit checks",
                     "Show the equations, what they are bound to, and whether any limit can be checked.",
                     _b_me_equations),
    "me.modes": ("Operating modes", "Short list of modes and triggers that can act on hardware.", _b_me_modes),
    "pm.scope": ("Scope at a glance", "Counts of what the model contains.", _b_pm_scope),
    "pm.scorecard": ("Requirements scorecard",
                     "Which requirements have a design element and a verification case; snapshot only.",
                     _b_pm_scorecard),
    "pm.readiness": ("Review readiness checks", "Allocated-baseline tests a review asks about, as counts.",
                     _b_pm_readiness),
    "pm.gaps": ("Model gaps, ranked", "The shared gap list with its stated ranking rule; not risks.", _b_pm_gaps),
    "pm.dependencies": ("Which parts depend on which",
                        "Top-level parts and what each receives from and gives to the others.", _b_pm_dependencies),
    "se.trace": ("Traceability matrix",
                 "Every requirement with its links, orphan flags and a verification method column.", _b_se_trace),
    "se.interfaces": ("Interface inventory and port checks",
                      "Every port with type, payload, connection and checks.", _b_se_interfaces),
    "se.behavior": ("Behavior", "States, transitions, triggers, reachability, activities, use cases and their links.",
                    _b_se_behavior),
    "se.consistency": ("Cross-view consistency findings",
                       "Disagreements between requirements, structure, behavior and parametrics.", _b_se_consistency),
    "se.quality": ("Model-quality checklist", "Pass or fail against model-completeness questions.", _b_se_quality),
    "se.packages": ("Package organization", "Short tree with member counts and imports.", _b_se_packages),
}


def _synthesis(final):
    s = final.get("synthesis") or {}
    return (s.get("output") or {}) if s.get("validated") else {}


# ==========================================================================
# shared skeleton sections
# ==========================================================================

def _b_system_brief(F, final):
    idx, synth = F.index, _synthesis(final)
    if not F.soi:
        blocks = [_empty("The parser could not identify a system of interest.")]
    else:
        soi = idx.elements[F.soi]
        rows = [(["System of interest", soi.name + (f': "{soi.doc}"' if soi.doc else "")], [F.soi])]
        tops = [r["path"] for r in F.top]
        rows.append((["Top-level parts", ", ".join(tops) if tops else "No parts under the system of interest."],
                     [r["usage"] for r in F.top]))
        acts = _activities(F)
        steps_fallback = False
        if acts:
            owner, rels = max(acts.items(), key=lambda kv: len(kv[1]))
            rows.append(([f"Operating steps ({F.name(owner)})", _chain_text(F, rels)],
                         [owner] + [x for r in rels for x in (r.src, r.dst)]))
        elif synth.get("operational_story"):
            steps_fallback = True
        else:
            rows.append((["Operating steps", "The model defines no operating sequence."], []))
        ucs = [e for e in idx.elements.values() if e.kind in ("use case def", "use case") and not e.name.startswith("<")]
        uses = []
        for u in ucs:
            actors = [idx.elements[c].name for c in u.children if idx.elements[c].kind == "actor"]
            uses.append(u.name + (f" (actor: {', '.join(actors)})" if actors else ""))
        rows.append((["Uses", ", ".join(uses) if uses else "No use cases in this model."], [u.id for u in ucs]))
        blocks = [_table(["Item", "From the model"], rows, "part_tree, views_text")]
        if steps_fallback:
            story = " ".join(f"{s.get('step', n)}. {s.get('text', '')}".strip()
                             for n, s in enumerate(synth["operational_story"][:8], 1) if isinstance(s, dict))
            blocks.append(_text("Operating steps from the model summary: " + story, "synthesis",
                                [i for s in synth["operational_story"][:8] if isinstance(s, dict)
                                 for i in (s.get("ids") or []) if i in idx.elements], "synthesis.operational_story"))
    para = _paragraph(synth)
    if para:
        ids = [i for i in [(synth.get("soi") or {}).get("id")] if i in idx.elements]
        blocks.append(_text(para, "synthesis", ids, "synthesis.overview"))
    return blocks


def _paragraph(synth) -> str:
    if not synth:
        return ""
    purpose = " ".join(str((synth.get("soi") or {}).get("purpose", "")).split())
    overview = " ".join(str(synth.get("overview", "")).split())
    return " ".join(x for x in (purpose, overview) if x)


def _b_not_in_model(F, role):
    rows = [([r["item"], r["found"], ", ".join(r["names"]) or "", r["why"], r["evidence"]], r["ids"])
            for r in not_in_model(F.index, role)]
    return [_table(["Item", "Found in the model", "Matched elements", "Why this role needs it", "Evidence"], rows,
                   "not_in_model")]


def _next_gaps(F, role) -> list:
    return [g for g in F.gaps if role in g["roles"]][:5]


def _b_next_actions(F, role):
    gaps = _next_gaps(F, role)
    if not gaps:
        return [_empty("No next actions: the parser found no model gaps of the listed kinds.")]
    return [_text(f"{_action_sentence(g, role)} ({g['ref']})", "parser", g["ids"], "gap_list", ref=g["ref"])
            for g in gaps]


# ==========================================================================
# the narrative: prompt, parse, post-processing chain
# ==========================================================================

REPORT_SCHEMA = """{
  "type": "object",
  "required": ["bottom_line", "section_notes", "gap_notes", "questions"],
  "properties": {
    "bottom_line": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 420, "description": "at most 3 sentences, 60 words"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 6}}},
    "section_notes": {"type": "array", "maxItems": 6, "items": {"type": "object", "required": ["section", "text", "ids"],
      "properties": {"section": {"type": "string", "description": "a role section id from report_sections"},
                     "text": {"type": "string", "maxLength": 200, "description": "1 sentence, 30 words: what this section means for the reader"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "gap_notes": {"type": "array", "maxItems": 3, "items": {"type": "object", "required": ["ref", "text", "ids"],
      "properties": {"ref": {"type": "string", "pattern": "^G[0-9]+$"},
                     "text": {"type": "string", "maxLength": 200, "description": "1 sentence, 30 words: why this gap matters to this reader"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "questions": {"type": "array", "minItems": 2, "maxItems": 4, "items": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 170, "description": "one question, 25 words"},
                     "ref": {"type": "string", "description": "G number or empty"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}}
  }
}"""

_SECTION_CAP = 2600
_PM_RULES = [
    (re.compile(r"[$€£]|\b(?:USD|EUR)\b"), "currency"),
    (re.compile(r"%|\bpercent(?:age)?\b", re.I), "percentage"),
    (re.compile(r"\b(?:likely|unlikely|likelihood|probability|probabilities|probable|probably|chance)\b|\brisk of\b",
                re.I), "probability word"),
    (re.compile(r"\bQ[1-4]\b|\b(?:January|February|March|April|May|June|July|August|September|October|November|"
                r"December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b"), "date"),
]


def pm_rule_violation(text: str, index) -> str:
    """Why a project-manager narrative field breaks the counts-only rule, or an empty string."""
    for m in re.finditer(r"\b(?:19|20)\d{2}\b", text or ""):
        if not re.search(rf"\b{m.group(0)}\b", index.source):
            return "date"
    for pat, why in _PM_RULES:
        if pat.search(text or ""):
            return why
    return ""


def _compact_sections(index, sections) -> str:
    out = []
    for s in sections:
        lines = [f"SECTION {s['id']}: {s['title']}"]
        for b in s["blocks"]:
            if b["type"] == "table":
                if b.get("caption"):
                    lines.append(f"table: {b['caption']}")
                lines.append("columns: " + " | ".join(b["columns"]))
                for r in b["rows"]:
                    ids = ", ".join(_sid(index, i) for i in r["ids"][:4])
                    lines.append("- " + " | ".join(r["cells"]) + (f" || ids: {ids}" if ids else ""))
            else:
                ids = ", ".join(_sid(index, i) for i in b.get("ids", [])[:4])
                lines.append(b["text"] + (f" || ids: {ids}" if ids else ""))
        text = "\n".join(lines)
        out.append(text if len(text) <= _SECTION_CAP else text[:_SECTION_CAP] + "\n...(section truncated)")
    return "\n".join(out)


def _validated_context(final) -> dict:
    synth = _synthesis(final)
    pillars = {k: v for k, v in (final.get("pillars") or {}).items() if v.get("validated")}
    return {"soi": synth.get("soi"), "overview": synth.get("overview"),
            "operational_story": synth.get("operational_story"),
            "cross_checks": (synth.get("cross_checks") or [])[:12],
            "pillar_summaries": {k: v["output"]["summary"] for k, v in pillars.items()},
            "pillar_findings": {k: [{"text": f.get("text", ""), "ids": f.get("ids", [])}
                                    for f in (v["output"].get("findings") or [])[:6]] for k, v in pillars.items()}}


def narrative_prompt(index, role, persona, sections, gaps, final) -> list:
    nxt = "model author" if role == "se" else "systems engineer"
    rules = [f"You write the short narrative of a Final Report for a {persona.label}, who {persona.summary}.",
             f"READER BASELINE: {READER_BASELINE}",
             "Rules:",
             "- Write only about facts in REPORT SECTIONS, GAP LIST and VALIDATED CONTEXT. Never state a number, unit, "
             "limit or relation that is not in them. If the model does not give something, say it is not in the model; "
             "never fill the gap with typical values.",
             "- Cite element ids only from REPORT SECTIONS, copied as written there, and list in each \"ids\" the "
             "elements that sentence is about.",
             "- Use correct engineering terms and explain each SysML term once, on first use, in a few words.",
             "- Lengths: bottom_line at most 3 sentences and 60 words: what the system is, the state of the model for "
             "this reader, the first thing to act on. Every section note and gap note is one sentence of at most 30 "
             "words. Every question is one sentence of at most 25 words.",
             "- section_notes: at most one per section id in: " + ", ".join(s["id"] for s in sections
                                                                            if s["id"] in SECTIONS) + ".",
             "- gap_notes: at most 3, only for these G numbers: " + (", ".join(g["ref"] for g in gaps) or "(none)") + ".",
             f"- questions: 2 to 4 questions this reader should put to the {nxt}."]
    if role == "pm":
        rules.append("- Counts only: write no dates, costs, percentages, probabilities, likelihood or status colors. "
                     "Write counts as \"3 of 4\".")
    gap_lines = [f"- {g['ref']} | {g['type']} | {g['text']} || ids: " + ", ".join(_sid(index, i) for i in g["ids"][:4])
                 for g in gaps]
    ctx = json.dumps(_validated_context(final), indent=1)[:8000]
    task = ("TASK: report\n" + f"ROLE: {role}\n" + "\n".join(rules)
            + (f"\n\nPERSONA GUIDE (follow it):\n{persona.body}" if persona.body else "")
            + "\n\nREPORT SECTIONS (parser-built, cite only these ids):\n" + _compact_sections(index, sections)
            + "\n\nGAP LIST (what the reader sees as next actions):\n" + ("\n".join(gap_lines) or "(none)")
            + f"\n\nVALIDATED CONTEXT:\n{ctx}"
            + f"\n\nReturn one JSON object:\n{REPORT_SCHEMA}")
    return prompting.messages(index, task)


def _s(x) -> str:
    return " ".join(x.split()) if isinstance(x, str) else ""


def _ids(x) -> list:
    return [i for i in (x if isinstance(x, list) else []) if isinstance(i, str)]


def _fit(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", cut)]
    if ends:
        return cut[:ends[-1]].strip()
    return cut.rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _normalize(raw: dict, section_ids, gap_refs) -> dict:
    """The reply as a clean dict: the right shapes, the allowed section ids and G numbers, at most the schema counts."""
    bl = raw.get("bottom_line")
    bl = {"text": bl, "ids": []} if isinstance(bl, str) else bl if isinstance(bl, dict) else {}
    out = {"bottom_line": {"text": _s(bl.get("text")), "ids": _ids(bl.get("ids"))}, "section_notes": [],
           "gap_notes": [], "questions": []}
    seen = set()
    for n in raw.get("section_notes") if isinstance(raw.get("section_notes"), list) else []:
        if isinstance(n, dict) and n.get("section") in section_ids and n["section"] not in seen and _s(n.get("text")):
            seen.add(n["section"])
            out["section_notes"].append({"section": n["section"], "text": _s(n["text"]), "ids": _ids(n.get("ids"))})
    seen = set()
    for n in raw.get("gap_notes") if isinstance(raw.get("gap_notes"), list) else []:
        if isinstance(n, dict) and n.get("ref") in gap_refs and n["ref"] not in seen and _s(n.get("text")):
            seen.add(n["ref"])
            out["gap_notes"].append({"ref": n["ref"], "text": _s(n["text"]), "ids": _ids(n.get("ids"))})
    out["section_notes"], out["gap_notes"] = out["section_notes"][:6], out["gap_notes"][:3]
    for q in raw.get("questions") if isinstance(raw.get("questions"), list) else []:
        if isinstance(q, str):
            q = {"text": q}
        if isinstance(q, dict) and _s(q.get("text")):
            ref = q.get("ref") if q.get("ref") in gap_refs else ""
            out["questions"].append({"text": _s(q["text"]), "ref": ref, "ids": _ids(q.get("ids"))})
    out["questions"] = out["questions"][:4]
    return out


def _fields(nar):
    """(label, kind, item) for every model-written field, in report order."""
    yield "bottom_line", "bottom_line", nar["bottom_line"]
    for n in nar["section_notes"]:
        yield f"section_notes.{n['section']}", "section_note", n
    for n in nar["gap_notes"]:
        yield f"gap_notes.{n['ref']}", "gap_note", n
    for n, q in enumerate(nar["questions"], 1):
        yield f"questions.{n}", "question", q


def _postprocess(index, role, nar, allowed, checks) -> dict:
    """Post-processing chain of docs/REPORT_SPEC.md 5.1 after extract_json: length enforcement, id grounding,
    table scope, the project-manager rule."""
    for label, kind, item in _fields(nar):                                       # length enforcement
        fitted = _fit(item["text"], LIMITS[kind])
        if fitted != item["text"]:
            checks["truncated_fields"].append({"field": label, "from": len(item["text"]), "to": len(fitted)})
            item["text"] = fitted
    _, invented = ground_ids(index, nar)                                         # canonical ids
    checks["ungrounded_ids"] = sorted(set(checks["ungrounded_ids"]) | set(invented))
    for label, kind, item in _fields(nar):
        known = [i for i in item["ids"] if i in index.elements]
        scoped = [i for i in known if i in allowed]
        checks["out_of_scope_ids"] = sorted(set(checks["out_of_scope_ids"]) | (set(known) - set(scoped)))
        item["ids"] = _dedupe(scoped)[:ID_CAPS[kind]]
    if role == "pm":                                                             # removed, never edited
        for label, kind, item in _fields(nar):
            why = pm_rule_violation(item["text"], index)
            if why:
                checks["pm_rule_removed"].append({"field": label, "reason": why, "text": item["text"]})
                if kind == "bottom_line":
                    item["text"], item["ids"] = "", []
                else:
                    item["text"] = ""
        nar["section_notes"] = [n for n in nar["section_notes"] if n["text"]]
        nar["gap_notes"] = [n for n in nar["gap_notes"] if n["text"]]
        nar["questions"] = [n for n in nar["questions"] if n["text"]]
    return nar


def _tokens(s: str) -> set:
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))


def _map_claims(claims, blocks) -> tuple[list, list]:
    """Each claim goes to the model block whose ids include all of the claim's ids (best word overlap among those);
    a claim with no ids, or no matching block, goes by word overlap alone (at least 60 percent of its words)."""
    per, unmapped = [[] for _ in blocks], []
    for c in claims:
        cid, ctok = set(c.get("ids") or []), _tokens(c["text"])
        cands = [n for n, b in enumerate(blocks) if cid and cid <= set(b["ids"])] or []
        pool = cands or range(len(blocks))
        best, score = None, 0.0
        for n in pool:
            s = len(ctok & _tokens(blocks[n]["text"])) / max(1, len(ctok))
            if s > score:
                best, score = n, s
        if best is not None and (cands or score >= 0.6):
            per[best].append(c)
        else:
            unmapped.append(c)
    return per, unmapped


def _synthesis_check(vclient, vcfg, cfg, index, paragraph) -> dict:
    with _SYNTH_LOCK:                                    # the second and third role then find it in the LLM cache
        return check_claims(vclient, vcfg, index, paragraph, seed=cfg.seed + 71)


def _zero_check(error) -> dict:
    return {"claims": [], "counts": {"supported": 0, "contradicted": 0, "unsupported": 0, "irrelevant": 0},
            "fact_score": None, "error": error}


def _count_statements(sections) -> dict:
    n = {"parser": 0, "model": 0, "synthesis": 0}
    for s in sections:
        for b in s["blocks"]:
            if b["type"] == "table":
                n["parser"] += len(b["rows"])
            elif b["type"] == "text":
                n["parser" if b["prov"] == "parser" else b["prov"] if b["prov"] in n else "parser"] += \
                    1 if b["prov"] == "parser" else len(_sentences(b["text"])) if b["prov"] in n else 0
    total = n["parser"] + n["model"] + n["synthesis"]
    return {**n, "parser_share": round(n["parser"] / total, 3) if total else 1.0}


def _rendered_text(sections) -> str:
    """Everything a reader sees except section titles ("Next actions" would always match the term "action"). The
    column header "Item" is left out for the same reason."""
    bits = []
    for s in sections:
        for b in s["blocks"]:
            if b["type"] == "table":
                bits += [b.get("caption", "")] + [c for c in b["columns"] if c != "Item"]
                bits += [c for r in b["rows"] for c in r["cells"]]
            else:
                bits.append(b["text"])
    return "\n".join(bits)


def build_report(client, vclient, cfg, vcfg, index, final: dict, role: str) -> dict:
    """The Final Report for one role (JSON schema: docs/REPORT_SPEC.md 7.2). Parser sections first, then one narrative
    model call, its post-processing chain, and the claim check. A model failure leaves the tables intact."""
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    persona = get_persona(role)
    clients = list({id(client): client, id(vclient): vclient}.values())
    calls0, cached0 = sum(c.n_calls for c in clients), sum(c.n_cached for c in clients)
    F = Facts(index)
    checks = {"ungrounded_ids": [], "out_of_scope_ids": [], "pm_rule_removed": [], "numeric_flags": [],
              "truncated_fields": [], "unmapped_claims": [], "unknown_sections": []}

    # ---- parser sections ------------------------------------------------------------------------
    role_sections = []
    for sid in persona.report_sections:
        if sid not in SECTIONS or not sid.startswith({"mechanical": "me.", "pm": "pm.", "se": "se."}[role]):
            checks["unknown_sections"].append(sid)
            continue
        title, purpose, build = SECTIONS[sid]
        role_sections.append({"id": sid, "title": title, "purpose": purpose, "blocks": build(F, final)})
    bottom = {"id": "bottom_line", "title": "Bottom line", "purpose": "What the system is, the state of the model "
              "for this reader, the first thing to act on.", "blocks": [_empty(SUMMARY_UNAVAILABLE)]}
    brief = {"id": "system_brief", "title": "The system in brief", "purpose": "Facts from the parser and one summary "
             "paragraph.", "blocks": _b_system_brief(F, final)}
    nim = {"id": "not_in_model", "title": "Not in the model", "purpose": "Information this role's documents need that "
           "the model does not give.", "blocks": _b_not_in_model(F, role)}
    nxt = {"id": "next", "title": "Next actions and questions for the " + ("model author" if role == "se"
                                                                          else "systems engineer"),
           "purpose": "The first model gaps to close and questions to ask.", "blocks": _b_next_actions(F, role)}
    sections = [bottom, brief] + role_sections + [nim, nxt]
    allowed = {i for s in sections for b in s["blocks"]
               for i in ([x for r in b["rows"] for x in r["ids"]] if b["type"] == "table" else b.get("ids", []))}

    # ---- the one narrative call -----------------------------------------------------------------
    shown_gaps = _next_gaps(F, role) if role != "pm" else [g for g in F.gaps if "pm" in g["roles"]]
    prompt_sections = [brief] + role_sections + [nim]
    nar, narrative_error = None, ""
    try:
        text = call_json(client, cfg, narrative_prompt(index, role, persona, prompt_sections, shown_gaps, final),
                         cfg.seed + 61, model=cfg.synth_model)
        raw = extract_json(text)
        if not isinstance(raw, dict):
            raise ValueError("the reply is not a JSON object")
        nar = _normalize(raw, {s["id"] for s in role_sections}, {g["ref"] for g in shown_gaps})
        nar = _postprocess(index, role, nar, allowed, checks)
    except Exception as e:                                       # noqa: BLE001 - the tables must still be returned
        nar, narrative_error = None, f"narrative unavailable: {str(e)[:200]}"
    model_blocks = []

    def mb(text, ids, source, section, **extra):
        b = _text(text, "model", ids, source, **extra)
        model_blocks.append({"section": section, "block": b, "text": text, "ids": b["ids"]})
        return b

    if nar:
        if nar["bottom_line"]["text"]:
            bottom["blocks"] = [mb(nar["bottom_line"]["text"], nar["bottom_line"]["ids"], "narrative.bottom_line",
                                   "bottom_line")]
        for n in nar["section_notes"]:
            sec = next(s for s in role_sections if s["id"] == n["section"])
            sec["blocks"].append(mb(n["text"], n["ids"], "narrative.section_note", n["section"]))
        notes = {n["ref"]: n for n in nar["gap_notes"]}
        if role == "pm":
            gaps_sec = next((s for s in role_sections if s["id"] == "pm.gaps"), None)
            if gaps_sec:
                gaps_sec["blocks"] += [mb(n["text"], n["ids"], "narrative.gap_note", "pm.gaps", ref=n["ref"])
                                       for n in nar["gap_notes"]]
            nxt_blocks = nxt["blocks"]
        else:
            nxt_blocks = []
            for b in nxt["blocks"]:
                nxt_blocks.append(b)
                if b.get("ref") in notes:
                    n = notes[b["ref"]]
                    nxt_blocks.append(mb(n["text"], n["ids"], "narrative.gap_note", "next", ref=n["ref"]))
        nxt["blocks"] = nxt_blocks
        if len(nar["questions"]) >= 2:
            nxt["blocks"] += [mb(q["text"], q["ids"], "narrative.question", "next", ref=q["ref"])
                              for q in nar["questions"]]
    if not any(b["block"]["source"] == "narrative.question" for b in model_blocks):
        nxt["blocks"].append(_empty(NO_QUESTIONS))

    # ---- fact checks and bookkeeping -----------------------------------------------------------
    for mbk in model_blocks:
        flags = numeric_hints(index, mbk["text"])
        if flags:
            checks["numeric_flags"].append({"section": mbk["section"], "text": mbk["text"], "flags": flags})
    if not cfg.claim_check:
        fact = _zero_check("fact check is switched off (CLAIM_CHECK)")
    elif not model_blocks:
        fact = _zero_check("no model-written text to check")
    else:
        fact = check_claims(vclient, vcfg, index, "\n".join(m["text"] for m in model_blocks),
                            seed=cfg.seed + 67)
    per_block, unmapped = _map_claims(fact["claims"], model_blocks)
    checks["unmapped_claims"] = unmapped
    synth = _synthesis(final)
    paragraph = _paragraph(synth)
    if paragraph and cfg.claim_check:
        syn_check = _synthesis_check(vclient, vcfg, cfg, index, paragraph)
    else:
        syn_check = _zero_check("no summary paragraph to check" if not paragraph else "fact check is switched off")
    if narrative_error:
        checks["narrative_error"] = narrative_error

    provenance = []
    for mbk, claims in zip(model_blocks, per_block):
        provenance.append({"section": mbk["section"], "prov": "model", "text": mbk["text"], "ids": mbk["ids"],
                           "claims": claims})
    for s in sections:
        for b in s["blocks"]:
            if b["type"] == "text" and b["prov"] == "synthesis":
                provenance.append({"section": s["id"], "prov": "synthesis", "text": b["text"], "ids": b["ids"],
                                   "claims": syn_check["claims"] if b["source"] == "synthesis.overview" else []})

    pillars = final.get("pillars") or {}
    trust = {"pillars_validated": [k for k, v in pillars.items() if v.get("validated")],
             "pillars_failed": [k for k, v in pillars.items() if not v.get("validated")],
             "synthesis_validated": bool((final.get("synthesis") or {}).get("validated")),
             "fact_check": {"counts": fact["counts"], "fact_score": fact["fact_score"], "error": fact["error"],
                            "claims_capped": len(fact["claims"]) >= MAX_CLAIMS},
             "synthesis_check": {"counts": syn_check["counts"], "fact_score": syn_check["fact_score"],
                                 "error": syn_check["error"], "checked": bool(paragraph and syn_check["claims"])},
             "parser_warnings": len(index.warnings), "statements": _count_statements(sections)}
    header = {"model_name": os.path.basename(final.get("filename") or ""),
              "source_sha256": hashlib.sha256((final.get("source") or index.source).encode("utf-8")).hexdigest()[:12],
              "analysis_key": final.get("key", ""), "analysis_date": final.get("created", ""),
              "report_date": time.strftime("%Y-%m-%d"), "audience": persona.label,
              "reader_baseline": READER_LINE, "trust": trust}
    calls = sum(c.n_calls for c in clients) - calls0
    hits = sum(c.n_cached for c in clients) - cached0
    return {"spec_version": SPEC_VERSION, "role": role, "header": header, "sections": sections,
            "glossary": glossary(_rendered_text(sections)), "provenance": provenance, "checks": checks,
            "usage": {"model_calls": calls, "cached": calls == 0 and hits > 0}}


# ==========================================================================
# Markdown export (docs/REPORT_SPEC.md 7.3)
# ==========================================================================

def _cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _md_table(b) -> list:
    out = [f"**{b['caption']}**", ""] if b.get("caption") else []
    out.append("| " + " | ".join(_cell(c) for c in b["columns"]) + " |")
    out.append("|" + "---|" * len(b["columns"]))
    out += ["| " + " | ".join(_cell(c) for c in r["cells"]) + " |" for r in b["rows"]]
    return out + [""]


def _label(b) -> str:
    return {"model": " (written by the model)", "synthesis": " (from the model summary)"}.get(b["prov"], "")


def _fact_phrase(fc) -> str:
    if fc.get("error") or fc.get("fact_score") is None and not sum(fc["counts"].values()):
        return "unavailable"
    c = fc["counts"]
    judged = c["supported"] + c["contradicted"] + c["unsupported"]
    return f"{c['supported']} of {judged} claims supported"


def to_markdown(report: dict) -> str:
    h, t = report["header"], report["header"]["trust"]
    st = t["statements"]
    total = st["parser"] + st["model"] + st["synthesis"]
    fc = t["fact_check"]
    cap = " (first 15 claims checked)" if fc.get("claims_capped") else ""
    syn = t.get("synthesis_check") or {}
    pillars = f"{len(t['pillars_validated'])} of {len(t['pillars_validated']) + len(t['pillars_failed'])} pillars validated"
    if t["pillars_validated"]:
        pillars += f" ({', '.join(t['pillars_validated'])})"
    if t["pillars_failed"]:
        pillars += f"; not validated: {', '.join(t['pillars_failed'])}"
    parts = [pillars, f"synthesis validated {'yes' if t['synthesis_validated'] else 'no'}",
             f"fact check {_fact_phrase(fc)}{cap}"]
    if syn.get("checked"):
        parts.append(f"summary paragraph fact check {_fact_phrase(syn)}")
    elif any(p["prov"] == "synthesis" for p in report["provenance"]):
        parts.append("summary paragraph fact check unavailable")
    parts += [f"parser warnings {t['parser_warnings']}", f"{st['parser']} of {total} statements built from the model file"]
    lines = [f"# Final Report: {h['model_name']} for the {h['audience']}", "",
             f"{h['model_name']} · source {h['source_sha256']} · analysis {h['analysis_key']} of {h['analysis_date']} "
             f"· report {h['report_date']}", "", f"Reader: {h['reader_baseline']}", "",
             "Trust: " + " · ".join(parts), "", TRUST_LINE, ""]
    for s in report["sections"]:
        lines += [f"## {s['title']}", ""]
        n = 0
        for b in s["blocks"]:
            if b["type"] == "table":
                lines += _md_table(b)
            elif b["type"] == "empty":
                lines += [b["text"], ""]
            elif s["id"] == "next" and b.get("source") == "gap_list":
                n += 1
                lines += [f"{n}. {b['text']}"]
            elif s["id"] == "next" and b["source"] == "narrative.gap_note":
                lines += [f"   *{b['text']}*{_label(b)}"]
            elif b["source"] == "narrative.question":
                lines += [f"- *{b['text']}*{_label(b)}"]
            elif b["prov"] in ("model", "synthesis"):
                ref = f"{b['ref']}: " if b.get("ref") else ""
                lines += [f"*{ref}{b['text']}*{_label(b)}", ""]
            else:
                lines += [b["text"], ""]
            if s["id"] == "next" and b.get("source") in ("gap_list", "narrative.gap_note", "narrative.question"):
                nxt = s["blocks"][s["blocks"].index(b) + 1:][:1]
                if not nxt or nxt[0].get("source") not in ("gap_list", "narrative.gap_note", "narrative.question"):
                    lines.append("")
    if report["glossary"]:
        lines += ["## Terms used in this report", ""]
        lines += [f"**{g['term']}**: {g['definition']}\n" for g in report["glossary"]]
    lines += ["## About this report", "", "| Section | Text | Elements | Fact check |", "|---|---|---|---|"]
    heads = {i.split("::")[0] for p in report["provenance"] for i in p["ids"]}
    strip = (heads.pop() + "::") if len(heads) == 1 and all("::" in i for p in report["provenance"] for i in p["ids"]) else ""
    idx_ids = lambda ids: ", ".join(i[len(strip):] if strip and i.startswith(strip) else i for i in ids)  # noqa: E731
    for p in report["provenance"]:
        c = p["claims"]
        verdict = ", ".join(f"{sum(1 for x in c if x['verdict'] == v)} {v}" for v in
                            ("supported", "contradicted", "unsupported", "irrelevant")
                            if any(x["verdict"] == v for x in c)) or "not checked"
        flags = [f for x in c for f in x.get("flags", [])]
        if flags:
            verdict += "; " + "; ".join(flags)
        lines.append(f"| {_cell(p['section'])} | {_cell(p['text'])}{_label(p)} | {_cell(idx_ids(p['ids']))} | "
                     f"{_cell(verdict)} |")
    return "\n".join(lines).rstrip() + "\n"
