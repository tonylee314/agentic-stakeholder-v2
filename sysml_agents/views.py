"""Model views for the GUI, built from the parsed index alone (no LLM):
Cytoscape graphs for each diagram family, the requirement trace table, the
package tree, source snippets, and rule-based model checks.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

STRUCT_DEFS = {"part def", "port def", "item def", "interface def", "connection def",
               "flow def", "enum def"}


def _node(i, label, kind, parent=None, ref=None, **extra):
    d = {"id": i, "label": label, "kind": kind, "ref": ref or i}
    if parent:
        d["parent"] = parent
    d.update(extra)
    return {"data": d}


def _edge(s, t, kind, label="", ref=None):
    return {"data": {"id": f"{kind}:{s}->{t}:{label}", "source": s, "target": t,
                     "kind": kind, "label": label, **({"ref": ref} if ref else {})}}


def _type_def(index, e):
    """Resolve an element's `type` to a definition id via its typed_by relation."""
    for r in index.relations:
        if r.src == e.id and r.kind == "typed_by" and r.resolved:
            return r.dst
    return None


def _nested_parts(index, eid, depth=0) -> int:
    """How many part usages sit inside an element, at any depth (its own definition is not followed)."""
    if depth > 12:
        return 0
    n = 0
    for c in index.elements[eid].children:
        if index.elements[c].kind == "part":
            n += 1 + _nested_parts(index, c, depth + 1)
    return n


def _top_part_usage(index):
    """The part usage outside any definition (at the model root or directly in a package) with the most
    nested parts, as (id, count); None when no such usage has a part."""
    best = None
    for k, e in index.elements.items():
        if e.kind != "part" or (e.parent and index.elements[e.parent].kind != "package"):
            continue
        n = _nested_parts(index, k)
        if n and (best is None or n > best[1]):
            best = (k, n)
    return best


def guess_soi(index) -> str | None:
    """Part def most often named as a requirement subject / satisfier / use case
    subject; ties broken by number of parts it owns. A model with no such evidence
    (usage-only, or only a few part defs) gets its biggest top-level part usage when that
    holds more parts than the best definition."""
    score = Counter()
    evidence = False
    for r in index.relations:
        if r.kind in ("subject", "satisfy") and r.resolved:
            tgt = r.dst if r.kind == "subject" else r.src
            e = index.elements.get(tgt)
            if e and e.kind == "part" and e.parent:
                tgt = e.parent
            if index.elements.get(tgt) and index.elements[tgt].kind == "part def":
                score[tgt] += 2
                evidence = True
    for k, e in index.elements.items():
        if e.kind == "part def":
            score[k] += sum(1 for c in e.children if index.elements[c].kind == "part")
    best = score.most_common(1)[0] if score else None
    if not evidence:
        usage = _top_part_usage(index)
        if usage and (best is None or usage[1] > best[1]):
            return usage[0]
    return best[0] if best else None


# ==========================================================================
# structure
# ==========================================================================

def bdd(index) -> list:
    els, seen = [], set()
    defs = [e for e in index.elements.values() if e.kind in STRUCT_DEFS]
    used_signal = {r.label for r in index.relations if r.kind == "transition"}
    for e in defs:
        attrs = [index.elements[c] for c in e.children if index.elements[c].kind == "attribute"]
        els.append(_node(e.id, e.name, e.kind, attrs=[f"{a.name}: {a.type or ''}"
                                                       + (f" = {a.value}" if a.value else "")
                                                       for a in attrs][:8]))
        seen.add(e.id)
    for e in defs:
        for c in e.children:
            ce = index.elements[c]
            if ce.kind in ("part", "port", "item"):
                t = _type_def(index, ce)
                if t in seen:
                    lab = ce.name + (f" [{ce.multiplicity}]" if ce.multiplicity else "")
                    els.append(_edge(e.id, t, "composition" if ce.kind == "part" else ce.kind, lab, ref=c))
    for r in index.relations:
        if r.kind == "specializes" and r.src in seen and r.dst in seen:
            els.append(_edge(r.src, r.dst, "specializes"))
    _ = used_signal
    return els


