"""Figure data for the Final Report (contract: docs/REPORT_SPEC.md section 6).

Each figure is a diagram spec in the shape `diagrams.build_diagram` returns (`{frame, about, nodes, edges, legend}`), built
from the matching diagram of the Diagrams tab (always with `detail=False`, so documentation and the other added detail stay out) and then relabeled with the plain names of the report and pruned to what the
figure promises. No model call. Every node and edge keeps `ref` (an element id of the parser index, or None), so the Inspector
can open it. Alternative text keeps the technical names, as in the spec.

    kind         diagram
    package      pkg        packages to depth 2 with member counts
    context      uc         system boundary, use cases inside, actors outside, open ports on the boundary
    trace        req        requirements, what meets each one, what checks it
    parts        bdd        block definitions of the part tree and their composition
    connections  ibd        parts, ports and connections of the system of interest
    flows        ibd        a plain picture for a manager: one box per top-level part, one labeled arrow per passage
    modes        stm        operating modes and what switches between them
    steps        act        the steps of an activity in order
    equations    par        constraint blocks, their inputs (hollow when not tied to a design value) and the design values
"""
from __future__ import annotations

import re
from collections import OrderedDict

from .diagrams import ABOUT, EDGE_LEGEND, SHAPE_LEGEND, _ctx, build_diagram, list_diagrams
from .report_render import num
from .views import package_tree

KINDS = ("package", "context", "trace", "parts", "connections", "flows", "modes", "steps", "equations")
EDGE_WORDS = {"satisfy": "meets", "verify": "checks"}            # plain words on the arrows of the requirement figure
LEGEND_WORDS = {"satisfy": "Meets: the design element satisfies the requirement",
                "verify": "Checks: the verification case checks the requirement",
                "composition": "Is made of", "item flow": "What passes", "open": "Inlet nothing is connected to",
                "association": "Takes part in", "binding": "Tied to a design value"}
UNMET = "no design element"


def _join(items, conj="and") -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + f" {conj} " + items[-1] if items else ""


def _fig(kind, alt="", spec=None) -> dict:
    ok = bool(spec and spec["nodes"])
    return {"kind": kind, "n": None, "caption": "", "alt": alt if ok else "", "available": ok, "spec": spec if ok else None}


# ---- building blocks ----------------------------------------------------------------------------------------------------

def _plain(index, ent, eid, default=""):
    return ent(eid)["plain"] if eid in index.elements else default


def _kind_word(index, ent, eid, default="") -> str:
    """The kind of an element in plain words, for the stereotype line («part definition»)."""
    if eid not in index.elements:
        return default
    k = ent(eid)["kind_plain"]
    return "system" if k.startswith("system") else k


def _node(nid, shape, name, ref=None, **kw) -> dict:
    n = {"id": nid, "ref": ref, "kind": None, "shape": shape, "stereotype": None, "name": name, "type": None,
         "multiplicity": None, "compartments": [], "parent": None, "direction": None, "conjugated": False,
         "boundary": False, "marker": None, "doc": ""}
    n.update(kw)
    return n


def _edge(kind, src, dst, label="", ref=None, eid=None, **kw) -> dict:
    e = {"id": eid or f"{kind}:{src}->{dst}:{label}", "ref": ref, "kind": kind, "label": label, "src": src, "dst": dst,
         "src_port": None, "dst_port": None, "src_part": None, "dst_part": None, "role": None, "src_mult": None,
         "dst_mult": None}
    e.update(kw)
    return e


def _legend(nodes, edges, shape_words=None) -> list:
    shapes = {n["shape"] for n in nodes}
    words = {**SHAPE_LEGEND, **(shape_words or {})}
    out = [{"kind": k, "label": LEGEND_WORDS.get(k, v)} for k, v in EDGE_LEGEND.items() if any(e["kind"] == k for e in edges)]
    out += [{"shape": k, "label": v} for k, v in words.items() if k in shapes]
    return out


def _spec(dtype, element_kind, name, nodes, edges, title=None, shape_words=None, about=None) -> dict:
    """A figure spec. `name` and `title` are plain names; `context` is empty because the figure has no raw identifier."""
    return {"frame": {"type": dtype, "element_kind": element_kind, "context": "", "name": name, "title": title or name},
            "about": about or ABOUT[dtype], "nodes": nodes, "edges": edges,
            "legend": _legend(nodes, edges, shape_words)}


