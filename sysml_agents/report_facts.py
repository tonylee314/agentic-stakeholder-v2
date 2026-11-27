"""The facts dictionary every Final Report template reads (contract: docs/REPORT_SPEC.md section 3).

Pure functions over the parsed model: no model call. Everything is built from the parser helpers in `report.py` and
`views.py`; the plain names come in as `labels`. Every key is always present, empty when the model has nothing.
"""
from __future__ import annotations

import os
import re
from collections import Counter, OrderedDict

from .report import (Facts, _attr_groups, _behavior_links, _dedupe, _equation, _is_quantity, _kind_plural,
                     _payload, _plain_number, _port_def, _req_parts, _sid, _state_machines, _unbound_analysis,
                     _verification_methods, not_in_model)
from .report_figures import build_figures
from .report_names import rule_label
from .report_render import num, of
from .views import package_tree
from .views import _type_def as type_def

NIM_SHORT = {"mass": "mass properties", "coord": "coordinate systems", "units": "units", "tol": "tolerances",
             "dim": "dimensions", "mat": "materials", "load": "mechanical loads", "therm": "thermal conditions",
             "elec": "electrical power values", "iface": "interface responsibilities", "analyses": "review analyses",
             "margin": "margins", "vmethod": "verification methods", "vresults": "verification results",
             "owner": "requirement owners", "sched": "schedule", "cost": "costs", "risk": "risk ratings",
             "wbs": "work breakdown structure", "trend": "trends", "icd": "interface approval status",
             "alloc": "allocation history"}
QUALITY_SHORT = {"Q1": "requirement hierarchy", "Q2": "requirements linked to design", "Q3": "requirements verified",
                 "Q4": "parts that carry behavior", "Q5": "ports connected", "Q6": "ports and flows typed",
                 "Q7": "units on interface quantities", "Q8": "design values filled in", "Q9": "modes reachable",
                 "Q10": "elements documented", "Q11": "parser read everything"}
KIND_PLAIN = {"package": "package", "part def": "part definition", "part": "part", "port def": "port definition",
              "port": "port", "item def": "item", "item": "item", "attribute def": "attribute definition",
              "attribute": "attribute", "requirement def": "requirement definition", "requirement": "requirement",
              "verification def": "verification case", "verification": "verification case",
              "constraint def": "constraint", "constraint": "constraint use", "calc def": "calculation",
              "calc": "calculation use", "action def": "activity", "action": "action",
              "state def": "state machine", "state": "operating mode", "use case def": "use case",
              "use case": "use case", "actor": "actor", "interface": "interface", "interface def": "interface definition",
              "connection": "connection", "connection def": "connection definition", "flow": "flow",
              "analysis def": "analysis case", "analysis": "analysis case", "stakeholder": "stakeholder",
              "concern def": "concern", "concern": "concern", "enum def": "enumeration"}
STATUS_PLAIN = {"found": "found", "partial": "partly", "not found": "not found", "not in the model": "not in the model",
                "needs a second model version": "needs a second version of the model"}
_NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])")


def _doc(e) -> str:
    return " ".join((e.doc or "").split())


def constants_in(expr) -> list:
    """The numbers written inside an equation, in order of first appearance."""
    return _dedupe(_NUMBER.findall(expr or ""))


# ---- display equations: a small expression reader, so an equation can be set apart and typeset ----------------------

