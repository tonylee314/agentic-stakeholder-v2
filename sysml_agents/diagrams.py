"""The nine SysML diagrams as plain JSON specs, built from the parser index alone (no model call).

    list_diagrams(index)            the catalog: diagrams grouped by type, in the order req, uc, act, sd, stm, bdd, ibd, par, pkg
    build_diagram(index, diagram_id) one spec: {frame, about, nodes, edges, legend}

A diagram id is `<type>:<element id>` (for example `ibd:factoryContext`, `bdd:<root>`, `pkg:model`). Every `ref`
in a spec is an element id of the index, or None for a node or edge the model has no element for (a transition,
a boundary, a grouping). The spec does not draw anything and holds no layout; the browser lays it out.

Node fields: id, ref, kind (parser element kind or None), shape, stereotype, name, type, multiplicity,
compartments [{title, lines}], parent (node id or None), direction, conjugated, boundary, marker, doc, plus
shape-specific fields (req_id, text for a requirement; expression, params for a constraint; order for a lifeline).
Edge fields: id, ref, kind, label, src, dst, src_port, dst_port, src_part, dst_part, role, src_mult, dst_mult,
plus trigger, guard, effect on a transition and order on a message.

`detail` (default True) draws every fact the file holds: documentation and constraint compartments, requirement
definitions and attribute values, port labels with type and direction, relations in the package diagram, an IBD for
every part with inner parts. `detail=False` is the plain spec the Final Report figures start from; it is exactly what
the module drew before the detail was added, so the report figures do not change.
A compartment may carry `kind`: "doc" (wrapped documentation text) or "constraint" (an expression).
"""
from __future__ import annotations

import re
import textwrap
from collections import defaultdict

from .views import STRUCT_DEFS, guess_soi, requirement_table

TYPE_ORDER = ("req", "uc", "act", "sd", "stm", "bdd", "ibd", "par", "pkg")
TYPE_LABEL = {"req": "Requirement diagram", "uc": "Use case diagram", "act": "Activity diagram",
              "sd": "Sequence diagram", "stm": "State machine diagram", "bdd": "Block definition diagram",
              "ibd": "Internal block diagram", "par": "Parametric diagram", "pkg": "Package diagram"}
ABOUT = {
    "req": "A requirement diagram shows what the system must do and which design and test elements satisfy or verify each requirement.",
    "uc": "A use case diagram shows what the system does for the people and systems around it.",
    "act": "An activity diagram shows the steps of a behavior and the order they run in.",
    "sd": "A sequence diagram shows the messages that parts send each other, from top to bottom in time order.",
    "stm": "A state machine diagram shows the states something can be in and what makes it move from one to the next.",
    "bdd": "A block definition diagram lists the kinds of parts and how they are built from each other.",
    "ibd": "An internal block diagram shows the parts inside one part and the connections between their ports.",
    "par": "A parametric diagram shows the equations that tie the numbers of a part together.",
    "pkg": "A package diagram shows how the model is organized into packages and what each one imports.",
}
KIND_NAME = {"part def": "Block", "part": "Part", "package": "Package", "action def": "Activity", "action": "Action",
             "state def": "State Machine", "state": "State", "occurrence def": "Interaction",
             "occurrence": "Interaction", "requirement def": "Requirement", "requirement": "Requirement",
             "use case def": "Use Case", "use case": "Use Case", "constraint def": "Constraint Block"}
EDGE_LEGEND = {
    "composition": "Composition: the block is built from the part", "reference": "Reference to a type",
    "generalization": "Generalization: specializes", "connector": "Connection between ports or parts",
    "item flow": "Item flow", "binding": "Binding of equal values", "satisfy": "Satisfy", "verify": "Verify",
    "derive": "Derive requirement", "refine": "Refine", "include": "Include", "extend": "Extend",
    "association": "Association", "succession": "Succession (what runs next)", "transition": "Transition",
    "message": "Message", "containment": "Containment", "import": "Import", "dependency": "Dependency",
    "variant": "Variant of a variation"}
SHAPE_LEGEND = {
    "port": "Port (hollow square: conjugated)", "initial": "Start", "final": "Done", "decision": "Decision or merge",
    "fork": "Fork or join", "actor": "Actor", "usecase": "Use case", "subject": "System boundary (subject)",
    "lifeline": "Lifeline", "package": "Package", "requirement": "Requirement", "constraint": "Constraint block",
    "parameter": "Parameter", "value": "Value property", "state": "State", "action": "Action"}


# ==========================================================================
# shared context
# ==========================================================================

class _Ctx:
    """Lookups over one index, built once and kept on it."""

    def __init__(self, index, detail=True):
        self.index = index
        self.detail = detail
        self.el = index.elements
        self.by_kind = defaultdict(list)
        self.by_scope = defaultdict(list)
        self.by_src = defaultdict(list)
        self.types = {}
        self.supers = defaultdict(list)
        for r in index.relations:
            self.by_kind[r.kind].append(r)
            if r.scope:
                self.by_scope[r.scope].append(r)
            self.by_src[r.src].append(r)
            if r.resolved and r.kind == "typed_by" and r.src not in self.types:
                self.types[r.src] = r.dst
            if r.resolved and r.kind in ("specializes", "subsets"):
                self.supers[r.src].append(r.dst)

    def chain(self, eid, depth=0) -> list:
        """The element, then its type, then the supertypes of each: where its features can be declared."""
        out = [eid]
        if depth > 8:
            return out
        nxt = ([self.types[eid]] if eid in self.types else []) + self.supers.get(eid, [])
        for n in nxt:
            for c in self.chain(n, depth + 1):
                if c not in out:
                    out.append(c)
        return out

    def features(self, eid, kinds) -> list:
        """Child elements of the given kinds declared on the element or on its types, own first."""
        out = []
        for c in self.chain(eid):
            for k in self.el[c].children:
                if self.el[k].kind in kinds and k not in out and not self.el[k].name.startswith("<"):
                    out.append(k)
        return out

    def tname(self, e) -> str:
        t = self.types.get(e.id)
        if t and t in self.el:
            return self.el[t].name
        return e.type or ""