def _diagrams(index, dtype) -> list:
    """The specs of every diagram of one type that the Diagrams tab lists for this model, in catalog order."""
    out = []
    for t in list_diagrams(index, detail=False)["types"]:
        if t["type"] == dtype:
            out += [(d["id"], build_diagram(index, d["id"], detail=False)) for d in t["diagrams"]]
    return out


def _frame_name(index, ent, model, specs) -> str:
    """The plain name of the context of the first diagram (a package or part), or the model when it has none."""
    ctxt = specs[0][1]["frame"]["context"] if specs else ""
    return _plain(index, ent, ctxt, model["plain"]) if ctxt else model["plain"]


def _merged(specs):
    nodes, edges, seen_n, seen_e = [], [], set(), set()
    for _, s in specs:
        for n in s["nodes"]:
            if n["id"] not in seen_n:
                seen_n.add(n["id"])
                nodes.append(n)
        for e in s["edges"]:
            if e["id"] not in seen_e:
                seen_e.add(e["id"])
                edges.append(e)
    return nodes, edges


def _clean(n, name=None) -> dict:
    """Nothing in a figure node carries a technical string: no tooltip text, no link to another diagram."""
    n["doc"], n["marker"] = "", None
    if name is not None:
        n["name"] = name
    return n


def _typed_plain(index, ent, ref) -> str | None:
    t = _ctx(index).types.get(ref) if ref else None
    return ent(t)["plain"] if t in index.elements else None


# ---- the nine figures ---------------------------------------------------------------------------------------------------

def _package(index, F, ent):
    pkgs = F["packages"]
    if not pkgs:
        return _fig("package")
    model = F["model"]
    full = dict(_diagrams(index, "pkg"))
    base = full.get("pkg:model")
    if not base:
        return _fig("package")
    tree = package_tree(index)["tree"]
    root = tree[0] if len(tree) == 1 and tree[0]["kind"] == "package" else None
    members = {}

    def walk(ns):
        for n in ns:
            if n["kind"] == "package":
                members[n["id"]] = len(n.get("children", []))
                walk(n.get("children", []))
    walk(tree)
    parent = {n["id"]: n["parent"] for n in base["nodes"]}
    depth = {}

    def dep(i):
        if i not in depth:
            depth[i] = 0 if not parent.get(i) or parent[i] not in parent else dep(parent[i]) + 1
        return depth[i]
    keep = []
    for n in base["nodes"]:
        if n["shape"] != "package" or n["ref"] not in members:
            continue                                       # the model root with loose members and the imported libraries
        if dep(n["id"]) <= (2 if root else 1):
            keep.append(n)
    ids = {n["id"] for n in keep}
    nodes = []
    for n in keep:
        plain = _plain(index, ent, n["ref"], n["name"])
        label = plain if root and n["ref"] == root["id"] else f"{plain} ({members[n['ref']]})"
        _clean(n, label).update(stereotype="package", compartments=[], parent=n["parent"] if n["parent"] in ids else None)
        nodes.append(n)
    edges = [e for e in base["edges"] if e["src"] in ids and e["dst"] in ids]
    items = [f"{p['name']} ({p['members']} element{'' if p['members'] == 1 else 's'})" if i == 0 else
             f"{p['name']} ({p['members']})" for i, p in enumerate(pkgs)]
    head = f"The model {model['name']}" if root else "The model"
    spec = _spec("pkg", "Package", model["plain"], nodes, edges)
    return _fig("package", f"Package diagram. {head} holds {num(len(pkgs))} package{'' if len(pkgs) == 1 else 's'}: "
                f"{_join(items)}.", spec)


