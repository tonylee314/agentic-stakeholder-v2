"""Figure data for the Final Report (contract: docs/REPORT_SPEC.md section 6).

Each figure is a list of Cytoscape elements in the format the existing views use (`views._node`, `views._edge`), drawn
from parser data with no model call. Node labels are the plain labels; the technical id stays in each node's `ref`, so
the GUI can open the Inspector. Alternative text uses the technical names, as in the spec.
"""
from __future__ import annotations

from collections import OrderedDict

from .report_render import num
from .views import _edge, _node, bdd, behavior_graph, ibd, package_tree, trace_graph

KINDS = ("package", "context", "trace", "parts", "connections", "flows", "modes", "steps", "equations")
LAYOUTS = {"package": "dagre", "context": "fcose", "trace": "dagre-lr", "parts": "dagre", "connections": "dagre-lr",
           "flows": "dagre-lr", "modes": "dagre-lr", "steps": "dagre-lr", "equations": "dagre-lr"}
EDGE_WORDS = {"satisfy": "meets", "verify": "checks"}            # plain words on the arrows of the requirement figure


def _join(items, conj="and") -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + f" {conj} " + items[-1] if items else ""


def _fig(kind, alt="", elements=None) -> dict:
    return {"kind": kind, "n": None, "caption": "", "alt": alt, "available": bool(elements), "layout": LAYOUTS[kind],
            "elements": elements or []}


def _plain(index, ent, eid, default=""):
    return ent(eid)["plain"] if eid in index.elements else default


def _package(index, F, ent):
    pkgs = F["packages"]
    if not pkgs:
        return _fig("package")
    model, els = F["model"], []
    tree = package_tree(index)["tree"]
    root = tree[0] if len(tree) == 1 and tree[0]["kind"] == "package" else None
    nodes = [n for n in (root.get("children", []) if root else tree) if n["kind"] == "package"]
    if root:
        els.append(_node(root["id"], model["plain"], "package"))
    for n in nodes:
        els.append(_node(n["id"], f"{ent(n['id'])['plain']} ({len(n.get('children', []))})", "package"))
        if root:
            els.append(_edge(root["id"], n["id"], "contains"))
        for c in (x for x in n.get("children", []) if x["kind"] == "package"):
            els.append(_node(c["id"], f"{ent(c['id'])['plain']} ({len(c.get('children', []))})", "package"))
            els.append(_edge(n["id"], c["id"], "contains"))
    items = [f"{p['name']} ({p['members']} element{'' if p['members'] == 1 else 's'})" if i == 0 else
             f"{p['name']} ({p['members']})" for i, p in enumerate(pkgs)]
    head = f"The model {model['name']}" if root else "The model"
    return _fig("package", f"Package diagram. {head} holds {num(len(pkgs))} package{'' if len(pkgs) == 1 else 's'}: "
                f"{_join(items)}.", els)


def _context(index, F, ent):
    ucs, actors, soi = F["use_cases"], F["actors"], F["soi"]
    if not ucs and not actors:
        return _fig("context")
    sid = soi["id"] if soi else None
    els = [_node(sid, soi["plain"], "root")] if soi else []
    els += [_node(u["id"], u["plain"], "use case", sid) for u in ucs]
    els += [_node(a["id"], a["plain"], "actor") for a in actors]
    els += [_edge(a["id"], u["id"], "actor") for u in ucs for a in u["actors"]]
    if soi:
        els += [_node(p["id"], p["plain"], "port", sid) for p in F["open_ports"]]
    pieces = []
    if actors:
        pieces.append(f"actor{'' if len(actors) == 1 else 's'} {_join(a['name'] for a in actors)}")
    if ucs:
        pieces.append(f"use case{'' if len(ucs) == 1 else 's'} {_join(u['name'] for u in ucs)}")
    ports = F["open_ports"] if soi else []
    tail = (f"; port{'' if len(ports) == 1 else 's'} not connected: "
            + _join(f"{p['name']} on {p['owner']['name']}" for p in ports)) if ports else ""
    return _fig("context", f"Context diagram. {soi['name'] if soi else 'The model'} with {_join(pieces)}{tail}.", els)


