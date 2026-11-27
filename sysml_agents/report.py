"""Final Report: one document per role per analyzed model (contract: docs/REPORT_SPEC.md).

The sentences live in the role templates (`report_templates/*.md.j2`); this module holds the parser helpers the facts
come from (`part_tree`, `interfaces`, `limit_checks`, `quality_checks`, `gap_list`, `not_in_model`, `Facts`), the short
model notes with their checks, `build_report` and `to_markdown`. Facts: `report_facts.py`. Plain names:
`report_names.py`. Rendering: `report_render.py`. Figures: `report_figures.py`.

A failed or malformed model reply never breaks the report: it is complete without the notes and the error is
recorded under `checks`.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import OrderedDict

from . import prompting
from .agents.base import call_json, extract_json
from .claims import MAX_CLAIMS, check_claims
from .personas import get as get_persona
from .synthesizer import READER_BASELINE
from .validate import ground_ids
from .validator import numeric_hints
from .parser import KEY_KINDS
from .views import guess_soi, parametrics, requirement_table, rule_checks, snippet
from .views import _type_def as type_def

SPEC_VERSION = "2"
ROLES = ("mechanical", "pm", "se")
MAX_TREE_DEPTH = 4
HEADER_LINE = "Built from the model file; notes marked written by the model were fact-checked."
HEADER_LINE_PLAIN = "Built from the model file."
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
LIMITS = {"lead": 520, "section_note": 200, "question": 170}
ID_CAPS = {"lead": 6, "section_note": 4, "question": 4}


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


def _dedupe(seq) -> list:
    return list(dict.fromkeys(x for x in seq if x))


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s]


def _kind_plural(kind: str, n: int) -> str:
    base = kind.replace(" def", " definition").replace("calc", "calculation")
    return f"{n} {base}{'' if n == 1 else 's'}"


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
        valued_ids, design_ids, analysis_ids = [], [], []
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
            valued_ids = [a.id for a in valued]
            design_ids = [a.id for a in d_hit + r_hit]
            analysis_ids = [a.id for a in a_hit]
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
        rows.append({"key": key, "item": label, "status": status, "detail": detail, "found": cell,
                     "ids": _dedupe(ids), "names": names, "why": why, "evidence": evidence, "valued": valued_ids,
                     "design_hit": design_ids, "analysis_hit": analysis_ids})
    return rows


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
# equation text (used by the facts builder)
# ==========================================================================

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


# ==========================================================================
# the short model notes: prompt, parse, post-processing chain
# ==========================================================================

REPORT_SCHEMA = """{
  "type": "object",
  "required": ["lead", "section_notes", "questions"],
  "properties": {
    "lead": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 520, "description": "executive summary lead, at most 80 words"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 6}}},
    "section_notes": {"type": "array", "maxItems": 7, "items": {"type": "object", "required": ["section", "text", "ids"],
      "properties": {"section": {"type": "string", "description": "a body section id of this report"},
                     "text": {"type": "string", "maxLength": 200, "description": "one sentence, at most 30 words: what this section means for you"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "questions": {"type": "array", "minItems": 2, "maxItems": 3, "items": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 170, "description": "one question, at most 25 words"},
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
    """Why a project-manager note breaks the counts-only rule, or an empty string."""
    for m in re.finditer(r"\b(?:19|20)\d{2}\b", text or ""):
        if not re.search(rf"\b{m.group(0)}\b", index.source):
            return "date"
    for pat, why in _PM_RULES:
        if pat.search(text or ""):
            return why
    return ""


def _compact_report(index, sections) -> str:
    """The first-pass body as compact text with the ids each section names, for the notes prompt."""
    out = []
    for s in sections:
        if s["appendix"]:
            continue
        lines = [f"SECTION {s['id']}: {s['title']}"]
        for b in s["blocks"]:
            if b["type"] == "text":
                lines.append(b["text"])
            elif b["type"] == "list":
                lines += [f"- {i}" for i in b["items"]]
            elif b["type"] == "figure":
                lines.append(f"[Figure {b['n']}: {b['caption']}]")
            elif b["type"] == "equation":
                lines.append(f"[Eq. ({b['n']}): {b['source']}]")
        text = "\n".join(lines)
        text = text if len(text) <= _SECTION_CAP else text[:_SECTION_CAP] + "\n...(section truncated)"
        out.append(text + "\n|| ids: " + ", ".join(_sid(index, i) for i in s["ids"][:30]))
    return "\n".join(out)


def _validated_context(final) -> dict:
    s = (final or {}).get("synthesis") or {}
    synth = (s.get("output") or {}) if s.get("validated") else {}
    pillars = {k: v for k, v in ((final or {}).get("pillars") or {}).items() if v.get("validated")}
    return {"soi": synth.get("soi"), "overview": synth.get("overview"),
            "operational_story": synth.get("operational_story"),
            "cross_checks": (synth.get("cross_checks") or [])[:12],
            "pillar_summaries": {k: v["output"]["summary"] for k, v in pillars.items()},
            "pillar_findings": {k: [{"text": f.get("text", ""), "ids": f.get("ids", [])}
                                    for f in (v["output"].get("findings") or [])[:6]] for k, v in pillars.items()}}


def notes_prompt(index, role, persona, sections, final) -> list:
    nxt = "model author" if role == "se" else "systems engineer"
    body = [s["id"] for s in sections if not s["appendix"]]
    rules = [f"You write the short notes of a Final Report for a {persona.label}, who {persona.summary}.",
             f"READER BASELINE: {READER_BASELINE}",
             "Rules:",
             "- Write only about facts in REPORT and VALIDATED CONTEXT. Never state a number, unit, limit or relation "
             "that is not in them. If the model does not give something, say \"the model does not state\" it; never fill "
             "the gap with typical values. Say \"the model states\" for what it does give.",
             "- Use the plain names as the report shows them, with the technical name in brackets once, for example "
             "\"overheating (OverTemp)\".",
             "- Never write a qualified path that contains \"::\". Use the plain name, with the short technical name "
             "in brackets the first time.",
             "- Cite element ids only from the \"ids\" lines of REPORT, copied as written there, and list in each "
             "\"ids\" the elements that note is about.",
             "- Lengths: lead at most 80 words: what the system is, the state of the model for this reader, the first "
             "thing to act on. Every section note is one sentence of at most 30 words. Every question is one sentence "
             "of at most 25 words.",
             "- section_notes: at most one per section id in: " + ", ".join(body) + ".",
             f"- questions: 2 or 3 questions this reader should put to the {nxt}."]
    if role == "pm":
        rules.append("- Counts only: write no dates, costs, percentages, probabilities, likelihood or status colors. "
                     "Write counts as \"3 of 4\".")
    ctx = json.dumps(_validated_context(final), indent=1)[:8000]
    task = ("TASK: report_notes\n" + f"ROLE: {role}\n" + "\n".join(rules)
            + (f"\n\nPERSONA GUIDE (follow it):\n{persona.body}" if persona.body else "")
            + "\n\nREPORT (the report as rendered, cite only these ids):\n" + _compact_report(index, sections)
            + f"\n\nVALIDATED CONTEXT:\n{ctx}"
            + f"\n\nReturn one JSON object:\n{REPORT_SCHEMA}")
    return prompting.messages(index, task)


def _s(x) -> str:
    t = " ".join(x.split()) if isinstance(x, str) else ""
    return "" if "<!--" in t or "-->" in t else t          # a note can never carry a template marker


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


def _normalize(raw: dict, section_ids) -> dict:
    """The reply as a clean dict: the right shapes, the allowed section ids, at most the schema counts."""
    lead = raw.get("lead")
    lead = {"text": lead, "ids": []} if isinstance(lead, str) else lead if isinstance(lead, dict) else {}
    out = {"lead": {"text": _s(lead.get("text")), "ids": _ids(lead.get("ids"))}, "section_notes": [], "questions": []}
    seen = set()
    for n in raw.get("section_notes") if isinstance(raw.get("section_notes"), list) else []:
        if isinstance(n, dict) and n.get("section") in section_ids and n["section"] not in seen and _s(n.get("text")):
            seen.add(n["section"])
            out["section_notes"].append({"section": n["section"], "text": _s(n["text"]), "ids": _ids(n.get("ids"))})
    out["section_notes"] = out["section_notes"][:7]
    for q in raw.get("questions") if isinstance(raw.get("questions"), list) else []:
        if isinstance(q, str):
            q = {"text": q}
        if isinstance(q, dict) and _s(q.get("text")):
            out["questions"].append({"text": _s(q["text"]), "ids": _ids(q.get("ids"))})
    out["questions"] = out["questions"][:3]
    return out


def _fields(nar):
    """(label, kind, item) for every model-written field, in report order."""
    yield "lead", "lead", nar["lead"]
    for n in nar["section_notes"]:
        yield f"section_notes.{n['section']}", "section_note", n
    for n, q in enumerate(nar["questions"], 1):
        yield f"questions.{n}", "question", q


_PATH = re.compile(r"[\w']+(?:::[\w']+)+")


def _replace_paths(index, text: str, plain: dict | None, found: list) -> str:
    """Replace every qualified path (A::B::C) in a note with the element's plain label when the id is known, else with
    its last segment. `plain` maps full element ids to plain labels. Replacements are appended to `found`."""
    def one(m):
        path = m.group(0)
        eid = next((c for c in (path, _root_prefix(index) + path) if c in index.elements), None)
        new = (plain or {}).get(eid) if eid else None
        new = new or path.split("::")[-1]
        found.append({"path": path, "with": new})
        return new
    return _PATH.sub(one, text)


def _postprocess(index, role, nar, allowed, checks, plain=None) -> dict:
    """Post-processing chain of docs/REPORT_SPEC.md section 7 after extract_json: qualified paths replaced, length
    enforcement, id grounding, scope check, the project-manager rule."""
    for label, kind, item in _fields(nar):                                       # no "::" paths in reader text
        found = []
        item["text"] = _replace_paths(index, item["text"], plain, found)
        checks.setdefault("paths_replaced", []).extend([{"field": label, **f} for f in found])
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
                item["text"] = ""
                if kind == "lead":
                    item["ids"] = []
        nar["section_notes"] = [n for n in nar["section_notes"] if n["text"]]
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


def _zero_check(error) -> dict:
    return {"claims": [], "counts": {"supported": 0, "contradicted": 0, "unsupported": 0, "irrelevant": 0},
            "fact_score": None, "error": error}


def _count_statements(sections) -> dict:
    """One statement is a sentence of a text block, a list item, a table row or a figure."""
    n = {"template": 0, "static": 0, "model": 0, "synthesis": 0, "figure": 0, "table": 0}
    for s in sections:
        for b in s["blocks"]:
            if b["type"] == "figure":
                n["figure"] += 1
            elif b["type"] == "table":
                n["table"] += sum(len(t["rows"]) for t in b["tables"])
            elif b["type"] == "equation":
                n["template"] += 1 + len(b["where"])
            elif b["type"] == "keypoints":
                n["template"] += len(b["items"])
            else:
                n[b["prov"]] += len(b["items"]) if b["type"] == "list" else len(_sentences(b["text"]))
    parser = n["template"] + n["figure"] + n["table"]
    total = parser + n["model"] + n["synthesis"]
    return {**n, "parser_share": round(parser / total, 3) if total else 1.0}


def _fact_check(vclient, vcfg, cfg, index, texts) -> dict:
    if not cfg.claim_check:
        return _zero_check("fact check is switched off (CLAIM_CHECK)")
    if not texts:
        return _zero_check("no model-written text to check")
    return check_claims(vclient, vcfg, index, "\n".join(texts), seed=cfg.seed + 67)


def _report_date() -> str:
    t = time.localtime()
    return f"{_MONTHS[t.tm_mon - 1]} {t.tm_mday}, {t.tm_year}"


def _assemble(role, persona, final, index, facts, sections, tracker, checks, trust, provenance, usage, front=None) -> dict:
    """The version 2 report JSON (docs/REPORT_SPEC.md section 10), with its Markdown."""
    model = facts["model"]
    for s in sections:
        s["ids"] = _dedupe(i for i in s["ids"] if i in index.elements)
    placed = {b["kind"]: b for s in sections for b in s["blocks"] if b["type"] == "figure"}
    figures = {}
    for k, fig in facts["figure_data"].items():
        b = placed.get(k)
        figures[k] = {**fig, "n": b["n"] if b else None, "caption": b["caption"] if b else ""}
    labels = [{"id": i, "name": facts["entities"][i]["name"], "plain": facts["entities"][i]["plain"],
               "kind_plain": facts["entities"][i]["kind_plain"], "source": facts["entities"][i]["source"]}
              for i in (tracker.order if tracker else []) if i in index.elements and i in facts["entities"]]
    from .report_render import default_front, titlecase
    front = {**default_front(facts), **(front or {})}
    header = {"model_name": model["plain"], "file": model["file"], "source_sha256": model["sha12"],
              "analysis_key": (final or {}).get("key", ""), "analysis_date": (final or {}).get("created", ""),
              "report_date": time.strftime("%Y-%m-%d"), "audience": facts["audience"],
              "line": HEADER_LINE if trust.get("notes_present") else HEADER_LINE_PLAIN,
              "title": front["title"], "subtitle": front["subtitle"], "role_line": front["prepared_for"],
              "role": titlecase(facts["audience"]),
              "meta_line": f"SysML Lens · {model['file']} · {_report_date()}"}
    report = {"spec_version": SPEC_VERSION, "role": role, "header": header, "sections": sections, "figures": figures,
              "labels": labels, "provenance": provenance, "trust": trust, "checks": checks, "usage": usage}
    report["markdown"] = to_markdown(report)
    return report


def build_report(client, vclient, cfg, vcfg, index, final: dict, role: str, template_dir=None, names_dir=None,
                 with_notes=None) -> dict:
    """The Final Report for one role (JSON: docs/REPORT_SPEC.md section 10). Plain names, then the render of the
    role's template. With notes (`with_notes`, default `cfg.report_notes`, off unless set) it also makes the short
    model notes with their checks and renders a second time; without notes there is one render and no model call
    beyond the plain names. A model failure leaves the report complete without notes; a template error returns no
    body and says where it is."""
    from .report_facts import build_facts
    from .report_names import check_equation_notes, count_sources, load_equation_notes, resolve_labels
    from .report_render import TemplateError, parse_front, parse_report, render

    if with_notes is None:
        with_notes = bool(getattr(cfg, "report_notes", False))
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    persona = get_persona(role)
    clients = list({id(client): client, id(vclient): vclient}.values())
    calls0, cached0 = sum(c.n_calls for c in clients), sum(c.n_cached for c in clients)
    checks = {"ungrounded_ids": [], "out_of_scope_ids": [], "pm_rule_removed": [], "numeric_flags": [],
              "truncated_fields": [], "unmapped_claims": [], "labels_rejected": [], "names_file_violations": [],
              "paths_replaced": [], "notes_error": "", "template_error": "", "equation_notes_violations": []}
    stem = os.path.splitext(os.path.basename((final or {}).get("filename") or ""))[0]
    labels, lchecks = resolve_labels(index, stem, client, cfg, names_dir)
    eq_notes = load_equation_notes(stem, names_dir) if stem else {}
    checks["equation_notes_violations"] = check_equation_notes(index, eq_notes)
    checks["labels_rejected"], checks["names_file_violations"] = lchecks["labels_rejected"], lchecks["names_file_violations"]
    if lchecks["labels_error"]:
        checks["labels_error"] = lchecks["labels_error"]
    pillars = (final or {}).get("pillars") or {}
    trust = {"pillars_validated": [k for k, v in pillars.items() if v.get("validated")],
             "synthesis_validated": bool(((final or {}).get("synthesis") or {}).get("validated")),
             "fact_check": {"supported": 0, "total": 0, "error": "", "counts": {}, "fact_score": None,
                            "claims_capped": False},
             "parser_warnings": len(index.warnings), "labels": count_sources(labels), "notes_present": False,
             "note_count": 0}

    def usage():
        calls = sum(c.n_calls for c in clients) - calls0
        hits = sum(c.n_cached for c in clients) - cached0
        return {"model_calls": calls, "cached": calls == 0 and hits > 0}

    def failed(err, facts):
        checks["template_error"] = str(err)
        return _assemble(role, persona, final, index, facts, [], None, checks,
                         {**trust, "statements": _count_statements([])}, [], usage())

    facts = build_facts(index, final, role, labels, None, trust, eq_notes)
    try:
        text1, tracker1 = render(facts, role, template_dir)
        sections1 = parse_report(text1, tracker1)
    except TemplateError as e:
        return failed(e, facts)
    trust["labels"] = count_sources({e["ref"]: {"source": e["source"]} for e in
                                     (facts["entities"][i] for i in tracker1.order if i in facts["entities"])})
    body = [s for s in sections1 if not s["appendix"]]
    allowed = {i for s in body for i in s["ids"] if i in index.elements}
    plain = {i: e["plain"] for i, e in facts["entities"].items()}

    if not with_notes:                                           # parser text only: one render, no notes call
        trust["fact_check"] = {"supported": 0, "total": 0, "error": "", "counts": _zero_check("")["counts"],
                               "fact_score": None, "claims_capped": False}
        trust["statements"] = _count_statements(sections1)
        return _assemble(role, persona, final, index, facts, sections1, tracker1, checks, trust, [], usage(),
                         parse_front(text1, facts))

    # ---- the notes call --------------------------------------------------------------------------
    nar = None
    try:
        text = call_json(client, cfg, notes_prompt(index, role, persona, sections1, final), cfg.seed + 61,
                         model=cfg.synth_model)
        raw = extract_json(text)
        if not isinstance(raw, dict):
            raise ValueError("the reply is not a JSON object")
        nar = _normalize(raw, {s["id"] for s in body})
        nar = _postprocess(index, role, nar, allowed, checks, plain)
        if len(nar["questions"]) < 2:
            nar["questions"] = []
    except Exception as e:                                       # noqa: BLE001 - the report is complete without notes
        nar, checks["notes_error"] = None, f"notes unavailable: {str(e)[:200]}"
    model_blocks = []
    notes = {"lead": "", "sections": {}, "questions": []}
    if nar:
        for label, kind, item in _fields(nar):
            if not item["text"]:
                continue
            if kind == "lead":
                notes["lead"], sec = item["text"], "summary"
            elif kind == "section_note":
                notes["sections"][label.split(".", 1)[1]], sec = item["text"], label.split(".", 1)[1]
            else:
                notes["questions"].append(item["text"])
                sec = "open_points"
            model_blocks.append({"section": sec, "field": "section." + sec if kind == "section_note" else label.split(".")[0],
                                 "text": item["text"], "ids": item["ids"]})
    for mb in model_blocks:
        flags = numeric_hints(index, mb["text"])
        if flags:
            checks["numeric_flags"].append({"section": mb["section"], "text": mb["text"], "flags": flags})
    fact = _fact_check(vclient, vcfg, cfg, index, [m["text"] for m in model_blocks])
    per_block, unmapped = _map_claims(fact["claims"], model_blocks)
    checks["unmapped_claims"] = unmapped
    c = fact["counts"]
    trust["fact_check"] = {"supported": c["supported"], "total": c["supported"] + c["contradicted"] + c["unsupported"],
                           "error": fact["error"], "counts": c, "fact_score": fact["fact_score"],
                           "claims_capped": len(fact["claims"]) >= MAX_CLAIMS}
    trust["notes_present"], trust["note_count"] = bool(model_blocks), len(model_blocks)

    # ---- the second render ---------------------------------------------------------------------
    facts = build_facts(index, final, role, labels, notes, trust, eq_notes)
    try:
        text2, tracker2 = render(facts, role, template_dir)
        sections = parse_report(text2, tracker2)
        front = parse_front(text2, facts)
    except TemplateError as e:
        return failed(e, facts)
    provenance = [{"section": m["section"], "field": m["field"], "text": m["text"], "ids": m["ids"], "claims": cl}
                  for m, cl in zip(model_blocks, per_block)]
    trust["statements"] = _count_statements(sections)
    return _assemble(role, persona, final, index, facts, sections, tracker2, checks, trust, provenance, usage(), front)


# ==========================================================================
# Markdown export (docs/REPORT_SPEC.md section 10)
# ==========================================================================

def _cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _md_table(t) -> list:
    out = ["| " + " | ".join(_cell(c) for c in t["columns"]) + " |", "|" + "---|" * len(t["columns"])]
    return out + ["| " + " | ".join(_cell(c) for c in r) + " |" for r in t["rows"]] + [""]


def _where_sym(sym) -> str:
    """A symbol of a display equation as LaTeX: numbers as written, names in italics."""
    import re as _re
    return sym if _re.fullmatch(r"[\d.]+", sym) else "\\mathit{" + sym.replace("_", "\\_") + "}"


def to_markdown(report: dict) -> str:
    """Title block (title, subtitle, role line, meta line), the header line, then the sections in order."""
    from .report_render import default_front
    h = report["header"]
    d = default_front({"model": {"plain": h["model_name"]}, "audience": h["audience"]})
    lines = [f"# {h.get('title') or d['title']}", "", f"*{h.get('subtitle') or d['subtitle']}*", "",
             h.get("role_line") or d["prepared_for"], "",
             h.get("meta_line") or f"SysML Lens · {h['file']} · {h['report_date']}", "",
             h.get("line") or HEADER_LINE_PLAIN, ""]
    if report["checks"].get("template_error"):
        lines += [f"**{report['checks']['template_error']}**", ""]
    for s in report["sections"]:
        lines += [f"## Reference appendix" if s["appendix"] else f"## {s['number']}. {s['title']}", ""]
        for b in s["blocks"]:
            if b["type"] == "figure":
                lines += [f"*Figure {b['n']}: {b['caption']}.*", ""]
            elif b["type"] == "equation":
                body = b["latex"] or "\\texttt{" + b["source"] + "}"
                lines += ["$$", f"{body} \\tag{{{b['n']}}}", "$$", ""]
                if b["where"]:
                    lines += ["where", ""] + [f"- ${_where_sym(w['symbol'])}$: {w['meaning']}"
                                             for w in b["where"]] + [""]
            elif b["type"] == "keypoints":
                lines += ["> **Key points**", ">"] + [f"> - {i}" for i in b["items"]] + [""]
            elif b["type"] == "table":
                lines += [f"### Table {b['letter']}. {b['title']}" if b["letter"] else f"### {b['title']}", ""]
                for t in b["tables"]:
                    lines += _md_table(t)
            elif b["type"] == "list":
                lines += [f"- *{i}*" if b["prov"] == "model" else f"- {i}" for i in b["items"]] + [""]
            elif b["prov"] == "model" and b.get("field") == "questions":
                lines += [f"{b['text']} (written by the model)", ""]
            elif b["prov"] == "model":
                lines += [f"*{b['text']}* (written by the model)", ""]
            else:
                lines += [b["text"], ""]
    return "\n".join(lines).rstrip() + "\n"