_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)|([A-Za-z_][\w.']*)|(==|<=|>=|!=|\*\*|[-+*/^()<>=,]))")
_REL = {"==": "=", "=": "=", "<=": "\\le", ">=": "\\ge", "<": "<", ">": ">", "!=": "\\ne"}
_REL_U = {"==": "=", "=": "=", "<=": "≤", ">=": "≥", "<": "<", ">": ">", "!=": "≠"}
_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3, "**": 3}


def _tokens(expr):
    pos, out = 0, []
    s = expr.strip()
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m or m.end() == pos:
            return None
        num_, name, op = m.groups()
        out.append(("num", num_) if num_ else ("name", name) if name else ("op", op))
        pos = m.end()
    return out


class _Reader:
    """Precedence reader: relation of sums of products of powers. Returns a tree of tuples, or raises ValueError."""

    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def relation(self):
        left = self.expr(1)
        kind, val = self.peek()
        if kind == "op" and val in _REL:
            self.take()
            left = ("rel", val, left, self.expr(1))
        if self.i != len(self.t):
            raise ValueError("unread tokens")
        return left

    def expr(self, min_prec):
        left = self.unary()
        while True:
            kind, val = self.peek()
            if kind != "op" or val not in _PREC or _PREC[val] < min_prec:
                return left
            self.take()
            right_assoc = val in ("^", "**")
            right = self.expr(_PREC[val] + (0 if right_assoc else 1))
            left = ("bin", "^" if val == "**" else val, left, right)

    def unary(self):
        kind, val = self.peek()
        if kind == "op" and val == "-":
            self.take()
            return ("neg", self.unary())
        return self.atom()

    def atom(self):
        kind, val = self.take()
        if kind == "num":
            return ("num", val)
        if kind == "name":
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.expr(1))
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.expr(1))
                if self.take() != ("op", ")"):
                    raise ValueError("missing )")
                return ("call", val, args)
            return ("name", val)
        if (kind, val) == ("op", "("):
            inner = self.expr(1)
            if self.take() != ("op", ")"):
                raise ValueError("missing )")
            return ("paren", inner)
        raise ValueError(f"unexpected {val!r}")


def _tex_name(n):
    return "\\mathit{" + n.replace("_", "\\_").replace("'", "") + "}"


def _tex(node):
    k = node[0]
    if k == "num":
        return node[1]
    if k == "name":
        return _tex_name(node[1])
    if k == "paren":
        return "\\left(" + _tex(node[1]) + "\\right)"
    if k == "neg":
        return "-" + _tex(node[1])
    if k == "call":
        return "\\operatorname{" + node[1].replace("_", "\\_") + "}\\left(" + ", ".join(_tex(a) for a in node[2]) + "\\right)"
    if k == "rel":
        return _tex(node[2]) + " " + _REL[node[1]] + " " + _tex(node[3])
    op, a, b = node[1], node[2], node[3]
    if op == "/":
        strip = lambda x: x[1] if x[0] == "paren" else x               # noqa: E731 - a fraction bar groups already
        return "\\frac{" + _tex(strip(a)) + "}{" + _tex(strip(b)) + "}"
    if op == "*":
        return _tex(a) + " \\cdot " + _tex(b)
    if op == "^":
        return "{" + _tex(a) + "}^{" + _tex(b[1] if b[0] == "paren" else b) + "}"
    return _tex(a) + " " + op + " " + _tex(b)


def _uni(node):
    k = node[0]
    if k in ("num", "name"):
        return node[1]
    if k == "paren":
        return "(" + _uni(node[1]) + ")"
    if k == "neg":
        return "−" + _uni(node[1])
    if k == "call":
        return node[1] + "(" + ", ".join(_uni(a) for a in node[2]) + ")"
    if k == "rel":
        return _uni(node[2]) + " " + _REL_U[node[1]] + " " + _uni(node[3])
    op, a, b = node[1], node[2], node[3]
    sym = {"*": "·", "-": "−", "/": "/", "+": "+", "^": "^"}[op]
    return _uni(a) + (sym if op == "^" else f" {sym} ") + _uni(b)


def math_forms(expr) -> dict | None:
    """{"latex", "unicode"} for an equation as the model writes it, or None when the reader cannot read it (the report
    then shows the source text). Names stay as written; `*` becomes a centered dot, `==` an equals sign, `a / b` a
    fraction in the LaTeX form."""
    toks = _tokens(expr or "")
    if not toks:
        return None
    try:
        tree = _Reader(toks).relation()
    except (ValueError, IndexError):
        return None
    return {"latex": _tex(tree), "unicode": _uni(tree)}


def _value_unit(a):
    """(value, unit) of an attribute: the text after `=`, with a bracketed unit split off when the model states one."""
    v = (a.value or "").strip()
    if not v:
        return None, None
    m = re.fullmatch(r"(.*?)\s*\[([^\]]+)\]", v)
    return (m.group(1).strip(), m.group(2).strip()) if m else (v, None)