def _trace(index, F, ent):
    reqs = F["requirements"]
    if not reqs:
        return _fig("trace")
    usages = {}
    for r in index.relations:
        if r.kind == "typed_by" and r.resolved and index.elements[r.src].kind == "requirement":
            usages.setdefault(r.dst, []).append(r.src)
    els, seen = [], set()
    for x in trace_graph(index):
        d = x["data"]
        if "source" in d:
            if d["kind"] == "defined_by":
                continue
            for s in usages.get(d["source"], [d["source"]]):
                for t in usages.get(d["target"], [d["target"]]):
                    e = _edge(s, t, d["kind"], EDGE_WORDS.get(d["kind"], d["label"]))
                    if e["data"]["id"] not in seen:
                        seen.add(e["data"]["id"])
                        els.append(e)
        elif d["id"] not in usages:
            els.append(_node(d["id"], _plain(index, ent, d["id"], d["label"]), d["kind"]))
    met = {x["data"]["target"] for x in els if x["data"].get("kind") == "satisfy"}
    for x in els:                       # a requirement nothing meets stands apart: dashed outline and a line under its label
        d = x["data"]
        if "source" not in d and d["kind"] in ("requirement", "requirement def") and d["id"] not in met:
            d["label"] += "\nno design element"
            d["unmet"] = True
    parts = []
    for r in reqs:
        sat, ver = _join(s["name"] for s in r["satisfied_by"]), _join(v["name"] for v in r["verified_by"])
        parts.append(f"{r['name']}: " + (f"satisfied by {sat}, " + (f"verified by {ver}" if ver else "not verified")
                                         if sat else f"not satisfied, verified by {ver}" if ver else "no links"))
    head = f"{num(len(reqs)).capitalize()} requirement{'' if len(reqs) == 1 else 's'}."
    return _fig("trace", f"Requirement diagram. {head} {'; '.join(parts)}.", els)


def _parts(index, F, ent):
    parts = F["parts"]
    if len(parts) <= 1:
        return _fig("parts")
    defs = {p["definition"]["id"] for p in parts if p["definition"]["id"] in index.elements}
    els = []
    for x in bdd(index):
        d = x["data"]
        if "source" in d:
            if d["source"] in defs and d["target"] in defs:
                d["label"] = _plain(index, ent, d.get("ref"), d["label"])
                els.append(x)
        elif d["id"] in defs:
            d["label"] = _plain(index, ent, d["id"], d["label"])
            els.append(x)
    bits = []
    for p in (q for q in parts if q["depth"] == 1):
        inner = f", which contains {_join(c['name'] for c in p['contains'])}" if p["contains"] else ""
        bits.append(f"{p['name']} ({p['definition']['name']}{inner})")
    sysname = F["soi"]["name"] if F["soi"] else parts[0]["name"]
    return _fig("parts", f"Block definition diagram. {sysname} is made of {_join(bits)}.", els)


def _connections(index, F, ent):
    soi = F["soi"]
    if not soi or not (F["connections"] or F["flows"]):
        return _fig("connections")
    r = ibd(index, soi["id"])
    if not r["root"]:
        return _fig("connections")
    names = {c["name"]: c for c in F["connections"] if c["named"]}
    items = {f["item"]["name"]: f["item"] for f in F["flows"]}
    for x in r["elements"]:
        d = x["data"]
        if "source" in d:
            hit = names.get(d["label"]) if d["kind"] == "connect" else items.get(d["label"]) if d["kind"] == "flow" else None
            if hit:
                d["label"], d["ref"] = hit["plain"], hit["id"]
        else:
            d["label"] = _plain(index, ent, d.get("ref"), d["label"])
    bits = []
    for c in F["connections"]:
        ends = f"{c['from_part']['name']}.{c['from_port']['name']} to {c['to_part']['name']}.{c['to_port']['name']}"
        bits.append(f"{ends} ({c['name'] + ', ' if c['named'] else ''}{c['port_def']['name']})")
    bits += [f"{f['item']['name']} flows from {f['from_part']['name']} to {f['to_part']['name']}" for f in F["flows"]]
    open_ = [f"{p['owner']['name']}.{p['name']}" for p in F["open_ports"]]
    tail = f"; not connected: {_join(open_)}" if open_ else ""
    return _fig("connections", f"Internal block diagram. {'; '.join(bits)}{tail}.", r["elements"])


def _flows(index, F, ent):
    """Plain picture for a manager: one box per top-level part, one labeled arrow per connection or flow, a stub for an
    inlet nothing is connected to. No ports and no nesting; an end that sits inside a top-level part is drawn on that part."""
    soi, tops = F["soi"], F["top_parts"]
    if not soi or not tops or not (F["connections"] or F["flows"]):
        return _fig("flows")
    top_of = {p["id"]: next((t for t in tops if t["path"] == p["path"].split(".")[0]), None) for p in F["parts"] if p["depth"] >= 1}
    els = [_node(t["id"], t["plain"], "part") for t in tops]
    moves, seen = [], set()                       # (from top, to top, plain label, technical words, ref)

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
        e = _edge(a["id"], b["id"], "passes", plain, ref)
        if e["data"]["id"] not in seen:
            seen.add(e["data"]["id"])
            els.append(e)
        bits.append(f"{a['name']} passes {tech} to {b['name']}")
    open_ = []
    for p in F["open_ports"]:
        t = top_of.get(p["owner"]["id"])
        if not t:
            continue
        out = bool(p["carries"]) and all(x["direction"] == "out" for x in p["carries"])
        els.append(_node(p["id"], f"{p['plain']}\nnot connected", "stub", ref=p["id"]))
        els.append(_edge(t["id"], p["id"], "open", ref=p["id"]) if out else _edge(p["id"], t["id"], "open", ref=p["id"]))
        open_.append(f"{p['name']} on {p['owner']['name']}")
    tail = f"; not connected: {_join(open_)}" if open_ else ""
    return _fig("flows", f"Flow diagram. {soi['name']} has {num(len(tops))} parts: {_join(t['name'] for t in tops)}. "
                f"{'; '.join(bits)}{tail}.", els)