def _ctx(index, detail=True) -> _Ctx:
    attr = "_diagram_ctx" if detail else "_diagram_ctx_plain"
    c = getattr(index, attr, None)
    if c is None:
        c = _Ctx(index, detail)
        setattr(index, attr, c)
    return c


class _Spec:
    def __init__(self, ctx, frame, about):
        self.ctx = ctx
        self.frame = frame
        self.about = about
        self.nodes = {}
        self.edges = []
        self.edge_ids = set()

    def node(self, nid, shape, name, ref=None, **kw):
        if nid in self.nodes:
            return self.nodes[nid]
        e = self.ctx.el.get(ref) if ref else None
        n = {"id": nid, "ref": ref, "kind": e.kind if e else None, "shape": shape, "stereotype": None,
             "name": name, "type": None, "multiplicity": None, "compartments": [], "parent": None,
             "direction": None, "conjugated": False, "boundary": False, "marker": None, "doc": ""}
        n.update(kw)
        self.nodes[nid] = n
        return n

    def edge(self, kind, src, dst, label="", ref=None, **kw):
        eid = kw.pop("id", None) or f"{kind}:{src}->{dst}:{label}"
        k = 2
        base = eid
        while eid in self.edge_ids:
            eid, k = f"{base}#{k}", k + 1
        self.edge_ids.add(eid)
        ed = {"id": eid, "ref": ref, "kind": kind, "label": label, "src": src, "dst": dst, "src_port": None,
              "dst_port": None, "src_part": None, "dst_part": None, "role": None, "src_mult": None,
              "dst_mult": None}
        ed.update(kw)
        self.edges.append(ed)
        return ed

    def build(self) -> dict:
        used_shapes = {n["shape"] for n in self.nodes.values()}
        legend = [{"kind": k, "label": v} for k, v in EDGE_LEGEND.items() if any(e["kind"] == k for e in self.edges)]
        legend += [{"shape": k, "label": v} for k, v in SHAPE_LEGEND.items() if k in used_shapes]
        return {"frame": self.frame, "about": self.about, "nodes": list(self.nodes.values()),
                "edges": self.edges, "legend": legend}


def _frame(ctx, dtype, eid, name=None, kind_name=None) -> dict:
    e = ctx.el.get(eid)
    return {"type": dtype, "element_kind": kind_name or (KIND_NAME.get(e.kind, e.kind.title()) if e else "Package"),
            "context": eid if e else "", "name": name or (e.name if e else "Model root")}


def _short(s, n=60) -> str:
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n - 1] + "…"


def _value_line(ctx, a) -> str:
    t = ctx.tname(a)
    return a.name + (f" : {t}" if t else "") + (f" [{a.multiplicity}]" if a.multiplicity else "") + \
        (f" = {_short(a.value, 30)}" if a.value else "")


def _port_direction(ctx, p):
    """The direction a port is written with, or (detail only) the one its port definition gives: all `in` features
    make `in`, all `out` make `out`, flipped when the port is conjugated. None when mixed or unknown."""
    if p.direction or not ctx.detail:
        return p.direction
    t = ctx.types.get(p.id)
    ds = {ctx.el[k].direction for k in ctx.el[t].children if ctx.el[k].kind == "attribute"} if t in ctx.el else set()
    if len(ds) != 1 or None in ds or not ds <= {"in", "out"}:
        return None
    d = ds.pop()
    return ({"in": "out", "out": "in"}[d]) if p.conjugated else d


def _port_line(ctx, p) -> str:
    t = ctx.tname(p)
    d = _port_direction(ctx, p)
    return (f"{d} " if d else "") + p.name + (f" : {'~' if p.conjugated else ''}{t}" if t else "")


def _port_label(ctx, p) -> str:
    t = ctx.tname(p)
    return p.name + (f" : {'~' if p.conjugated else ''}{t}" if t else "")


def _wrap(text, width=40) -> list:
    return textwrap.wrap(" ".join(str(text).split()), width) if text else []


def _doc(ctx, e) -> list:
    """The documentation compartment of an element (detail only)."""
    lines = _wrap(e.doc) if ctx.detail else []
    return [{"title": "documentation", "kind": "doc", "lines": lines}] if lines else []


def _doc_note(sp, ctx, e):
    """A note holding the documentation of the element a diagram is about (activity, state machine, parametric)."""
    if ctx.detail and e.doc:
        sp.node(f"doc:{e.id}", "note", "documentation", ref=e.id, text=" ".join(e.doc.split()), doc=e.doc)


def _lines(lines, cap=14) -> list:
    return lines if len(lines) <= cap else lines[:cap - 1] + [f"… +{len(lines) - cap + 1} more"]


def _compartments(ctx, eid, parts=False, items=True) -> list:
    """Value, part, port and item lines of an element and its types, as compartments."""
    el = ctx.el
    out = []
    attrs = [el[k] for k in ctx.features(eid, ("attribute",))]
    if attrs:
        out.append({"title": "values", "lines": _lines([(f"{a.direction} " if a.direction else "") + _value_line(ctx, a)
                                                        for a in attrs])})
    if parts:
        ps = [el[k] for k in ctx.features(eid, ("part",))]
        if ps:
            out.append({"title": "parts", "lines": _lines([_value_line(ctx, a) for a in ps])})
    ports = [el[k] for k in ctx.features(eid, ("port",))]
    if ports:
        out.append({"title": "ports", "lines": _lines([_port_line(ctx, p) for p in ports])})
    if items:
        its = [el[k] for k in ctx.features(eid, ("item",))]
        if its:
            out.append({"title": "items", "lines": _lines([_port_line(ctx, p) for p in its])})
    return out