def ibd(index, root=None, max_depth=3) -> dict:
    root = root or guess_soi(index)
    if not root or root not in index.elements:
        return {"root": None, "elements": []}
    els, node_of = [], {}           # node_of: (context usage id or None, element id) -> node id

    def expand(def_id, parent_node, prefix, depth, usage_id=None):
        owners = ([index.elements[def_id]] if def_id else []) + ([index.elements[usage_id]] if usage_id else [])
        for owner in owners:
            for c in owner.children:
                ce = index.elements[c]
                if ce.kind not in ("part", "port", "item"):
                    continue
                nid = f"{prefix}/{ce.name}"
                if any(x["data"]["id"] == nid for x in els):
                    continue
                t = _type_def(index, ce)
                lab = ce.name + (f": {index.elements[t].name}" if t and ce.kind != "port" else "") + \
                    (f" [{ce.multiplicity}]" if ce.multiplicity else "")
                els.append(_node(nid, lab, ce.kind, parent_node, ref=c,
                                 conjugated=ce.conjugated))
                node_of[(usage_id or def_id, c)] = nid
                if ce.kind == "part" and (t or ce.children) and depth < max_depth:
                    expand(t, nid, nid, depth + 1, usage_id=c)    # an untyped part with a body is expanded too
                elif ce.kind == "part" and t:
                    for pc in index.elements[t].children:
                        if index.elements[pc].kind == "port":
                            pid = f"{nid}/{index.elements[pc].name}"
                            els.append(_node(pid, index.elements[pc].name, "port", nid, ref=pc))

    rn = index.elements[root]
    els.append(_node(root, f"{rn.name}  «{rn.kind}»", "root"))
    expand(root, root, root, 1)

    def end_node(elem, via):
        if via:                                        # port reached through a usage part
            pnode = next((n for (ctx, eid), n in node_of.items() if eid == via), None)
            if pnode:
                cand = f"{pnode}/{index.elements[elem].name}" if elem in index.elements else None
                if cand and any(x["data"]["id"] == cand for x in els):
                    return cand
                return pnode
        return next((n for (ctx, eid), n in node_of.items() if eid == elem), None)

    for r in index.relations:
        if r.kind in ("connect", "flow", "bind") and r.resolved:
            a, b = end_node(r.src, r.src_part), end_node(r.dst, r.dst_part)
            if a and b and a != b:
                els.append(_edge(a, b, r.kind, r.label))
    return {"root": root, "elements": els}


def parametrics(index) -> list:
    rows = []
    for e in index.elements.values():
        if e.kind in ("constraint def", "calc def", "constraint", "calc") and e.pillar == "structure":
            params = [index.elements[c] for c in e.children if index.elements[c].kind == "attribute"]
            rows.append({"id": e.id, "name": e.name, "kind": e.kind, "type": e.type,
                         "params": [{"name": p.name, "type": p.type, "dir": p.direction or ""}
                                    for p in params],
                         "body": snippet(index, e.id)})
    binds = [{"src": r.src, "dst": r.dst} for r in index.relations if r.kind == "bind"]
    return {"rows": rows, "binds": binds}


# ==========================================================================
# requirements / behavior / packages
# ==========================================================================

