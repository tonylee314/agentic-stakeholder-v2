"""Readable text views of the model, derived mechanically from the parser (no LLM).

The same information the GUI draws as diagrams and tables, written out as compact text so the
agents read a pre-rendered view instead of a raw element list. sysml-bench (Dunn 2026) found that
pre-rendered model views raised explanation accuracy far more than retrieval or graph tools did.
Every line keeps the element ids, so agents can still cite them exactly.
"""
from __future__ import annotations

from collections import defaultdict

from .views import STRUCT_DEFS, build_views

PILLAR_VIEWS = ("requirements", "structure", "behavior", "packages")


def _s(i):
    return str(i).split("::")[-1]


def overview(index, views) -> str:
    st = index.stats()
    soi = views.get("soi_guess")
    lines = [f"System of interest (parser's best guess): {soi} ({index.elements[soi].kind})" if soi in index.elements
             else "System of interest: not determinable from structure alone",
             f"Counts: {st['elements']} elements, {st['relations']} relations; requirements {st['requirements']}, "
             f"structure {st['structure']}, behavior {st['behavior']}, packages {st['packages']}",
             "Packages:"]

    def walk(nodes, depth):
        for n in nodes:
            if n["kind"] == "package":
                members = len(n.get("children", []))
                lines.append(f"{'  ' * depth}- {n['id']} ({members} members)")
                walk(n.get("children", []), depth + 1)
    walk(views["packages"]["tree"], 1)
    return "\n".join(lines)


def requirements_view(index, views) -> str:
    rows = views["requirements"]
    if not rows:
        return "(no requirements in this model)"
    out = []
    for r in rows:
        bits = [r["id"], f'"{r["doc"]}"' if r["doc"] else "no statement"]
        if r["limits"]:
            bits.append("limits: " + "; ".join(r["limits"]))
        if r["subject"]:
            bits.append(f"subject: {r['subject']}")
        bits.append("satisfied by: " + (", ".join(r["satisfied_by"]) or "nothing"))
        bits.append("verified by: " + (", ".join(r["verified_by"]) or "nothing"))
        bits.append(f"status: {r['status']}")
        out.append("- " + " | ".join(bits))
    return "\n".join(out)


def structure_view(index, views) -> str:
    out = ["Decomposition (definition owns usage : type):"]
    for e in index.elements.values():
        if e.kind not in STRUCT_DEFS:
            continue
        kids = [index.elements[c] for c in e.children if index.elements[c].kind in ("part", "port", "item", "attribute")]
        if not kids:
            continue
        out.append(f"- {e.id} ({e.kind})" + (f' "{e.doc[:100]}"' if e.doc else ""))
        for k in kids[:14]:
            t = f" : {'~' if k.conjugated else ''}{k.type}" if k.type else ""
            m = f" [{k.multiplicity}]" if k.multiplicity else ""
            v = f" = {k.value}" if k.value else ""
            d = f" ({k.direction})" if k.direction else ""
            out.append(f"    {k.kind} {k.name}{t}{m}{v}{d}")
    links = []
    for r in index.relations:
        if r.kind in ("connect", "flow", "bind") and r.resolved:
            a = f"{_s(r.src_part)}.{_s(r.src)}" if r.src_part else _s(r.src)
            b = f"{_s(r.dst_part)}.{_s(r.dst)}" if r.dst_part else _s(r.dst)
            lab = f" [{r.label}]" if r.label else ""
            links.append(f"- {r.kind} {a} -> {b}{lab} | ids: {r.src}, {r.dst}")
    out += ["Connections, flows and bindings:"] + (links or ["(none)"])
    params = views["parametrics"]["rows"]
    if params:
        out.append("Parametrics (constraints and calculations):")
        for p in params:
            body = " ".join(p["body"].split())[:220]
            out.append(f"- {p['id']} ({p['kind']}{' : ' + p['type'] if p['type'] else ''}): {body}")
    return "\n".join(out)


def behavior_view(index, views) -> str:
    out = []
    trans = defaultdict(list)
    succ = defaultdict(list)
    for r in index.relations:
        if not r.resolved:
            continue
        owner = index.elements[r.dst].parent if r.dst in index.elements else None
        if r.kind in ("transition", "initial"):
            trans[owner].append(r)
        elif r.kind == "succession":
            succ[owner].append(r)
    for e in index.elements.values():
        if e.kind == "state def" or (e.kind == "state" and e.id in trans):
            states = [index.elements[c].name for c in e.children if index.elements[c].kind == "state"]
            out.append(f"State machine {e.id}: states {', '.join(states) or '(none)'}")
            for r in trans.get(e.id, []):
                src = "initial" if r.kind == "initial" else _s(r.src)
                out.append(f"    {src} --{r.label or 'no trigger'}--> {_s(r.dst)}")
    for e in index.elements.values():
        if e.kind == "action def" and succ.get(e.id):
            chain = [f"{_s(r.src)} -> {_s(r.dst)}" for r in succ[e.id]]
            out.append(f"Activity {e.id}: " + "; ".join(chain))
    for e in index.elements.values():
        if e.kind in ("use case def", "use case"):
            parts = [index.elements[c] for c in e.children if index.elements[c].kind in ("subject", "actor")]
            who = ", ".join(f"{p.kind} {p.name}{' : ' + p.type if p.type else ''}" for p in parts)
            out.append(f"Use case {e.id}" + (f": {who}" if who else "") + (f' "{e.doc[:100]}"' if e.doc else ""))
    return "\n".join(out) or "(no behavior in this model)"


def packages_view(index, views) -> str:
    out = ["Model tree:"]

    def walk(nodes, depth):
        for n in nodes:
            out.append(f"{'  ' * depth}- {n['id']} ({n['kind']})")
            if depth < 3:
                walk(n.get("children", []), depth + 1)
    walk(views["packages"]["tree"], 1)
    imps = views["packages"]["imports"]
    out.append("Imports and dependencies:")
    out += [f"- {i['from']} -> {i['to']}{'' if i['resolved'] else ' (library)'}" for i in imps] or ["(none)"]
    return "\n".join(out)


def render(index, views=None) -> dict:
    views = views or build_views(index)
    return {"overview": overview(index, views), "requirements": requirements_view(index, views),
            "structure": structure_view(index, views), "behavior": behavior_view(index, views),
            "packages": packages_view(index, views)}


def get(index, views=None) -> dict:
    """Rendered views, computed once per parsed model and kept on the index."""
    vt = getattr(index, "_views_text", None)
    if vt is None:
        vt = render(index, views)
        index._views_text = vt
    return vt


__all__ = ["render", "get", "PILLAR_VIEWS"]