def _packages(ctx):
    return [k for k, e in ctx.el.items() if e.kind == "package"]


def _holder(ctx, e):
    """The package holding an element, or None for the model root."""
    p = e.parent
    return p if p and ctx.el[p].kind == "package" else None if not p else "?"


# ==========================================================================
# which diagrams exist
# ==========================================================================

def _bdd_blocks(ctx, pkg) -> list:
    """Block-like elements directly in a package (or at the model root when pkg is None)."""
    el = ctx.el
    no_part_defs = not any(e.kind == "part def" for e in el.values())
    out = []
    for k, e in el.items():
        if e.name.startswith("<") or (e.parent or None) != pkg:
            continue
        if e.kind in STRUCT_DEFS or (e.kind == "attribute def" and (e.children or ctx.detail)):
            out.append(k)
        elif e.kind == "part" and (_nested(ctx, k) or no_part_defs):
            out.append(k)
    return out


def _nested(ctx, eid) -> int:
    return sum(1 for c in ctx.el[eid].children if ctx.el[c].kind == "part")


def _bdd_scopes(ctx) -> list:
    out = []
    for p in _packages(ctx) + [None]:
        if _bdd_blocks(ctx, p):
            out.append(p)
    return out


def _ibd_candidates(ctx) -> list:
    """Parts (definition or usage) with inner parts and connections of their own. A usage that only repeats the
    content of its type does not get its own diagram."""
    out = []
    for k, e in ctx.el.items():
        if e.kind not in ("part def", "part") or e.name.startswith("<"):
            continue
        parts = [c for c in e.children if ctx.el[c].kind == "part"]
        wires = [r for r in ctx.by_scope.get(k, []) if r.kind in ("connect", "flow") and r.resolved]
        if parts and (wires or ctx.detail):
            out.append(k)
    return out


def _act_candidates(ctx) -> list:
    out = []
    for k, e in ctx.el.items():
        if e.kind in ("action def", "action") and any(r.kind in ("succession", "initial") for r in ctx.by_scope.get(k, [])):
            out.append(k)
    return out


def _is_state(e) -> bool:
    return e.kind in ("state def", "state")


def _stm_candidates(ctx) -> list:
    out = []
    for k, e in ctx.el.items():
        if not _is_state(e) or e.name.startswith("<"):
            continue
        if e.parent and _is_state(ctx.el[e.parent]):
            continue                                 # a nested state is drawn inside its machine
        kids = any(_is_state(ctx.el[c]) for c in e.children)
        if kids or any(r.kind in ("transition", "initial") for r in ctx.by_scope.get(k, [])):
            out.append(k)
    return out


def _req_scopes(ctx) -> list:
    out = []
    for p in _packages(ctx) + [None]:
        if any(e.kind in ("requirement", "requirement def") and (e.parent or None) == p
               and not e.name.startswith("<") for e in ctx.el.values()):
            out.append(p)
    return out


def _uc_scopes(ctx) -> list:
    out = []
    for p in _packages(ctx) + [None]:
        if any(e.kind in ("use case", "use case def") and (e.parent or None) == p
               and not e.name.startswith("<") for e in ctx.el.values()):
            out.append(p)
    return out


def _par_owners(ctx) -> list:
    out = []
    for k, e in ctx.el.items():
        if e.kind in ("requirement", "requirement def", "concern", "concern def", "verification", "verification def",
                      "use case", "use case def") or e.name.startswith("<"):
            continue
        if any(ctx.el[c].kind in ("constraint", "calc") and not ctx.el[c].name.startswith("<") for c in e.children):
            out.append(k)
    return out


def _sd_owners(ctx) -> list:
    seen = []
    for r in ctx.by_kind.get("message", []):
        if r.scope and r.scope not in seen and r.scope in ctx.el:
            seen.append(r.scope)
    return seen


def _entries(ctx) -> dict:
    """type -> list of (diagram id, name, frame)."""
    el = ctx.el
    out = defaultdict(list)
    for p in _req_scopes(ctx):
        out["req"].append((f"req:{p or '<root>'}", _scope_name(ctx, p), _frame(ctx, "req", p, kind_name="Package")))
    for p in _uc_scopes(ctx):
        out["uc"].append((f"uc:{p or '<root>'}", _scope_name(ctx, p), _frame(ctx, "uc", p, kind_name="Package")))
    for k in _act_candidates(ctx):
        out["act"].append((f"act:{k}", el[k].name, _frame(ctx, "act", k)))
    for k in _sd_owners(ctx):
        out["sd"].append((f"sd:{k}", el[k].name, _frame(ctx, "sd", k)))
    for k in _stm_candidates(ctx):
        out["stm"].append((f"stm:{k}", el[k].name, _frame(ctx, "stm", k)))
    for p in _bdd_scopes(ctx):
        out["bdd"].append((f"bdd:{p or '<root>'}", _scope_name(ctx, p), _frame(ctx, "bdd", p, kind_name="Package")))
    for k in _ibd_candidates(ctx):
        out["ibd"].append((f"ibd:{k}", el[k].name, _frame(ctx, "ibd", k)))
    for k in _par_owners(ctx):
        out["par"].append((f"par:{k}", el[k].name, _frame(ctx, "par", k)))
    if el:
        out["pkg"].append(("pkg:model", "Model", {"type": "pkg", "element_kind": "Package", "context": "", "name": "Model"}))
    return out