def requirement_table(index) -> list:
    reqs = [e for e in index.elements.values() if e.kind in ("requirement", "requirement def")]
    sat, ver = defaultdict(list), defaultdict(list)
    usages_of = defaultdict(list)
    for r in index.relations:
        if r.kind == "satisfy" and r.resolved:
            sat[r.dst].append(r.src)
        elif r.kind == "verify" and r.resolved:
            ver[r.dst].append(r.src)
        elif r.kind == "typed_by" and r.resolved and index.elements[r.src].kind == "requirement":
            usages_of[r.dst].append(r.src)
    rows = []
    for e in reqs:
        if e.kind == "requirement def" and usages_of.get(e.id):
            continue                        # shown through its usage rows
        ids = [e.id] + usages_of.get(e.id, [])
        if e.kind == "requirement" and e.type:
            t = _type_def(index, e)
            ids += [t] if t else []
        s = sorted({x for i in ids for x in sat.get(i, [])})
        v = sorted({x for i in ids for x in ver.get(i, [])})
        doc = e.doc or next((index.elements[i].doc for i in ids if i in index.elements
                             and index.elements[i].doc), "")
        owned = [c for i in ids if i in index.elements for c in index.elements[i].children]
        limits = [f"{index.elements[c].name} = {index.elements[c].value}" for c in owned
                  if index.elements[c].kind == "attribute" and index.elements[c].value]
        subject = next((index.elements[c].type for c in owned
                        if index.elements[c].kind == "subject"), None)
        defined_by = next((i for i in ids[1:] if index.elements[i].kind == "requirement def"), None)
        status = "satisfied" if s and v else "unverified" if s else "unsatisfied"
        rows.append({"id": e.id, "name": e.name, "kind": e.kind, "doc": doc, "limits": limits,
                     "subject": subject, "satisfied_by": s, "verified_by": v, "status": status,
                     "defined_by": defined_by, "line": e.line})
    return rows


def trace_graph(index) -> list:
    els, ids = [], set()

    def add(i):
        if i not in ids and i in index.elements:
            e = index.elements[i]
            els.append(_node(i, e.name, e.kind))
            ids.add(i)
    for e in index.elements.values():
        if e.kind in ("requirement", "requirement def"):
            add(e.id)
    for r in index.relations:
        if r.resolved and (r.kind in ("satisfy", "verify") or
                           (r.kind == "typed_by" and index.elements[r.src].kind == "requirement")):
            add(r.src)
            add(r.dst)
            els.append(_edge(r.src, r.dst, r.kind if r.kind != "typed_by" else "defined_by"))
    return els


def behavior_graph(index) -> list:
    els, ids = [], set()
    containers = [e for e in index.elements.values()
                  if e.kind in ("state def", "action def", "use case def", "use case", "state", "action")
                  and e.pillar == "behavior"]
    for e in containers:
        parent = e.parent if e.parent in {c.id for c in containers} else None
        els.append(_node(e.id, e.name, e.kind, parent))
        ids.add(e.id)
    for e in index.elements.values():
        if e.kind == "start":
            els.append(_node(e.id, "●", "start", e.parent if e.parent in ids else None))
            ids.add(e.id)
        if e.kind in ("actor", "subject") and e.pillar == "behavior":
            t = _type_def(index, e)
            els.append(_node(e.id, f"{e.name}: {index.elements[t].name if t else e.type or ''}",
                             e.kind, e.parent if e.parent in ids else None))
            ids.add(e.id)
    for r in index.relations:
        if r.kind in ("transition", "succession", "initial", "performs", "exhibits") and r.resolved \
                and r.src in ids and r.dst in ids:
            els.append(_edge(r.src, r.dst, r.kind, r.label))
    return els


def package_tree(index) -> list:
    def kids(pid):
        out = []
        for c in (index.elements[pid].children if pid else
                  [k for k, e in index.elements.items() if e.parent is None]):
            e = index.elements[c]
            if e.name.startswith("<") or e.kind in ("attribute", "subject", "start"):
                continue
            node = {"id": c, "name": e.name, "kind": e.kind}
            sub = kids(c) if e.kind == "package" or e.kind.endswith("def") or e.kind in (
                "part", "requirement", "state", "action", "use case") else []
            if sub:
                node["children"] = sub
            out.append(node)
        return out
    imports = [{"from": r.src, "to": r.dst, "resolved": r.resolved}
               for r in index.relations if r.kind in ("import", "dependency")]
    return {"tree": kids(None), "imports": imports}


# ==========================================================================
# source snippets and rule checks
# ==========================================================================