def _context(index, F, ent):
    ucs, actors, soi = F["use_cases"], F["actors"], F["soi"]
    if not ucs and not actors:
        return _fig("context")
    specs = _diagrams(index, "uc")
    nodes, edges = _merged(specs)
    subject = next((n for n in nodes if n["shape"] == "subject" and soi and n["ref"] == soi["id"]), None)
    if soi and not subject:
        subject = _node(f"subject:{soi['id']}", "subject", soi["plain"], ref=soi["id"], stereotype="subject")
        nodes.insert(0, subject)
    for n in nodes:
        _clean(n, _plain(index, ent, n["ref"], n["name"]))
        if n["shape"] == "subject":
            n["stereotype"] = "subject"
    if not specs:                                          # actors with no use case: the actors alone
        nodes += [_node(f"actor:{a['id']}", "actor", a["plain"], ref=a["id"]) for a in actors]
    if soi:
        for p in F["open_ports"]:
            e = index.elements[p["id"]]
            nodes.append(_node(f"{subject['id']}/{p['id']}", "port", p["plain"], ref=p["id"], parent=subject["id"],
                               direction=e.direction, conjugated=e.conjugated, boundary=True))
    for e in edges:
        e["label"] = ""
    pieces = []
    if actors:
        pieces.append(f"actor{'' if len(actors) == 1 else 's'} {_join(a['name'] for a in actors)}")
    if ucs:
        pieces.append(f"use case{'' if len(ucs) == 1 else 's'} {_join(u['name'] for u in ucs)}")
    ports = F["open_ports"] if soi else []
    tail = (f"; port{'' if len(ports) == 1 else 's'} not connected: "
            + _join(f"{p['name']} on {p['owner']['name']}" for p in ports)) if ports else ""
    name = _frame_name(index, ent, F["model"], specs)
    spec = _spec("uc", "Package", name, nodes, edges, shape_words={"port": "Port nothing is connected to"})
    return _fig("context", f"Context diagram. {soi['name'] if soi else 'The model'} with {_join(pieces)}{tail}.", spec)


def _trace(index, F, ent):
    reqs = F["requirements"]
    if not reqs:
        return _fig("trace")
    specs = _diagrams(index, "req")
    nodes, edges = _merged(specs)
    met = {e["dst"] for e in edges if e["kind"] == "satisfy"}
    for n in nodes:
        _clean(n, _plain(index, ent, n["ref"], n["name"]))
        if n["shape"] == "requirement":
            n.update(req_id=None, text="", compartments=[], stereotype="requirement")
            if n["id"] not in met:                         # a requirement nothing meets stands apart: dashed outline and a line under it
                n.update(unmet=True, text=UNMET)
        else:
            n["stereotype"] = _kind_word(index, ent, n["ref"], n["stereotype"] or "")
    for e in edges:
        e["label"] = EDGE_WORDS.get(e["kind"], e["label"])
    parts = []
    for r in reqs:
        sat, ver = _join(s["name"] for s in r["satisfied_by"]), _join(v["name"] for v in r["verified_by"])
        parts.append(f"{r['name']}: " + (f"satisfied by {sat}, " + (f"verified by {ver}" if ver else "not verified")
                                         if sat else f"not satisfied, verified by {ver}" if ver else "no links"))
    head = f"{num(len(reqs)).capitalize()} requirement{'' if len(reqs) == 1 else 's'}."
    spec = _spec("req", "Package", _frame_name(index, ent, F["model"], specs), nodes, edges)
    return _fig("trace", f"Requirement diagram. {head} {'; '.join(parts)}.", spec)


def _parts(index, F, ent):
    parts = F["parts"]
    if len(parts) <= 1:
        return _fig("parts")
    wanted = {p["definition"]["id"] for p in parts
              if p["definition"]["id"] in index.elements and index.elements[p["definition"]["id"]].kind == "part def"}
    specs = _diagrams(index, "bdd")
    nodes, edges = _merged(specs)
    nodes = [n for n in nodes if n["ref"] in wanted]
    ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["src"] in ids and e["dst"] in ids]
    for n in nodes:
        _clean(n, _plain(index, ent, n["ref"], n["name"]))
        mods = [m for m in (n["stereotype"] or "").split() if m in ("variation", "variant", "abstract")]
        n.update(stereotype=" ".join(mods + [_kind_word(index, ent, n["ref"], "")]).strip() or None, compartments=[],
                 type=_typed_plain(index, ent, n["ref"]))
    for e in edges:
        plain = _plain(index, ent, e["ref"], e["label"])
        e["label"] = e["role"] = plain if e["kind"] == "composition" else e["label"]
    bits = []
    for p in (q for q in parts if q["depth"] == 1):
        inner = f", which contains {_join(c['name'] for c in p['contains'])}" if p["contains"] else ""
        bits.append(f"{p['name']} ({p['definition']['name']}{inner})")
    sysname = F["soi"]["name"] if F["soi"] else parts[0]["name"]
    home = next((s for _, s in specs if any(n["ref"] in wanted for n in s["nodes"])), None)
    name = _plain(index, ent, home["frame"]["context"], F["model"]["plain"]) if home and home["frame"]["context"] else F["model"]["plain"]
    return _fig("parts", f"Block definition diagram. {sysname} is made of {_join(bits)}.",
                _spec("bdd", "Package", name, nodes, edges))