def _scope_name(ctx, p) -> str:
    return ctx.el[p].name if p else "Model root"


def list_diagrams(index, detail=True) -> dict:
    ctx = _ctx(index, detail)
    ent = _entries(ctx)
    types = []
    for t in TYPE_ORDER:
        ds = [{"id": i, "name": n, "frame": f} for i, n, f in ent.get(t, [])]
        types.append({"type": t, "label": TYPE_LABEL[t], "diagrams": ds,
                      "empty_reason": "" if ds else "not in this model"})
    return {"types": types}


def build_diagram(index, diagram_id: str, detail=True) -> dict | None:
    """The spec of one diagram, or None for an unknown id. `detail=False` is the plain spec of the Final Report figures."""
    ctx = _ctx(index, detail)
    dtype, _, target = (diagram_id or "").partition(":")
    ids = {i for lst in _entries(ctx).values() for i, _, _ in lst}
    if dtype not in TYPE_ORDER or diagram_id not in ids:
        return None
    t = None if target == "<root>" else target
    return {"req": _req, "uc": _uc, "act": _act, "sd": _sd, "stm": _stm, "bdd": _bdd, "ibd": _ibd, "par": _par,
            "pkg": _pkg}[dtype](ctx, t)


# ==========================================================================
# BDD
# ==========================================================================

def _bdd(ctx, pkg) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "bdd", pkg, kind_name="Package"), ABOUT["bdd"])
    blocks = _bdd_blocks(ctx, pkg)
    block_set = set(blocks)
    no_part_defs = not any(e.kind == "part def" for e in el.values())

    def add_block(k):
        e = el[k]
        if k in sp.nodes:
            return
        mods = [m for m in e.modifiers if m in ("variation", "variant", "abstract")]
        sp.node(k, "block", e.name, ref=k, stereotype=" ".join(mods + [e.kind]),
                type=ctx.tname(e) or None, multiplicity=e.multiplicity,
                compartments=_doc(ctx, e) + _compartments(ctx, k, parts=True), doc=e.doc)

    for k in blocks:
        add_block(k)

    def inline(k):
        """A part usage that is its own block: untyped with a body, or a variation and its variants."""
        e = el[k]
        t = ctx.types.get(k)
        return (not t or t not in el) and (bool(e.children) or no_part_defs or "variation" in e.modifiers
                                           or "variant" in e.modifiers)

    def walk(owner, depth=0):
        for c in list(el[owner].children):
            ce = el[c]
            if depth > 10 or ce.name.startswith("<"):
                continue
            if ce.kind == "part":
                t = ctx.types.get(c)
                if "variant" in ce.modifiers:
                    continue                                # drawn from its variation, with a variant edge
                if t in block_set:
                    sp.edge("composition", owner, t, ce.name, ref=c, src_mult=None, dst_mult=ce.multiplicity, role=ce.name)
                elif inline(c):
                    add_block(c)
                    sp.edge("composition", owner, c, ce.name, ref=c, dst_mult=ce.multiplicity, role=ce.name)
                    if "variation" in ce.modifiers:
                        for v in ce.children:
                            if el[v].kind == "part" and "variant" in el[v].modifiers:
                                add_block(v)
                                sp.edge("variant", c, v, "variant", ref=v)
                    walk(c, depth + 1)
            elif ce.kind == "item" and ctx.types.get(c) in block_set:
                sp.edge("reference", owner, ctx.types[c], ce.name, ref=c, dst_mult=ce.multiplicity, role=ce.name)

    for k in blocks:
        walk(k)
    for k in blocks:
        for sup in ctx.supers.get(k, []):
            if el[k].kind.endswith("def") and sup in block_set:
                sp.edge("generalization", k, sup, "", ref=k)
    return sp.build()


# ==========================================================================
# IBD
# ==========================================================================