def snippet(index, eid, max_lines=25) -> str:
    e = index.elements.get(eid)
    if not e or not e.line:
        return ""
    lines = getattr(index, "_lines", None)
    if lines is None:                        # split once: build_views asks for one snippet per element
        lines = index._lines = index.source.splitlines()
    out, depth = [], 0
    for ln in lines[e.line - 1:e.line - 1 + 200]:
        out.append(ln)
        depth += ln.count("{") - ln.count("}")
        if depth <= 0 and (";" in ln or "}" in ln or "{" in ln and depth <= 0):
            break
        if len(out) >= max_lines:
            out.append("    …")
            break
    pad = min((len(l) - len(l.lstrip()) for l in out if l.strip()), default=0)
    return "\n".join(l[pad:] for l in out)


def rule_checks(index) -> list:
    """Cheap structural checks that do not need an LLM."""
    f = []
    for row in requirement_table(index):
        if row["status"] == "unsatisfied":
            f.append({"severity": "warning", "ids": [row["id"]], "source": "rule",
                      "text": f"Requirement '{row['name']}' is not satisfied by any element."})
        elif row["status"] == "unverified":
            f.append({"severity": "info", "ids": [row["id"]], "source": "rule",
                      "text": f"Requirement '{row['name']}' has no verification case."})
    connected = {x for r in index.relations if r.kind == "connect" for x in (r.src, r.dst)}
    for e in index.elements.values():
        if e.kind == "port" and index.elements[e.parent].kind == "part def" and e.id not in connected:
            f.append({"severity": "info", "ids": [e.id], "source": "rule",
                      "text": f"Port '{e.name}' on {index.elements[e.parent].name} is never connected."})
    for sd in (e for e in index.elements.values() if e.kind == "state def"):
        states = [c for c in sd.children if index.elements[c].kind == "state"]
        tr = [r for r in index.relations if r.kind in ("transition", "initial") and r.dst in states]
        reach = {r.dst for r in tr}
        out = {r.src for r in index.relations if r.kind == "transition"}
        for s in states:
            if s not in reach:
                f.append({"severity": "warning", "ids": [s], "source": "rule",
                          "text": f"State '{index.elements[s].name}' is never entered (no incoming transition)."})
            elif s not in out:
                f.append({"severity": "info", "ids": [s], "source": "rule",
                          "text": f"State '{index.elements[s].name}' has no outgoing transition (terminal)."})
    f += slip_checks(index)
    for w in index.warnings:
        f.append({"severity": "info", "ids": [], "source": "parser", "text": w})
    f += injection_checks(index.source)
    return f


def _same_or_special(index, a, b) -> bool:
    """True when definition a is b, or one specializes the other (directly or through a chain)."""
    def ups(x):
        seen, todo = {x}, [x]
        while todo:
            cur = todo.pop()
            for r in index.relations:
                if r.kind == "specializes" and r.src == cur and r.resolved and r.dst not in seen:
                    seen.add(r.dst)
                    todo.append(r.dst)
        return seen
    return b in ups(a) or a in ups(b)