def _behavior(index, F, ent, kind):
    machines, acts = F["state_machines"], F["activities"]
    if kind == "modes" and not machines or kind == "steps" and not acts:
        return _fig(kind)
    if kind == "modes":
        keep_kinds, edge_kinds = ("state def", "state", "start"), ("transition", "initial")
        keep_ids = {m["id"] for m in machines} | {s["id"] for m in machines for s in m["states"]}
        trig = {t["trigger"]["name"]: t["trigger"] for t in F["transitions"] if t["trigger"]}
    else:
        keep_kinds, edge_kinds = ("action def", "action"), ("succession",)
        keep_ids = {a["id"] for a in acts} | {s["id"] for a in acts for s in a["steps"]}
        trig = {}
    graph = behavior_graph(index)
    ok = {x["data"]["id"] for x in graph if "source" not in x["data"] and x["data"]["kind"] in keep_kinds
          and (x["data"]["id"] in keep_ids or x["data"].get("parent") in keep_ids)}
    els = []
    for x in graph:
        d = x["data"]
        if "source" in d:
            if d["kind"] in edge_kinds and d["source"] in ok and d["target"] in ok:
                if d["label"] in trig:
                    d["ref"], d["label"] = trig[d["label"]]["id"], trig[d["label"]]["plain"]
                els.append(x)
        elif d["id"] in ok:
            if d["kind"] != "start":
                d["label"] = _plain(index, ent, d["id"], d["label"])
            els.append(x)
    if kind == "modes":
        bits = []
        for m in machines:
            bits.append(f"{m['name']} starts in {m['initial']['name']}." if m["initial"] else f"{m['name']}.")
            moves = [f"{t['from']['name']} to {t['to']['name']}" + (f" on {t['trigger']['name']}" if t["trigger"] else "")
                     for t in m["transitions"] if not t["is_initial"]]
            bits.append("; ".join(moves) + "." if moves else "")
        return _fig("modes", "State machine diagram. " + " ".join(b for b in bits if b), els)
    return _fig("steps", "Activity diagram. " + " ".join(
        f"{a['name']}: " + " then ".join(s["name"] for s in a["steps"]) + "." for a in acts), els)


def _equations(index, F, ent):
    eqs = F["equations"]
    if not eqs:
        return _fig("equations")
    els, seen, bits = [], set(), []
    for e in eqs:
        els.append(_node(e["id"], f"{e['plain']}\n{e['expression']}", "constraint def" if e["kind"] == "constraint" else "calc def"))
        unbound = {u["id"] for u in e["unbound"]}
        for p in e["inputs"] + ([e["output"]] if e["output"] else []):
            els.append(_node(p["id"], p["plain"], "port", e["id"], conjugated=p["id"] in unbound))
        for u in e["used_in"]:
            els.append(_node(u["id"], u["plain"], index.elements[u["id"]].kind))
            els.append(_edge(u["id"], e["id"], "defined_by"))
        for b in e["bound"]:
            a = b["attribute"]
            if a["id"] not in seen:
                seen.add(a["id"])
                els.append(_node(a["id"], a["plain"], "attribute"))
            els.append(_edge(b["param"]["id"], a["id"], "bind"))
        tied = "; ".join(f"{b['param']['name']} bound to {_name_of(index, b['attribute'])}" for b in e["bound"])
        bits.append(f"{e['name']}: {e['expression']}, {tied or 'no input bound'}")
    return _fig("equations", f"Parametric diagram. {'; '.join(bits)}.", els)


def _name_of(index, attribute) -> str:
    owner = index.elements.get(index.elements[attribute["id"]].parent)
    return f"{owner.name}.{attribute['name']}" if owner else attribute["name"]


def build_figures(index, facts, ent) -> OrderedDict:
    """{kind: {kind, n, caption, alt, available, layout, elements}} for all nine kinds."""
    out = OrderedDict()
    for k, fn in (("package", _package), ("context", _context), ("trace", _trace), ("parts", _parts),
                  ("connections", _connections), ("flows", _flows), ("modes", lambda i, f, e: _behavior(i, f, e, "modes")),
                  ("steps", lambda i, f, e: _behavior(i, f, e, "steps")), ("equations", _equations)):
        out[k] = fn(index, facts, ent)
    return out