def _ibd(ctx, cid) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "ibd", cid), ABOUT["ibd"])
    cands = set(_ibd_candidates(ctx))
    scopes = ctx.chain(cid)                              # where the inner parts and wires may be declared
    wires = []
    for sc in scopes:
        for r in ctx.by_scope.get(sc, []):
            if r.kind in ("connect", "flow", "bind") and r.resolved and r.src in el and r.dst in el:
                wires.append(r)

    def own_parts(owner_id):
        return ctx.features(owner_id, ("part",))

    direct = own_parts(cid)
    part_nodes = {}                                      # usage id -> node id

    def has_ibd(u):
        t = ctx.types.get(u)
        return u in cands or (t in cands if t else False)

    def ensure_part(u):
        if u in part_nodes:
            return part_nodes[u]
        ue = el[u]
        parent_node = None
        if u not in direct:
            up = ue.parent
            if up in el and el[up].kind == "part":
                parent_node = ensure_part(up)
            else:                                       # declared in a type: nest it under the usage that carries it
                host = _host_usage(u)
                parent_node = ensure_part(host) if host else None
        nid = u
        t = ctx.tname(ue)
        marker = {"kind": "has_ibd", "target": f"ibd:{u if u in cands else ctx.types[u]}"} if has_ibd(u) and u != cid else None
        sp.node(nid, "part", ue.name, ref=u, stereotype="part", type=t or None, multiplicity=ue.multiplicity,
                parent=parent_node, marker=marker, compartments=_doc(ctx, ue) + _part_values(u), doc=ue.doc)
        part_nodes[u] = nid
        for p in ctx.features(u, ("port",)):
            port_node(u, p)
        return nid

    def _part_values(u):
        attrs = [el[k] for k in ctx.features(u, ("attribute",)) if el[k].direction is None]
        out = [{"title": "values", "lines": _lines([_value_line(ctx, a) for a in attrs], 6)}] if attrs else []
        if ctx.detail:
            ports = [el[k] for k in ctx.features(u, ("port",))]
            if ports:
                out.append({"title": "ports", "lines": _lines([_port_line(ctx, p) for p in ports], 8)})
        return out

    def _host_usage(u):
        """The usage inside this diagram's part tree whose type declares part u."""
        decl = el[u].parent
        for d in list(direct) + list(part_nodes):
            if decl in ctx.chain(d):
                return d
        for d in direct:
            sub = _walk_for(d, decl)
            if sub:
                return sub
        return None

    def _walk_for(root, decl, depth=0):
        if depth > 6:
            return None
        for x in own_parts(root):
            if decl in ctx.chain(x):
                return x
            hit = _walk_for(x, decl, depth + 1)
            if hit:
                return hit
        return None

    def port_node(u, p):
        pid = f"{u}/{el[p].name}"
        if pid not in sp.nodes:
            pe = el[p]
            sp.node(pid, "port", pe.name, ref=p, direction=_port_direction(ctx, pe), conjugated=pe.conjugated,
                    type=ctx.tname(pe) or None, parent=part_nodes.get(u) or u)
        return pid

    boundary = {}

    def boundary_port(p):
        if p not in boundary:
            pe = el[p]
            pid = f"{cid}/{pe.name}"
            extra = {"label": _port_label(ctx, pe)} if ctx.detail else {}
            sp.node(pid, "port", pe.name, ref=p, direction=_port_direction(ctx, pe), conjugated=pe.conjugated,
                    type=ctx.tname(pe) or None, boundary=True, **extra)
            boundary[p] = pid
        return boundary[p]

    for u in direct:
        ensure_part(u)
    for p in ctx.features(cid, ("port",)):
        boundary_port(p)

    def end(x, owner_usage):
        """(endpoint node id, port node id or None, part node id or None) for one end of a wire."""
        xe = el[x]
        if xe.kind == "part":
            return ensure_part(x), None, part_nodes[x]
        if owner_usage in el and el[owner_usage].kind == "part":
            u = owner_usage
            ensure_part(u)
            if xe.kind == "port":
                pid = port_node(u, x)
                return pid, pid, part_nodes[u]
            return part_nodes[u], None, part_nodes[u]
        if xe.kind == "port" and xe.parent in scopes:
            pid = boundary_port(x)
            return pid, pid, None
        if xe.parent in el and el[xe.parent].kind == "part":
            u = xe.parent
            ensure_part(u)
            if xe.kind == "port":
                pid = port_node(u, x)
                return pid, pid, part_nodes[u]
            return part_nodes[u], None, part_nodes[u]
        return None

    for r in wires:
        a = end(r.src, r.src_part)
        b = end(r.dst, r.dst_part)
        if not a or not b:
            continue
        kind = {"connect": "connector", "flow": "item flow", "bind": "binding"}[r.kind]
        sp.edge(kind, a[0], b[0], r.label, ref=None, id=f"{r.kind}:{r.line}:{r.src}->{r.dst}",
                src_port=a[1], dst_port=b[1], src_part=a[2], dst_part=b[2])
    # attach named connection usages (`connection e1 connect ...`) as the edge ref
    named = {e.line: k for k, e in el.items() if e.kind in ("connection", "interface") and e.parent in scopes}
    for ed in sp.edges:
        m = re.match(r"(?:connect|flow|bind):(\d+):", ed["id"])
        if m and int(m.group(1)) in named and ed["label"]:
            ed["ref"] = named[int(m.group(1))]
    return sp.build()


# ==========================================================================
# ACT
# ==========================================================================

def _act(ctx, aid) -> dict:
    el = ctx.el
    a = el[aid]
    sp = _Spec(ctx, _frame(ctx, "act", aid), ABOUT["act"])
    rels = [r for r in ctx.by_scope.get(aid, []) if r.kind in ("succession", "initial", "flow")]
    _doc_note(sp, ctx, a)
    kids = list(a.children) + [k for k, e in el.items() if e.parent == aid and e.kind in ("start", "done")]
    for c in kids:
        ce = el[c]
        mods = ce.modifiers
        if ce.kind == "start":
            sp.node(c, "initial", "start", ref=c)
        elif ce.kind == "done":
            sp.node(c, "final", "done", ref=c)
        elif ce.kind in ("decision", "merge"):
            sp.node(c, "decision", ce.name, ref=c, variant=ce.kind)
        elif ce.kind in ("fork", "join"):
            sp.node(c, "fork", ce.name, ref=c, variant=ce.kind)
        elif ce.kind == "action" and not any(m in mods for m in ("entry", "exit", "do")):
            sp.node(c, "action", ce.name, ref=c, stereotype="action", type=ctx.tname(ce) or None, doc=ce.doc,
                    compartments=_doc(ctx, ce) + _act_inner(ctx, c))
    for r in rels:
        if r.kind == "flow":
            ends = [_act_owner(ctx, x, aid) for x in (r.src, r.dst)]
            if all(e in sp.nodes for e in ends) and ends[0] != ends[1]:
                sp.edge("item flow", ends[0], ends[1], r.label, id=f"flow:{r.line}:{r.src}->{r.dst}")
            continue
        s, d = r.src, r.dst
        if s not in sp.nodes and s in el and el[s].kind == "start":
            sp.node(s, "initial", "start", ref=s)
        if s in sp.nodes and d in sp.nodes:
            sp.edge("succession", s, d, r.label, id=f"succession:{r.line}:{s}->{d}:{r.label}")
    return sp.build()


def _act_owner(ctx, x, aid):
    while x and x in ctx.el and ctx.el[x].parent != aid:
        x = ctx.el[x].parent
    return x