def _connections(index, F, ent):
    soi = F["soi"]
    if not soi or not (F["connections"] or F["flows"]):
        return _fig("connections")
    base = build_diagram(index, f"ibd:{soi['id']}", detail=False)
    if not base or not base["nodes"]:
        return _fig("connections")
    items = {f["item"]["name"]: f["item"] for f in F["flows"]}
    ctx = _ctx(index)
    drawn = {(n["parent"], n["ref"]) for n in base["nodes"]}
    for n in [n for n in base["nodes"] if n["shape"] == "part" and n["ref"]]:     # a part also shows its own parts, one level, connected or not
        for c in ctx.features(n["ref"], ("part",)):
            if (n["id"], c) not in drawn:
                drawn.add((n["id"], c))
                base["nodes"].append(_node(f"{n['id']}>{c}", "part", index.elements[c].name, ref=c, parent=n["id"]))
    for n in base["nodes"]:
        _clean(n, _plain(index, ent, n["ref"], n["name"]))
        if n["shape"] in ("part", "port"):
            n.update(stereotype=None, compartments=[], type=_typed_plain(index, ent, n["ref"]))
    for e in base["edges"]:
        if e["kind"] == "item flow" and e["label"] in items:
            e["label"], e["ref"] = items[e["label"]]["plain"], items[e["label"]]["id"]
        elif e["kind"] == "connector":
            e["label"] = _plain(index, ent, e["ref"], e["label"]) if e["ref"] else e["label"]
    bits = []
    for c in F["connections"]:
        ends = f"{c['from_part']['name']}.{c['from_port']['name']} to {c['to_part']['name']}.{c['to_port']['name']}"
        bits.append(f"{ends} ({c['name'] + ', ' if c['named'] else ''}{c['port_def']['name']})")
    bits += [f"{f['item']['name']} flows from {f['from_part']['name']} to {f['to_part']['name']}" for f in F["flows"]]
    open_ = [f"{p['owner']['name']}.{p['name']}" for p in F["open_ports"]]
    tail = f"; not connected: {_join(open_)}" if open_ else ""
    spec = _spec("ibd", base["frame"]["element_kind"], soi["plain"], base["nodes"], base["edges"])
    return _fig("connections", f"Internal block diagram. {'; '.join(bits)}{tail}.", spec)