class _Ents:
    """Builds and caches entities (docs/REPORT_SPEC.md 3.1). `registry` is every entity made, keyed by id."""

    def __init__(self, index, labels, soi, actor_defs, trigger_ids):
        self.index, self.labels, self.soi = index, labels, soi
        self.actor_defs, self.trigger_ids = actor_defs, trigger_ids
        self.registry = OrderedDict()
        names = Counter(e.name for e in index.elements.values() if not e.name.startswith("<"))
        self.dup_names = {n for n, c in names.items() if c > 1}

    def kind_plain(self, e) -> str:
        if e.id == self.soi:
            return "system (part definition)"
        if e.id in self.actor_defs:
            return "actor"
        if e.id in self.trigger_ids:
            return "trigger event"
        return KIND_PLAIN.get(e.kind, e.kind)

    def get(self, eid) -> dict:
        if eid in self.registry:
            return self.registry[eid]
        e = self.index.elements[eid]
        lab = self.labels.get(_sid(self.index, eid))
        parent = self.index.elements.get(e.parent) if e.parent else None
        d = {"id": eid, "ref": _sid(self.index, eid), "name": e.name, "plain": lab["label"] if lab else rule_label(e.name),
             "doc": _doc(e), "kind": e.kind, "kind_plain": self.kind_plain(e),
             "source": lab["source"] if lab else "rule", "owner_name": parent.name if parent else "",
             "ambiguous": e.name in self.dup_names}
        self.registry[eid] = d
        return d

    def pseudo(self, eid, name, plain, kind, kind_plain, ref=None) -> dict:
        if eid not in self.registry:
            self.registry[eid] = {"id": eid, "ref": ref or eid, "name": name, "plain": plain, "doc": "", "kind": kind,
                                  "kind_plain": kind_plain, "source": "rule", "owner_name": "", "ambiguous": False}
        return self.registry[eid]


def _ordered_steps(index, rels) -> list:
    """Action ids in succession order; a plain chain is followed, anything else keeps file order."""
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
        return chain
    return _dedupe([x for r in rels for x in (r.src, r.dst)])


def _gap_sentence(g, ents, full) -> str:
    rank, es = g["rank"], g["entities"]
    if rank in (1, 2):
        what = "no design element" if rank == 1 else "no verification case"
        return f"The {full(es[0], 'requirement')} has {what}."
    if rank == 3:
        return f"The {full(es[0])} on the {full(es[0]['owner'])} is never connected."
    if rank == 4:
        ps = [full(p) for p in g["params"]]
        many = len(ps) > 1
        names = ps[0] if not many else ", ".join(ps[:-1]) + " and " + ps[-1]
        return (f"The input{'s' if many else ''} {names} of the {full(es[0])} "
                f"{'are' if many else 'is'} not tied to {'design values' if many else 'a design value'}.")
    if rank == 5:
        return "No step or mode is assigned to a part: " + ", ".join(full(x) for x in es) + "."
    if rank == 6:
        k, n = g["count"], g["total"]
        return f"{of(k, n)} design {'value is' if k == 1 else 'values are'} empty."
    return f"{of(g['count'], g['total'])} attributes are not typed by a quantity type, so no unit is stated."


def _status_plain(index, row, ents, qc) -> str:
    key, status = row["key"], row["status"]
    plain = lambda ids: [ents.get(i)["plain"] for i in ids if i in index.elements]   # noqa: E731
    join = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]   # noqa: E731
    if key == "icd":
        if not qc["design"]:
            return "not in the model"
        return f"not in the model; {of(qc['design'] - qc['design_valued'], qc['design'])} design values are empty"
    if key == "wbs":
        return "not in the model; the part tree is not one"
    if key == "vresults" and "success criteria" in row["item"]:
        return "not in the model, nor success criteria, facility, phase or performing organization"
    if key == "analyses":
        defs = [e for e in index.elements.values() if e.kind in ("constraint def", "calc def")]
        have = f"the model has {num(len(defs))} equation{'' if len(defs) == 1 else 's'}" if defs else \
            "the model has no equations"
        return f"not in the model; {have}"
    if key == "units":
        return f"{status}: " + row["detail"].replace("are typed by a quantity type", "have a unit")
    if key == "vmethod":
        return f"{status}: " + row["detail"]
    if key == "owner" and status == "not found":
        return "not found: no owner or rationale attribute"
    if status == "found":
        return "found, with values for " + join(plain(row["valued"]))
    if status == "partial":
        design = plain(row["design_hit"])
        eq = plain(row["analysis_hit"])
        bits = []
        if design:
            bits.append(f"{join(design)} {'is' if len(design) == 1 else 'are'} named, with no value"
                        f"{'' if len(design) == 1 else 's'}")
        if eq and design:
            bits.append(f"{join(eq)} {'is' if len(eq) == 1 else 'are'} an equation input")
        elif eq:
            bits.append(f"only as an equation input ({join(eq)})")
        return "partly: " + "; ".join(bits)
    return STATUS_PLAIN[status]