def _act_inner(ctx, eid) -> list:
    kids = [ctx.el[c] for c in ctx.el[eid].children if ctx.el[c].kind == "action" and not ctx.el[c].name.startswith("<")]
    return [{"title": "actions", "lines": [k.name for k in kids]}] if kids else []


# ==========================================================================
# STM
# ==========================================================================

def _stm(ctx, sid) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "stm", sid), ABOUT["stm"])
    members = []

    def collect(owner):
        for c in el[owner].children:
            ce = el[c]
            if ce.kind == "state" or (ce.kind == "state def" and owner != sid):
                members.append(c)
                collect(c)
    collect(sid)
    members_set = set(members) | {sid}
    _doc_note(sp, ctx, el[sid])

    def state_node(k, parent):
        e = el[k]
        comps = []
        for title in ("entry", "do", "exit"):
            ls = [el[c].name for c in e.children if el[c].kind == "action" and title in el[c].modifiers]
            if ls:
                comps.append({"title": title, "lines": ls})
        sp.node(k, "state", e.name, ref=k, stereotype=None, parent=parent, compartments=_doc(ctx, e) + comps, doc=e.doc)

    for k in members:
        par = el[k].parent
        state_node(k, par if par in members_set and par != sid else None)
    starts = [k for k, e in el.items() if e.kind == "start" and e.parent in members_set]
    for k in starts:
        par = el[k].parent
        sp.node(k, "initial", "start", ref=k, parent=par if par != sid else None)
    scope_ids = members_set
    for sc in scope_ids:
        for r in ctx.by_scope.get(sc, []):
            if r.kind not in ("transition", "initial") or not r.resolved:
                continue
            if r.src not in sp.nodes or r.dst not in sp.nodes:
                continue
            trig, guard = _split_label(r.label)
            label = _transition_label(trig, guard, r.effect)
            sp.edge("transition", r.src, r.dst, label, id=f"transition:{r.line}:{r.src}->{r.dst}",
                    trigger=trig, guard=guard, effect=r.effect)
    return sp.build()


def _split_label(label) -> tuple:
    m = re.match(r"^(.*?)\s*(?:\[(.*)\])?$", label or "", re.S)
    return (m.group(1).strip(), (m.group(2) or "").strip()) if m else (label or "", "")


def _transition_label(trig, guard, effect) -> str:
    s = trig
    if guard:
        s = (s + " " if s else "") + f"[{guard}]"
    if effect:
        s = (s + " " if s else "") + f"/ {effect}"
    return s


# ==========================================================================
# REQ
# ==========================================================================

def _objective(ctx, eid) -> list:
    """What a verification definition checks: its objective's `verify` statements (detail only)."""
    if not ctx.detail:
        return []
    el = ctx.el
    lines = []
    for c in el[eid].children:
        if el[c].kind == "objective":
            for r in ctx.by_scope.get(c, []):
                if r.kind == "verify" and r.resolved and r.dst in el:
                    lines.append(f"verify {el[r.dst].name}")
    return [{"title": "objective", "lines": lines}] if lines else []


def _req_compartments(ctx, r) -> list:
    """Attributes with type and value, the constraints and the subject of a requirement, from its definition and usage."""
    el = ctx.el
    ids = [r["id"]] + ([r["defined_by"]] if r["defined_by"] else [])
    owned = [c for i in ids for c in el[i].children]
    out = []
    attrs = [el[c] for c in owned if el[c].kind == "attribute"]
    if attrs:
        out.append({"title": "attributes", "lines": _lines([_value_line(ctx, a) for a in attrs])})
    cons = []
    for c in owned:
        if el[c].kind == "constraint":
            t = _body_text(ctx.index, el[c])
            if t:
                cons.append(t)
    if cons:
        out.append({"title": "constraints", "kind": "constraint", "lines": _lines(cons)})
    for c in owned:
        if el[c].kind == "subject":
            tn = ctx.tname(el[c])
            out.append({"title": "subject", "lines": [el[c].name + (f" : {tn}" if tn else "")]})
            break
    return out


def _req(ctx, pkg) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "req", pkg, kind_name="Package"), ABOUT["req"])
    rows = [r for r in requirement_table(ctx.index) if (el[r["id"]].parent or None) == pkg]
    ids_of = {}
    for r in rows:
        e = el[r["id"]]
        text = r["doc"]
        comps = ([{"title": "limits", "lines": _lines(r["limits"])}] if r["limits"] else []) + \
            ([{"title": "subject", "lines": [r["subject"]]}] if r["subject"] else [])
        extra = {}
        if ctx.detail:
            comps = _req_compartments(ctx, r)
            if r["defined_by"]:
                extra["type"] = el[r["defined_by"]].name
        sp.node(r["id"], "requirement", e.name, ref=r["id"], stereotype="requirement", req_id=e.short, text=text,
                doc=text, status=r["status"], compartments=comps, **extra)
        ids_of[r["id"]] = r["id"]
        if r["defined_by"]:
            ids_of[r["defined_by"]] = r["id"]
    for kind in ("satisfy", "verify"):
        for rel in ctx.by_kind.get(kind, []):
            if rel.resolved and rel.dst in ids_of and rel.src in el:
                d = el[rel.src]
                s = d.kind
                shape = "block"
                st = s if s != "part" else "part"
                sp.node(rel.src, shape, d.name, ref=rel.src, stereotype=st,
                        compartments=_doc(ctx, d) + _objective(ctx, rel.src))
                sp.edge(kind, rel.src, ids_of[rel.dst], "", id=f"{kind}:{rel.line}:{rel.src}->{rel.dst}")
    for rel in ctx.by_kind.get("dependency", []):
        if not rel.resolved or rel.src not in el or rel.dst not in el:
            continue
        a, b = ids_of.get(rel.src), ids_of.get(rel.dst)
        tag = rel.label.lower()
        kind = "derive" if "deriv" in tag else "refine" if "refin" in tag else None
        if kind and (a or b):
            for x in (rel.src, rel.dst):
                if x not in ids_of and x not in sp.nodes:
                    sp.node(x, "block", el[x].name, ref=x, stereotype=el[x].kind)
            sp.edge(kind, a or rel.src, b or rel.dst, "", id=f"{kind}:{rel.line}:{rel.src}->{rel.dst}")
    return sp.build()