def _flows(index, F, ent):
    """Plain picture for a manager: one box per top-level part, one labeled arrow per connection or flow, a stub for an
    inlet nothing is connected to. No ports and no nesting; an end that sits inside a top-level part is drawn on that part."""
    soi, tops = F["soi"], F["top_parts"]
    if not soi or not tops or not (F["connections"] or F["flows"]):
        return _fig("flows")
    top_of = {p["id"]: next((t for t in tops if t["path"] == p["path"].split(".")[0]), None) for p in F["parts"] if p["depth"] >= 1}
    nodes = [_node(t["id"], "part", t["plain"], ref=t["id"]) for t in tops]
    edges, moves, seen = [], [], set()                   # (from top, to top, plain label, technical words, ref)

    def add(a, b, plain, tech, ref):
        a, b = top_of.get(a["id"]), top_of.get(b["id"])
        if a and b and a is not b:
            moves.append((a, b, plain, tech, ref if ref in index.elements else None))

    for c in F["connections"]:
        what = c["carries"] or ([c["port_def"]] if c["port_def"]["id"] in index.elements else [])
        a, b, fp = c["from_part"], c["to_part"], c["from_port"]
        if fp.get("carries") and all(x["direction"] == "in" for x in fp["carries"]):         # drawn the way the thing moves
            a, b = b, a
        add(a, b, _join(x["plain"] for x in what) or "connection", _join(x["name"] for x in what) or "connection", c["id"])
    for f in F["flows"]:
        add(f["from_part"], f["to_part"], f["item"]["plain"], f["item"]["name"], f["item"]["id"])
    bits = []
    for a, b, plain, tech, ref in moves:
        e = _edge("item flow", a["id"], b["id"], plain, ref, eid=f"flow:{a['id']}->{b['id']}:{plain}")
        if e["id"] not in seen:
            seen.add(e["id"])
            edges.append(e)
        bits.append(f"{a['name']} passes {tech} to {b['name']}")
    open_ = []
    for p in F["open_ports"]:
        t = top_of.get(p["owner"]["id"])
        if not t:
            continue
        out = bool(p["carries"]) and all(x["direction"] == "out" for x in p["carries"])
        nodes.append(_node(f"stub:{p['id']}", "note", p["plain"], ref=p["id"]))
        stub = f"stub:{p['id']}"
        edges.append(_edge("open", t["id"] if out else stub, stub if out else t["id"], "not connected", p["id"],
                           eid=f"open:{p['id']}"))
        open_.append(f"{p['name']} on {p['owner']['name']}")
    tail = f"; not connected: {_join(open_)}" if open_ else ""
    about = ("A plain picture of the system: one box for each of its parts and an arrow for what passes from one part to "
             "another. A dashed arrow marks an inlet nothing is connected to.")
    spec = _spec("ibd", "Block", soi["plain"], nodes, edges, title="what passes between the parts", about=about)
    return _fig("flows", f"Flow diagram. {soi['name']} has {num(len(tops))} parts: {_join(t['name'] for t in tops)}. "
                f"{'; '.join(bits)}{tail}.", spec)


def _behavior(index, F, ent, kind):
    machines, acts = F["state_machines"], F["activities"]
    if kind == "modes" and not machines or kind == "steps" and not acts:
        return _fig(kind)
    dtype = "stm" if kind == "modes" else "act"
    wanted = {m["id"] for m in machines} if kind == "modes" else {a["id"] for a in acts}
    specs = [(i, s) for i, s in _diagrams(index, dtype) if i.split(":", 1)[1] in wanted]
    nodes, edges = _merged(specs)
    trig = {t["trigger"]["name"]: t["trigger"] for t in F["transitions"] if t["trigger"]} if kind == "modes" else {}
    for n in nodes:
        _clean(n, n["name"] if n["shape"] == "initial" or n["shape"] == "final" else _plain(index, ent, n["ref"], n["name"]))
        if n["shape"] == "state" and n["compartments"]:
            own = {index.elements[c].name: ent(c)["plain"] for c in index.elements[n["ref"]].children}
            n["compartments"] = [{"title": c["title"], "lines": [own.get(x, x) for x in c["lines"]]} for c in n["compartments"]]
    for e in edges:
        if kind == "modes":
            t = trig.get(e.get("trigger") or "")
            e["label"] = t["plain"] if t else ""
            e["ref"] = t["id"] if t else None
            e["trigger"], e["guard"], e["effect"] = e["label"], "", None
    spec = _spec(dtype, specs[0][1]["frame"]["element_kind"] if specs else "", _frame_name(index, ent, F["model"], specs),
                 nodes, edges)
    if len(specs) == 1:
        spec["frame"]["name"] = spec["frame"]["title"] = _plain(index, ent, specs[0][0].split(":", 1)[1], spec["frame"]["name"])
    if kind == "modes":
        bits = []
        for m in machines:
            bits.append(f"{m['name']} starts in {m['initial']['name']}." if m["initial"] else f"{m['name']}.")
            moves = [f"{t['from']['name']} to {t['to']['name']}" + (f" on {t['trigger']['name']}" if t["trigger"] else "")
                     for t in m["transitions"] if not t["is_initial"]]
            bits.append("; ".join(moves) + "." if moves else "")
        return _fig("modes", "State machine diagram. " + " ".join(b for b in bits if b), spec)
    return _fig("steps", "Activity diagram. " + " ".join(
        f"{a['name']}: " + " then ".join(s["name"] for s in a["steps"]) + "." for a in acts), spec)