def build_facts(index, final, role, labels, notes, trust, eq_notes=None) -> dict:
    """The facts dictionary for one role. `labels`: {ref: {"label", "source"}}. `notes` and `trust` are stored as given
    (empty notes on the first render). `eq_notes`: the researcher's constants and units per equation ref
    (`report_names.load_equation_notes`), empty when the names file has none."""
    eq_notes = eq_notes or {}
    F = Facts(index)
    soi = F.soi
    rels = index.relations
    elements = index.elements
    qc = F.quality["counts"]
    actor_defs = {r.dst for r in rels if r.kind == "actor" and r.resolved}
    trigger_ids = set()
    for r in rels:
        if r.kind == "transition" and r.label:
            t = index.resolve_id(r.label)
            if t:
                trigger_ids.add(t)
    ents = _Ents(index, labels, soi, actor_defs, trigger_ids)
    ent = ents.get

    def full(x, noun=""):
        s = x["plain"] + (f" {noun}" if noun else "")
        return s + (f" ({x['name']})" if x["plain"].lower() != x["name"].lower() else "")

    def with_value(a, **extra):
        v, u = _value_unit(elements[a.id] if hasattr(a, "id") else a)
        return {**ent(a.id), "value": v, "unit": u, "has_value": v is not None, **extra}

    fname = os.path.basename((final or {}).get("filename") or "") or "model.sysml"

    # ---- model, packages, imports ------------------------------------------------------------------
    top = package_tree(index)["tree"]
    root = top[0] if len(top) == 1 and top[0]["kind"] == "package" else None
    if root:
        model = {**ent(root["id"]), "doc": _doc(elements[root["id"]])}
    else:
        stem = os.path.splitext(fname)[0]
        model = ents.pseudo("<model>", stem, "model", "package", "model", ref="<model>")
    model = {**model, "file": fname, "sha12": _sha12(final, index)}
    pkg_nodes = [n for n in (root["children"] if root and "children" in root else [] if root else top)
                 if n["kind"] == "package"]
    packages = []
    for n in pkg_nodes:
        kids = n.get("children", [])
        kinds = OrderedDict()
        for k in kids:
            kinds[k["kind"]] = kinds.get(k["kind"], 0) + 1
        text = [(lambda w: f"{num(c)} {w.split(' ', 1)[1]}")(_kind_plural(k, c)) for k, c in kinds.items()]
        packages.append({**ent(n["id"]), "members": len(kids),
                         "kinds_text": text[0] if len(text) == 1 else ", ".join(text[:-1]) + " and " + text[-1] if text else ""})
    imports = [{"name": elements[r["to"]].name if r["to"] in elements else r["to"], "library": not r["resolved"]}
               for r in package_tree(index)["imports"]]

    # ---- attributes -----------------------------------------------------------------------------------
    design, _, _ = _attr_groups(index)
    every = [e for e in elements.values() if e.kind == "attribute" and not e.name.startswith("<")]
    attributes = [with_value(a, owner=ent(a.parent)) for a in design]
    attr_by_id = {a["id"]: a for a in attributes}

    # ---- requirements -----------------------------------------------------------------------------------
    def req_entity(row):
        limits, subject, _ = _req_parts(index, row)
        sat = [{**ent(s), "is_system": s == soi or any(t["depth"] == 0 and s in (t["usage"], t["def"]) for t in F.tree)}
               for s in row["satisfied_by"]]
        subj = type_def(index, subject) if subject else None
        found = []
        for t in F.tree[1:]:
            part = t["path"].split(".")[-1]
            if row["doc"] and re.search(rf"\b{re.escape(part)}\b", row["doc"], re.I) and not any(
                    t["path"] in F.covered(s) for s in row["satisfied_by"]):
                found.append(t)
        return {**ent(row["id"]), "doc": " ".join((row["doc"] or "").split()),
                "defined_by": ent(row["defined_by"]) if row["defined_by"] else None,
                "subject": ent(subj) if subj else None,
                "limits": [with_value(a) for a in limits], "satisfied_by": sat,
                "verified_by": [ent(v) for v in row["verified_by"]], "has_design": bool(sat),
                "verified": bool(row["verified_by"]), "method": F.verify_text(row),
                "mentions_unlinked": [ent(t["usage"] or t["def"]) for t in found]}
    requirements = [req_entity(r) for r in F.reqs]
    req_by_id = {r["id"]: r for r in requirements}
    verifiers = [e for e in elements.values() if e.kind in ("verification def", "verification")
                 and not e.name.startswith("<")]
    verifications = [{**ent(v.id), "method": ", ".join(_verification_methods(index, v.id)) or "not stated",
                      "verifies": [req_by_id[r.dst] for r in rels if r.kind == "verify" and r.resolved and r.src == v.id
                                   and r.dst in req_by_id]} for v in verifiers]

    # ---- parts ---------------------------------------------------------------------------------------------
    by_path, parts = {}, []
    for t in F.tree:
        uid = t["usage"] or t["def"]
        u = elements[t["usage"]] if t["usage"] else None
        by_path[t["path"]] = {**ent(uid), "doc": (_doc(u) if u else "") or " ".join((t["doc"] or "").split()),
                              "path": t["path"], "depth": t["depth"], "is_system": t["depth"] == 0}
    for t in F.tree:
        p = by_path[t["path"]]
        kids = [by_path[c if t["depth"] == 0 else f"{t['path']}.{c}"] for c in t["contains"]
                if (c if t["depth"] == 0 else f"{t['path']}.{c}") in by_path]
        satisfying = [r for r in F.reqs if any(s in (t["usage"], t["def"]) for s in r["satisfied_by"])]
        p.update(definition=ent(t["def"]) if t["def"] else ent(t["usage"]), contains=kids,
                 attributes=[attr_by_id[a["id"]] if a["id"] in attr_by_id else with_value(elements[a["id"]],
                             owner=ent(elements[a["id"]].parent)) for a in t["attributes"]],
                 ports=[], requirements=[req_by_id[r["id"]] for r in satisfying])
        parts.append(p)
    tops = [p for p in parts if p["depth"] == 1]
    usage_of_def = {}
    for t in F.tree:
        if t["usage"] and t["def"]:
            usage_of_def.setdefault(t["def"], t["path"])

    def part_for_port(port):
        path = usage_of_def.get(port.parent)
        return by_path[path] if path else ent(port.parent)

    # ---- ports, connections, flows ----------------------------------------------------------------------------
    linked = {}
    for r in rels:
        if r.kind == "connect" and r.resolved:
            linked[r.src], linked[r.dst] = r.dst, r.src
    open_ids = set(F.open_ports())
    ports = []
    for e in elements.values():
        if e.kind != "port":
            continue
        pd = _port_def(index, e.id)
        other = elements.get(linked.get(e.id))
        ports.append({**ent(e.id), "owner": part_for_port(e), "port_def": ent(pd) if pd in elements else None,
                      "conjugated": bool(e.conjugated), "connected": e.id in linked,
                      "connected_to": ({**ent(other.id), "owner": part_for_port(other)} if other else None),
                      "carries": [{**ent(c["id"]), "direction": c["direction"], "value": c["value"]}
                                  for c in _payload(index, pd, flip=bool(e.conjugated))]})
    port_by_id = {p["id"]: p for p in ports}
    for p in ports:
        for q in parts:
            if elements[p["id"]].parent in (q["definition"]["id"], q["id"]):
                q["ports"].append(p)
    open_ports = [port_by_id[i] for i in open_ids if i in port_by_id and elements[i].parent
                  and elements[elements[i].parent].kind == "part def"]
    open_ports.sort(key=lambda p: elements[p["id"]].line)

    def end_part(end, top_name):
        if top_name and top_name in by_path:
            return by_path[top_name]
        e = elements.get(end)
        pid = end if e and e.kind == "part" else (e.parent if e else None)
        return ent(pid) if pid in elements else ents.pseudo(f"?{end}", str(end), str(end), "part", "part")

    def end_port(end):
        return port_by_id.get(end) or (ent(end) if end in elements else ents.pseudo(f"?{end}", str(end), str(end), "port", "port"))

    def carried(items):
        return [{**ent(c["id"]), "direction": c["direction"], "value": c["value"]} for c in items]

    connections, flows = [], []
    for it in F.ifaces:
        a, b = end_part(it["src"], it["src_top"]), end_part(it["dst"], it["dst_top"])
        if it["kind"] == "connection":
            pdef = _port_def(index, it["src"])
            named = it["name"] != "(unnamed)"
            cands = [e for e in elements.values() if e.kind == "interface" and e.name == it["name"]] if named else []
            if cands:
                c = ent(cands[0].id)
            else:
                named = False
                c = ents.pseudo(f"{it['src']} -> {it['dst']}", f"{it['src_port'] or it['src']} to {it['dst_port'] or it['dst']}",
                                f"{a['plain']} to {b['plain']} connection", "connection", "connection",
                                ref=f"{_sid(index, it['src'])} -> {_sid(index, it['dst'])}")
            connections.append({**c, "named": named, "from_part": a, "to_part": b, "from_port": end_port(it["src"]),
                                "to_port": end_port(it["dst"]),
                                "port_def": ent(pdef) if pdef in elements else ents.pseudo(
                                    f"?{it['port_def']}", it["port_def"], it["port_def"], "port def", "port definition"),
                                "carries": carried(it["payload"])})
        else:
            item = ent(it["item_def"]) if it["item_def"] else ents.pseudo(
                f"?{it['item_name']}", it["item_name"] or "item", it["item_name"] or "item", "item def", "item")
            flows.append({"id": f"{it['src']} -> {it['dst']}", "item": item, "from_part": a, "to_part": b,
                          "carries": carried(it["payload"])})

    # ---- use cases and actors ------------------------------------------------------------------------------------
    use_cases = []
    for e in elements.values():
        if e.kind in ("use case def", "use case") and not e.name.startswith("<"):
            subj = next((r.dst for r in rels if r.kind == "subject" and r.src == e.id and r.resolved), None)
            acts = _dedupe(r.dst for r in rels if r.kind == "actor" and r.src == e.id and r.resolved)
            beh = _dedupe(r.dst for r in rels if r.kind in ("includes", "performs") and r.src == e.id and r.resolved)
            use_cases.append({**ent(e.id), "subject": ent(subj) if subj in elements else None,
                              "actors": [ent(a) for a in acts if a in elements],
                              "linked_behavior": [ent(b) for b in beh if b in elements]})
    actors = [{**ent(a), "use_cases": [u for u in use_cases if any(x["id"] == a for x in u["actors"])]}
              for a in _dedupe(r.dst for r in rels if r.kind == "actor" and r.resolved) if a in elements]
    stakeholders = [ent(e.id) for e in elements.values()
                    if e.kind in ("stakeholder", "concern", "concern def") and not e.name.startswith("<")]

    # ---- behavior --------------------------------------------------------------------------------------------------
    machines, transitions, modes = [], [], []
    for owner, states, mrels in _state_machines(index):
        if not owner or elements[owner].kind not in ("state def", "state"):
            continue
        reach = {r.dst for r in mrels if r.dst in states}
        own = []
        initial = None
        for r in mrels:
            trig = None
            if r.kind == "transition" and r.label:
                t = index.resolve_id(r.label)
                trig = ent(t) if t else ents.pseudo(f"?{r.label}", r.label, r.label, "attribute def", "trigger event")
            tr = {"from": ent(r.src) if r.kind == "transition" else None, "to": ent(r.dst), "trigger": trig,
                  "machine": ent(owner), "is_initial": r.kind == "initial"}
            own.append(tr)
            if r.kind == "initial":
                initial = ent(r.dst)
        transitions += own
        machines.append({**ent(owner), "states": [ent(s) for s in states], "initial": initial, "transitions": own})
        modes += [{**ent(s), "machine": ent(owner), "reachable": s in reach} for s in states]
    succ = OrderedDict()
    for r in rels:
        if r.kind == "succession" and r.resolved and r.dst in elements:
            succ.setdefault(elements[r.dst].parent, []).append(r)
    activities = [{**ent(o), "steps": [ent(s) for s in _ordered_steps(index, rr)]} for o, rr in succ.items() if o in elements]
    main = None
    if succ:
        top_owner = max(succ.items(), key=lambda kv: len(kv[1]))[0]
        main = next(a for a in activities if a["id"] == top_owner)
    behavior_links = [{"kind": r.kind, "from": ent(r.src), "to": ent(r.dst)} for r in _behavior_links(index)
                      if r.src in elements and r.dst in elements]

    # ---- equations ---------------------------------------------------------------------------------------------------
    ub = _unbound_analysis(index)
    binds = [r for r in rels if r.kind == "bind" and r.resolved]
    equations = []
    for d in (e for e in elements.values() if e.kind in ("constraint def", "calc def") and not e.name.startswith("<")):
        params = [elements[c] for c in d.children if elements[c].kind == "attribute"]
        usages = [r.src for r in rels if r.kind == "typed_by" and r.resolved and r.dst == d.id
                  and elements[r.src].kind in ("constraint", "calc")]
        inputs = [p for p in params if p.direction == "in"]
        free = None
        for u in usages:
            ids = {p.id for g in ub if g["usage"].id == u for p in g["params"]}
            free = ids if free is None else free & ids
        unbound = [p for p in inputs if free is None or p.id in free]
        bound = []
        for r in binds:
            for param, attr in ((r.src, r.dst), (r.dst, r.src)):
                if param in elements and elements[param].parent == d.id and attr in elements:
                    bound.append({"param": ent(param), "attribute": attr_by_id.get(attr) or with_value(elements[attr]),
                                  "equation": ent(d.id)})
                    break
        expr = _equation(index, d.id)
        note = eq_notes.get(_sid(index, d.id), {"constants": {}, "units": {}})
        consts = constants_in(expr)
        forms = math_forms(expr)
        symbols = []
        for p in params:
            if p.direction not in ("in", "out"):
                continue
            unit, src = note["units"].get(p.name), "researcher"
            if not unit and _is_quantity(p.type):
                unit, src = p.type.replace("'", "").split("::")[-1], "model"
            symbols.append({**ent(p.id), "symbol": p.name, "role": "output" if p.direction == "out" else "input",
                            "unit": unit or "", "unit_source": src if unit else ""})
        equations.append({**ent(d.id), "kind": "constraint" if d.kind == "constraint def" else "calculation",
                          "expression": expr, "constants": consts,
                          "latex": forms["latex"] if forms else "", "unicode": forms["unicode"] if forms else "",
                          "symbols": symbols,
                          "constants_explained": [{"value": c, "meaning": note["constants"][c]} for c in consts
                                                  if c in note["constants"]],
                          "constants_unexplained": [c for c in consts if c not in note["constants"]],
                          "inputs": [ent(p.id) for p in inputs],
                          "output": next((ent(p.id) for p in params if p.direction == "out"), None),
                          "used_in": [{**ent(u), "owner": ent(elements[u].parent)} for u in usages if elements[u].parent],
                          "bound": bound, "unbound": [ent(p.id) for p in unbound], "is_bound": bool(bound)})
    analysis_cases = [ent(e.id) for e in elements.values() if e.kind in ("analysis def", "analysis")
                      and not e.name.startswith("<")]

    # ---- limit checks -----------------------------------------------------------------------------------------------
    limit_checks = []
    for lc in F.limits:
        if not lc["attribute"]:
            reason = "no_attribute"
        elif lc["value"] is None or not str(lc["value"]).strip():
            reason = "no_value"
        elif _plain_number(lc["value"]) is None:
            reason = "not_number"
        elif _plain_number(lc["limit"].split("=", 1)[1]) is None:
            reason = "limit_not_number"
        else:
            reason = None
        limit_checks.append({"requirement": req_by_id[lc["id"]],
                             "limit": {**ent(lc["limit_id"]), "value": elements[lc["limit_id"]].value},
                             "attribute": attr_by_id.get(lc["attribute_id"]) or (ent(lc["attribute_id"]) if lc["attribute_id"] else None),
                             "expression": lc["expression"], "design_value": lc["value"], "computable": reason is None,
                             "result": ("meets" if lc["check"].startswith("meets") else "does not meet") if reason is None else None,
                             "reason": reason})

    # ---- gaps, not in the model, quality -----------------------------------------------------------------------------
    gaps = []
    for g in (g for g in F.gaps if role in g["roles"]):
        rank = g["rank"]
        if rank == 3:
            es, ps = [port_by_id[g["ids"][0]]], []
        elif rank == 4:
            es, ps = [ent(g["ids"][0])], [ent(i) for i in g["ids"][1:]]
        else:
            es, ps = [ent(i) for i in g["ids"] if i in elements], []
        if rank in (1, 2):
            es = [req_by_id[g["ids"][0]]]
        row = {"ref": g["ref"], "rank": rank, "type": g["type"], "entities": es, "params": ps,
               "count": len(g["names"]) if rank == 6 else None, "total": None, "why": g["why"]}
        if rank == 6:
            row["count"], row["total"] = sum(1 for a in design if not a.value), len(design)
        elif rank == 7:
            row["count"], row["total"] = sum(1 for a in every if not _is_quantity(a.type)), len(every)
        row["text_plain"] = _gap_sentence(row, ents, full)
        gaps.append(row)
    nim = []
    for r in not_in_model(index, role):
        nim.append({"item": r["item"], "short": NIM_SHORT[r["key"]], "status": r["status"],
                    "status_plain": _status_plain(index, r, ents, qc), "detail": r["detail"]})
    quality = [{"n": q["n"], "question": q["question"], "short": QUALITY_SHORT[q["n"]], "count": q["count"],
                "result": q["result"]} for q in F.quality["rows"]]

    reached = sum(1 for m in modes if m["reachable"])
    counts = {"requirements": len(requirements), "requirements_with_design": qc["satisfied"],
              "requirements_verified": qc["verified"], "requirement_hierarchy": qc["hier"], "top_parts": len(tops),
              "parts": len(parts), "connections": len(connections), "flows": len(flows), "ports": qc["ports"],
              "ports_all": qc["all_ports"], "ports_connected": qc["ports"] - qc["open_ports"],
              "ports_typed": qc["ports_typed"], "design_attributes": len(design),
              "design_values": sum(1 for a in design if a.value), "attributes": len(every),
              "attributes_with_units": sum(1 for a in every if _is_quantity(a.type)), "use_cases": len(use_cases),
              "actors": len(actors), "modes": len(modes), "modes_reachable": reached, "modes_terminal": qc["terminal"],
              "transitions": len(transitions), "steps": len(main["steps"]) if main else 0, "equations": len(equations),
              "equations_bound": sum(1 for e in equations if e["is_bound"]), "limit_checks": len(limit_checks),
              "limit_checks_computable": sum(1 for x in limit_checks if x["computable"]),
              "verifications": len(verifications), "packages": len(packages), "behavior_links": qc["links"],
              "key_elements": qc["key"], "documented": qc["key_doc"]}
    synth = ((final or {}).get("synthesis") or {})
    synthesis = " ".join(str((synth.get("output") or {}).get("overview", "")).split()) if synth.get("validated") else ""
    soi_ent = {**ent(soi), "doc": _doc(elements[soi])} if soi else None

    facts = {"role": role, "audience": {"mechanical": "mechanical engineer", "pm": "project manager",
                                        "se": "systems engineer"}.get(role, role),
             "model": model, "soi": soi_ent, "packages": packages, "imports": imports, "requirements": requirements,
             "verifications": verifications, "parts": parts, "top_parts": tops, "attributes": attributes, "ports": ports,
             "open_ports": open_ports, "connections": connections, "flows": flows, "use_cases": use_cases,
             "actors": actors, "stakeholders": stakeholders, "state_machines": machines, "transitions": transitions,
             "modes": modes, "activities": activities, "main_activity": main,
             "steps": main["steps"] if main else [], "interactions": [], "behavior_links": behavior_links,
             "equations": equations, "analysis_cases": analysis_cases, "limit_checks": limit_checks, "gaps": gaps,
             "not_in_model": nim, "quality": quality, "counts": counts,
             "notes": notes or {"lead": "", "sections": {}, "questions": []}, "trust": trust, "synthesis": synthesis}
    figs = build_figures(index, facts, ent)
    facts["figures"] = {k: {"available": v["available"], "alt": v["alt"]} for k, v in figs.items()}
    facts["figure_data"] = figs
    facts["entities"] = ents.registry
    return facts


def _sha12(final, index) -> str:
    import hashlib
    return hashlib.sha256(((final or {}).get("source") or index.source).encode("utf-8")).hexdigest()[:12]