# ==========================================================================
# UC
# ==========================================================================

def _uc_target(ctx, rel_dst, owner):
    """`include use case Sub;` makes a placeholder usage named Sub inside the including use case. Point the edge at
    the real use case with that name when there is one."""
    el = ctx.el
    e = el.get(rel_dst)
    if e and e.parent == owner and e.kind == "use case" and not e.children:
        t = ctx.types.get(rel_dst)
        if t:
            return t
        same = [k for k, x in el.items() if x.name == e.name and k != rel_dst and x.kind in ("use case def", "use case")]
        defs = [k for k in same if el[k].kind == "use case def"]
        if defs or same:
            return (defs or same)[0]
    return rel_dst


def _uc(ctx, pkg) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "uc", pkg, kind_name="Package"), ABOUT["uc"])
    ucs = [k for k, e in el.items() if e.kind in ("use case", "use case def") and (e.parent or None) == pkg
           and not e.name.startswith("<") and not (e.kind == "use case" and e.parent in el and
                                                    el[e.parent].kind in ("use case", "use case def"))]
    for k in ucs:
        e = el[k]
        subj = next((c for c in e.children if el[c].kind == "subject"), None)
        parent = None
        if subj:
            t = ctx.types.get(subj)
            skey = t if t in el else subj
            sn = f"subject:{skey}"
            sname = el[skey].name if skey in el else el[subj].name
            if ctx.detail and el[subj].name != sname:
                sname = f"{el[subj].name} : {sname}"
            sp.node(sn, "subject", sname, ref=skey, stereotype="subject")
            parent = sn
        sp.node(k, "usecase", e.name, ref=k, parent=parent, doc=e.doc, compartments=_doc(ctx, e))
        for c in e.children:
            if el[c].kind == "actor":
                t = ctx.types.get(c)
                akey = t if t in el else c
                an = f"actor:{akey}"
                aname = el[akey].name if akey in el and t in el else el[c].name
                if ctx.detail and el[c].name != aname:
                    aname = f"{el[c].name} : {aname}"
                sp.node(an, "actor", aname, ref=akey)
                sp.edge("association", an, k, "", ref=c, id=f"association:{c}")
    for kind, rk in (("include", "includes"), ("extend", "extends")):
        for rel in ctx.by_kind.get(rk, []):
            if not rel.resolved or rel.src not in sp.nodes:
                continue
            dst = _uc_target(ctx, rel.dst, rel.src)
            if dst not in el:
                continue
            if dst not in sp.nodes:
                sp.node(dst, "usecase", el[dst].name, ref=dst, doc=el[dst].doc, compartments=_doc(ctx, el[dst]))
            sp.edge(kind, rel.src, dst, "", id=f"{kind}:{rel.line}:{rel.src}->{dst}")
    return sp.build()


# ==========================================================================
# PAR
# ==========================================================================

def _body_text(index, e) -> str:
    """The expression of a constraint or calc definition: its body without parameter declarations and doc."""
    src = index.source
    start = sum(len(x) for x in src.splitlines(keepends=True)[:e.line - 1])
    i, semi = src.find("{", start), src.find(";", start)
    if i < 0 or 0 <= semi < i:
        return ""
    depth, j = 0, i
    while j < len(src):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    text = re.sub(r"/\*.*?\*/", " ", src[i + 1:j], flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    keep = []
    for stmt in re.split(r"[;\n]", text):
        stmt = stmt.strip()
        if not stmt or re.match(r"^(in|out|inout)\s+\w+", stmt):
            continue
        stmt = re.sub(r"^return\s+", "", stmt)
        keep.append(re.sub(r"(\w+)\s*:\s*\w+\s*=", r"\1 =", stmt))
    return "; ".join(keep)


def _par(ctx, oid) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "par", oid), ABOUT["par"])
    if ctx.detail and ctx.tname(el[oid]):
        sp.frame["name"] = f"{el[oid].name} : {ctx.tname(el[oid])}"
    _doc_note(sp, ctx, el[oid])
    usages = [c for c in el[oid].children if el[c].kind in ("constraint", "calc") and not el[c].name.startswith("<")]
    param_node = {}
    for u in usages:
        ue = el[u]
        t = ctx.types.get(u)
        te = el.get(t) if t else None
        params = []
        for k in (ctx.features(u, ("attribute",))):
            pe = el[k]
            if pe.direction or ue.kind == "calc":
                params.append(k)
        expr = _body_text(ctx.index, te) if te else _body_text(ctx.index, ue)
        sp.node(u, "constraint", ue.name, ref=u, stereotype="calc" if ue.kind == "calc" else "constraint",
                type=ue.type if ue.type else None, expression=expr, doc=(te.doc if te else ue.doc),
                compartments=_doc(ctx, te or ue),
                params=[{"name": el[k].name, "type": ctx.tname(el[k]), "direction": el[k].direction} for k in params])
        for k in params:
            pe = el[k]
            pid = f"{u}/{pe.name}"
            extra = {"label": _port_label(ctx, pe)} if ctx.detail else {}
            sp.node(pid, "parameter", pe.name, ref=k, parent=u, direction=pe.direction, type=ctx.tname(pe) or None, **extra)
            param_node[(u, k)] = pid

    def end(x, part):
        if part in usages and (part, x) in param_node:
            return param_node[(part, x)]
        xe = el.get(x)
        if xe is None:
            return None
        if xe.kind == "attribute":
            vid = f"value:{x}"
            sp.node(vid, "value", xe.name, ref=x, type=ctx.tname(xe) or None,
                    compartments=[{"title": "value", "lines": [xe.value]}] if xe.value else [])
            return vid
        return None
    for sc in ctx.chain(oid):
        for r in ctx.by_scope.get(sc, []):
            if r.kind == "bind" and r.resolved:
                a, b = end(r.src, r.src_part), end(r.dst, r.dst_part)
                if a and b:
                    sp.edge("binding", a, b, "", id=f"bind:{r.line}:{r.src}->{r.dst}")
    return sp.build()