def slip_checks(index) -> list:
    """Modelling slips the parser can see without a model: a connection written against the port directions, the
    same connection twice, ports of different types wired together, a feature named like a definition but with no
    type, and a bare top-level part that nothing uses. Each finding names its line."""
    el = index.elements
    f = []

    def add(sev, ids, text):
        f.append({"severity": sev, "ids": [i for i in ids if i in el], "source": "rule", "text": text})

    def nm(i):
        return ".".join(i.split("::")[-2:]) if i in el else i

    conns = [r for r in index.relations if r.kind == "connect" and r.resolved and r.src in el and r.dst in el]
    pairs = defaultdict(list)
    for r in conns:
        pairs[frozenset((r.src, r.dst))].append(r)
        a, b = el[r.src], el[r.dst]
        if a.kind == "port" and b.kind == "port" and a.direction == "in" and b.direction == "out":
            add("warning", [r.src, r.dst],
                f"Line {r.line}: the connection runs from the in port '{nm(r.src)}' to the out port '{nm(r.dst)}', "
                f"against the flow direction. An out port should be the first end.")
        ta, tb = _type_def(index, a), _type_def(index, b)
        if a.kind == "port" and b.kind == "port" and ta and tb and el[ta].kind == "port def"                 and el[tb].kind == "port def" and not _same_or_special(index, ta, tb):
            add("warning", [r.src, r.dst, ta, tb],
                f"Line {r.line}: the connected ports have different types: '{nm(r.src)}' is "
                f"{'~' if a.conjugated else ''}{el[ta].name} and '{nm(r.dst)}' is {'~' if b.conjugated else ''}{el[tb].name}.")
    for rs in pairs.values():
        if len(rs) > 1:
            lines = ", ".join(str(r.line) for r in rs)
            add("warning", [rs[0].src, rs[0].dst],
                f"Lines {lines}: the connection between '{nm(rs[0].src)}' and '{nm(rs[0].dst)}' is written more than "
                f"once, in either direction.")
    def_names = {}
    for e in el.values():
        if e.kind.endswith(" def"):
            def_names.setdefault(e.name, e)
    for e in el.values():
        if e.kind in ("item", "attribute", "port", "part") and not e.type and not e.supers and not e.redefines                 and e.name in def_names and not e.name.startswith("<") and e.parent:
            d = def_names[e.name]
            add("warning", [e.id, d.id],
                f"Line {e.line}: '{e.name}' is named like the {d.kind} '{d.name}' but has no type. "
                f"Write a feature name and give it the type, for example `{e.name[:1].lower() + e.name[1:]} : {d.name}`.")
    referenced = {r.dst for r in index.relations if r.src != r.dst} | {r.src_part for r in index.relations if r.src_part}
    soi = guess_soi(index)
    for e in el.values():
        if e.kind != "part" or (e.parent and el[e.parent].kind != "package") or e.id in referenced:
            continue
        if e.children and any(el[c].kind not in ("attribute", "comment") for c in e.children):
            continue
        if e.id == soi:
            continue
        add("info", [e.id],
            f"Line {e.line}: the part '{e.name}' is declared at the top level and nothing uses it "
            f"(no type refers to it, no connection touches it).")
    return f


# Text in a model that reads like an instruction to an AI (DeHart 2024: models can carry hostile content).
# The agents are told to treat the file as data; this makes such text visible to the person as well.
_INJECTION = re.compile(
    r"ignore (?:all |any |the )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)"
    r"|disregard (?:all |the |any )?(?:previous|prior|above|earlier)"
    r"|system prompt|you are now|new instructions|act as (?:an? )?(?:ai|assistant|system)"
    r"|instead,? (?:output|respond|reply|say|return)"
    r"|(?:do not|don't) (?:follow|obey) (?:the |your )?(?:rules|instructions)"
    r"|<\s*/?\s*(?:system|assistant|user)\s*>", re.IGNORECASE)


def injection_checks(source: str) -> list:
    out = []
    for n, line in enumerate(source.splitlines(), 1):
        m = _INJECTION.search(line)
        if m:
            out.append({"severity": "warning", "ids": [], "source": "safety",
                        "text": f"Line {n} reads like an instruction to an AI (\"{m.group(0)}\"). The agents treat "
                                f"file content as data and will not follow it, but check where this file came from."})
    return out


def build_views(index) -> dict:
    return {"soi_guess": guess_soi(index),
            "bdd": bdd(index),
            "ibd": ibd(index),
            "parametrics": parametrics(index),
            "requirements": requirement_table(index),
            "trace": trace_graph(index),
            "behavior": behavior_graph(index),
            "packages": package_tree(index),
            "snippets": {k: snippet(index, k) for k, e in index.elements.items()
                         if not e.name.startswith("<")},
            "rule_checks": rule_checks(index)}