def _words(expr, names) -> str:
    """The expression with each parameter name replaced by its plain name (the squares on the block carry the same words)."""
    if not expr or not names:
        return expr
    pat = re.compile(r"(?<![\w.])(" + "|".join(re.escape(k) for k in sorted(names, key=len, reverse=True)) + r")(?![\w])")
    return pat.sub(lambda m: names[m.group(1)], expr)


def _equations(index, F, ent):
    eqs = F["equations"]
    if not eqs:
        return _fig("equations")
    specs = _diagrams(index, "par")
    nodes, edges = _merged(specs)
    bound = {b["param"]["id"] for e in eqs for b in e["bound"]}
    unbound = {u["id"] for e in eqs for u in e["unbound"]}
    by_parent = {}
    for n in nodes:
        if n["shape"] == "parameter":
            by_parent.setdefault(n["parent"], {})[n["name"]] = _plain(index, ent, n["ref"], n["name"])
    for n in nodes:
        _clean(n, _plain(index, ent, n["ref"], n["name"]))
        if n["shape"] == "constraint":
            names = by_parent.get(n["id"], {})
            n.update(type=_typed_plain(index, ent, n["ref"]), stereotype="calc" if n["stereotype"] == "calc" else "constraint")
            n["expression"] = _words(n["expression"], {k: v for k, v in names.items()})
        elif n["shape"] == "parameter":
            n.update(type=None, bound=n["ref"] in bound and n["ref"] not in unbound)
        elif n["shape"] == "value":
            n.update(compartments=[], type=None)
    # an equation no analysis block uses is still shown, as a constraint block of its own
    drawn = {n["ref"] for n in nodes if n["shape"] == "constraint"}
    used_defs = {_ctx(index).types.get(r) for r in drawn}
    for e in eqs:
        if e["id"] in used_defs:
            continue
        cid = f"equation:{e['id']}"
        names = {x["name"]: x["plain"] for x in e["inputs"] + ([e["output"]] if e["output"] else [])}
        nodes.append(_node(cid, "constraint", e["plain"], ref=e["id"], stereotype="calc" if e["kind"] == "calc" else "constraint",
                           expression=_words(e["expression"], names)))
        for p in e["inputs"] + ([e["output"]] if e["output"] else []):
            nodes.append(_node(f"{cid}/{p['id']}", "parameter", p["plain"], ref=p["id"], parent=cid, bound=p["id"] in bound,
                               direction="out" if e["output"] and p["id"] == e["output"]["id"] else "in"))
    bits = []
    for e in eqs:
        tied = "; ".join(f"{b['param']['name']} bound to {_name_of(index, b['attribute'])}" for b in e["bound"])
        bits.append(f"{e['name']}: {e['expression']}, {tied or 'no input bound'}")
    spec = _spec("par", "Part", _frame_name(index, ent, F["model"], specs) if specs else F["model"]["plain"], nodes, edges,
                 shape_words={"parameter": "Input (hollow: not tied to a design value)"})
    if len(specs) == 1:
        spec["frame"]["name"] = spec["frame"]["title"] = _plain(index, ent, specs[0][0].split(":", 1)[1], spec["frame"]["name"])
    return _fig("equations", f"Parametric diagram. {'; '.join(bits)}.", spec)


def _name_of(index, attribute) -> str:
    owner = index.elements.get(index.elements[attribute["id"]].parent)
    return f"{owner.name}.{attribute['name']}" if owner else attribute["name"]


def build_figures(index, facts, ent) -> OrderedDict:
    """{kind: {kind, n, caption, alt, available, spec}} for all nine kinds."""
    out = OrderedDict()
    for k, fn in (("package", _package), ("context", _context), ("trace", _trace), ("parts", _parts),
                  ("connections", _connections), ("flows", _flows), ("modes", lambda i, f, e: _behavior(i, f, e, "modes")),
                  ("steps", lambda i, f, e: _behavior(i, f, e, "steps")), ("equations", _equations)):
        out[k] = fn(index, facts, ent)
    return out