# ==========================================================================
# SD
# ==========================================================================

def _sd(ctx, oid) -> dict:
    el = ctx.el
    sp = _Spec(ctx, _frame(ctx, "sd", oid), ABOUT["sd"])
    msgs = sorted((r for r in ctx.by_scope.get(oid, []) if r.kind == "message"), key=lambda r: r.order)
    flows = {(r.line, r.src): r for r in ctx.by_scope.get(oid, []) if r.kind == "flow"}

    def lifeline(x, part):
        xe = el.get(x)
        if part in el:
            return part
        if xe is None:
            return None
        if xe.kind == "part":
            return x
        if xe.parent in el and el[xe.parent].kind == "part":
            return xe.parent
        return None
    seq = []
    for r in msgs:
        a, b = lifeline(r.src, r.src_part), lifeline(r.dst, r.dst_part)
        if a and b:
            seq.append((r, a, b))
    declared = [c for c in ctx.features(oid, ("part",))]
    used = []
    for _, a, b in seq:
        for x in (a, b):
            if x not in used:
                used.append(x)
    order = [x for x in declared if x in used] + [x for x in used if x not in declared]
    for i, x in enumerate(order):
        xe = el[x]
        sp.node(x, "lifeline", xe.name, ref=x, type=ctx.tname(xe) or None, stereotype=None, order=i)
    for r, a, b in seq:
        fl = flows.get((r.line, r.src))
        typ = fl.label if fl else ""
        label = r.label if r.label == typ or not typ else f"{r.label}: {typ}"
        ref = next((k for k, e in el.items() if e.kind == "flow" and e.line == r.line and e.parent == oid), None)
        sp.edge("message", a, b, label, ref=ref, id=f"message:{r.order}:{r.line}", order=r.order,
                src_ref=r.src, dst_ref=r.dst)
    return sp.build()


# ==========================================================================
# PKG
# ==========================================================================

def _pkg_relations(ctx, pkg) -> list:
    """`satisfy` and `verify` statements written directly in the package (or in an objective of one of its members),
    as one line each (detail only)."""
    if not ctx.detail:
        return []
    el = ctx.el
    out = []
    for kind in ("satisfy", "verify"):
        for r in ctx.by_kind.get(kind, []):
            if not r.resolved or r.src not in el or r.dst not in el:
                continue
            holder = r.scope
            while holder and holder in el and el[holder].kind != "package":
                holder = el[holder].parent
            if holder != pkg:
                continue
            out.append(f"{kind} {el[r.dst].name} by {el[r.src].name}")
    return out


def _pkg(ctx, _target) -> dict:
    el = ctx.el
    sp = _Spec(ctx, {"type": "pkg", "element_kind": "Package", "context": "", "name": "Model"}, ABOUT["pkg"])
    pkgs = _packages(ctx)

    def members(owner):
        out = [c for c in (el[owner].children if owner else [k for k, e in el.items() if not e.parent])
               if not el[c].name.startswith("<") and el[c].kind not in ("start", "done", "comment")]
        return out

    def comps(owner):
        ms = members(owner)
        by = defaultdict(list)
        for m in ms:
            if el[m].kind != "package":
                by[el[m].kind].append(el[m].name)
        out = [{"title": f"{k} ({len(v)})", "lines": _lines(v, 14 if ctx.detail else 8)} for k, v in by.items()]
        rel = _pkg_relations(ctx, owner) if owner else []
        if rel:
            out.append({"title": f"relations ({len(rel)})", "lines": _lines(rel, 14)})
        return out
    for p in pkgs:
        par = el[p].parent
        sp.node(p, "package", el[p].name, ref=p, stereotype="package", parent=par if par in el and el[par].kind == "package" else None,
                compartments=_doc(ctx, el[p]) + comps(p), doc=el[p].doc)
    loose = [m for m in members(None) if el[m].kind != "package"]
    if loose:
        sp.node("pkg:root", "package", "Model root", ref=None, stereotype="model", compartments=comps(None))
    for r in ctx.by_kind.get("import", []):
        if r.src not in sp.nodes:
            continue
        if r.resolved and r.dst in sp.nodes:
            dst = r.dst
        elif r.resolved and r.dst in el and el[r.dst].parent in sp.nodes:
            dst = el[r.dst].parent
        else:
            name = r.dst.split("::")[0]
            dst = f"ext:{name}"
            sp.node(dst, "package", name, ref=None, stereotype="external")
        if dst != r.src:
            sp.edge("import", r.src, dst, "import", id=f"import:{r.src}->{dst}")
    for r in ctx.by_kind.get("dependency", []):
        if r.resolved and r.src in sp.nodes and r.dst in sp.nodes and r.src != r.dst:
            sp.edge("dependency", r.src, r.dst, "", id=f"dependency:{r.line}")
    return sp.build()


__all__ = ["list_diagrams", "build_diagram", "TYPE_ORDER"]
