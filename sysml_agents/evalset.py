"""Verified questions with ground truth taken mechanically from the parser (no LLM).

Level 1 of the evaluation (sysml-bench, Dunn 2026; SysMBench, Jin et al. 2025): ask a model questions whose
answers are encoded in the file, score the answers against ground truth, and compare input conditions
(raw text vs pre-rendered views). Every item records whether it is answerable from the text and from the
GUI's diagrams, so a text-vs-diagram comparison only uses questions both can answer.
The same items drive the Level-2 understanding quiz (Hoffman et al. 2018): multiple choice, no model calls.
"""
from __future__ import annotations

import hashlib
import random
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field

from .views import STRUCT_DEFS, build_views, guess_soi, requirement_table

UNANSWERABLE_ATTRS = ("mass", "unit cost", "service life", "operating voltage")


@dataclass
class Item:
    id: str
    category: str                 # requirements | structure | behavior | unanswerable
    kind: str                     # satisfy, verify, req_status, req_count, req_of, type_of, contains, connected, port_of, crosses, unconnected, trigger, next_states, after, value, abstain
    question: str
    answer: str                   # "ids" | "value" | "abstain"
    gold: list                    # element ids, or [value]; empty ids = "nothing"
    alt: list = field(default_factory=list)       # extra ids accepted as correct (usage that owns a port)
    text_ok: bool = True
    diagram_ok: bool = True
    evidence: list = field(default_factory=list)
    line: int = 0

    def public(self) -> dict:
        return asdict(self)


def _s(i):
    return str(i).split("::")[-1]


def _item(kind, category, question, answer, gold, **kw) -> Item:
    iid = f"{kind}:{hashlib.sha256(question.encode()).hexdigest()[:8]}"
    return Item(iid, category, kind, question, answer, list(gold), **kw)


CARRIER_KINDS = ("item def", "port def", "interface def", "connection def")     # what a connection or flow can carry


def _port_owner_pool(index, owner: str) -> list:
    """Part definitions that neither are `owner` nor inherit from it: the real distractors for port_of."""
    el = index.elements
    sup = defaultdict(list)
    for r in index.relations:
        if r.kind == "specializes":
            sup[r.src].append(r)

    def inherits(a, seen):
        for r in sup.get(a, []):
            if not r.resolved or r.dst == owner:       # an unresolved parent might be the owner: do not risk it
                return True
            if r.dst not in seen and inherits(r.dst, seen | {r.dst}):
                return True
        return False
    pool, names = [], {el[owner].name}
    for k in sorted(el):
        e = el[k]
        if e.kind == "part def" and not e.name.startswith("<") and e.name not in names and not inherits(k, {k}):
            names.add(e.name)
            pool.append(k)
    return pool


def _carrier_pool(index, gold: str) -> list:
    """Item, port, interface and connection definitions other than `gold`, the same kind as `gold` first."""
    el = index.elements
    names, pool = {el[gold].name}, []
    for k in sorted(el, key=lambda k: (el[k].kind != el[gold].kind, k)):
        e = el[k]
        if e.kind in CARRIER_KINDS and e.name not in names and not e.name.startswith("<"):
            names.add(e.name)
            pool.append(k)
    return pool


def _port_label(el, p: str) -> str:
    return f"{el[el[p].parent].name}.{el[p].name}"


def _unconnected_scopes(index) -> list[dict]:
    """Assemblies in which exactly one port of the inner parts has no connection, only where the parser can tell:
    every connection resolved and attributed to its assembly, one usage per part definition, no inherited ports."""
    el = index.elements
    wires = [r for r in index.relations if r.kind in ("connect", "flow", "bind")]
    if any(not r.resolved for r in wires) or any("connect ends" in w for w in index.warnings):
        return []
    types = {r.src: r.dst for r in index.relations if r.kind == "typed_by" and r.resolved}
    typed = {r.src for r in index.relations if r.kind == "typed_by"}
    wired = defaultdict(set)                    # assembly -> ports that some connection in it touches
    for r in wires:
        for port, part in ((r.src, r.src_part), (r.dst, r.dst_part)):
            if el.get(port) is None or el[port].kind != "port":
                continue
            if part not in el or types.get(part) != el[port].parent:
                return []                        # the end path is deeper than one usage: cannot attribute it
            wired[el[part].parent].add(port)
    out = []
    for aid in sorted(wired):
        asm = el.get(aid)
        if asm is None or asm.supers:
            continue
        ports, used, ok = [], set(), True
        for c in (c for c in asm.children if el[c].kind == "part"):
            t = types.get(c)
            if el[c].supers or (c in typed and not t):
                ok = False
                break
            own = [x for x in el[c].children if el[x].kind == "port"]
            inherited = []
            if t:
                if el[t].kind != "part def" or el[t].supers or t in used:
                    ok = False
                    break
                used.add(t)
                inherited = [x for x in el[t].children if el[x].kind == "port"]
            ports += inherited + own
        if not ok or not wired[aid] <= set(ports) or any(el[p].name.startswith("<") for p in ports):
            continue
        if len({_port_label(el, p) for p in ports}) != len(ports):
            continue
        free = [p for p in ports if p not in wired[aid]]
        linked = [p for p in ports if p in wired[aid]]
        if len(free) == 1 and len(linked) >= 3:
            out.append({"assembly": aid, "gold": free[0], "connected": linked})
    return out


def _structure_items(index, views, types) -> list[Item]:
    """port_of, crosses and unconnected: asked only where the parser gives one exact answer and the file holds
    at least three real distractors (never invented ones)."""
    el = index.elements
    items: list[Item] = []
    bdd_ports = {x["data"].get("ref") for x in views.get("bdd", []) if x["data"].get("kind") == "port"}
    flow_edges = {x["data"].get("label") for x in (views.get("ibd") or {}).get("elements", [])
                  if x["data"].get("kind") == "flow"}
    names = defaultdict(int)                   # port_of needs a port name that is unique in the file
    for e in el.values():
        if e.kind == "port":
            names[e.name] += 1
    for e in el.values():
        if e.kind == "port" and e.parent in el and el[e.parent].kind == "part def" and names[e.name] == 1 \
                and not e.name.startswith("<") and len(_port_owner_pool(index, e.parent)) >= 3:
            usages = sorted(k for k, t in types.items() if t == e.parent and el[k].kind == "part")
            items.append(_item("port_of", "structure", f"Which part declares the port '{e.name}'?", "ids", [e.parent],
                               alt=usages, diagram_ok=e.id in bdd_ports, evidence=[e.id, e.parent], line=e.line))
    pairs = defaultdict(int)                   # two links between the same ends would give the question two answers
    for r in index.relations:
        if r.resolved and r.kind in ("connect", "flow"):
            pairs[(r.kind, frozenset((r.src, r.dst)))] += 1
    for r in index.relations:
        if not r.resolved or r.kind not in ("connect", "flow") or pairs[(r.kind, frozenset((r.src, r.dst)))] != 1:
            continue
        if r.src not in el or r.dst not in el:
            continue
        gold, diag = None, True
        a = f"{_s(r.src_part)}.{_s(r.src)}" if r.src_part else _s(r.src)
        b = f"{_s(r.dst_part)}.{_s(r.dst)}" if r.dst_part else _s(r.dst)
        if r.kind == "connect":
            if el[r.src].kind != "port" or el[r.dst].kind != "port":
                continue
            named = [e for e in el.values() if e.kind in ("interface", "connection") and e.line == r.line
                     and r.label and e.name == r.label]
            if named and named[0].id in types and el[types[named[0].id]].kind in ("interface def", "connection def"):
                gold, diag = types[named[0].id], False        # the file types the interface itself
            elif types.get(r.src) and types.get(r.src) == types.get(r.dst) and el[types[r.src]].kind == "port def":
                gold, diag = types[r.src], r.src in bdd_ports and r.dst in bdd_ports   # both ends carry one port type
            if gold is None:
                continue
            via = f"the '{r.label}' interface" if r.label else "the connection"
            q = f"What crosses {via} between '{a}' and '{b}'? Name the type the file gives it."
        else:
            t = re.split(r"(?<!:):(?!:)", r.label or "")[-1].strip().strip("'")
            hits = [k for k, e in el.items() if e.kind == "item def" and t
                    and (k == t or k.endswith("::" + t.replace(".", "::")))]
            holder = el.get(r.src_part or r.src)
            if len(hits) != 1 or holder is None or holder.parent not in el:
                continue
            gold, diag = hits[0], r.label in flow_edges
            q = f"In '{el[holder.parent].name}', what flows from '{a}' to '{b}'? Name the type the file gives it."
        if len(_carrier_pool(index, gold)) >= 3:
            items.append(_item("crosses", "structure", q, "ids", [gold], diagram_ok=diag,
                               evidence=[r.src, r.dst, gold], line=r.line))
    soi = views.get("soi_guess")
    for sc in _unconnected_scopes(index):
        asm, port = el[sc["assembly"]], sc["gold"]
        items.append(_item("unconnected", "structure",
                           f"Among the ports of the parts inside '{asm.name}', which one is not connected to anything?",
                           "ids", [port], diagram_ok=asm.id == soi, evidence=[port, asm.id], line=el[port].line))
    return items


STATUS_LABELS = ("Satisfied and verified", "Satisfied, not verified", "Verified, not satisfied",
                 "Neither satisfied nor verified")
COUNT_TOTAL_Q = "How many requirements does the model state?"


def _status_of(row: dict) -> str:
    s, v = bool(row["satisfied_by"]), bool(row["verified_by"])
    return STATUS_LABELS[0 if s and v else 1 if s else 2 if v else 3]


def _requirement_rows(index, views) -> list:
    """The requirement table, but only when its facts are exact: every satisfy and verify statement resolved, every
    requirement usage resolved to its definition, and one row per requirement name. A requirement usage and the
    definition it is typed by are one row (the parser's requirement table already folds them together)."""
    el = index.elements
    for r in index.relations:
        if r.kind in ("satisfy", "verify") and not r.resolved:
            return []
        if r.kind == "typed_by" and not r.resolved and r.src in el and el[r.src].kind == "requirement":
            return []
    rows = views.get("requirements") or []
    if len({r["name"] for r in rows}) != len(rows):
        return []
    return rows


def _requirement_items(index, views) -> list[Item]:
    """req_status, req_count and req_of: new questions about the same trace facts as satisfy and verify.
    Counting population: requirement rows, one per requirement usage (its definition folded in) or per lone
    definition. req_count needs at least three requirements so the options can be real small integers."""
    el = index.elements
    rows = _requirement_rows(index, views)
    items: list[Item] = []
    for row in rows:
        items.append(_item("req_status", "requirements",
                           f"What is the status of the requirement '{row['name']}': does anything in the model satisfy it, "
                           f"and does a verification case verify it?", "value", [_status_of(row)],
                           evidence=[row["id"]] + row["satisfied_by"] + row["verified_by"], line=row["line"]))
    if len(rows) >= 3:
        groups = [
            (f"{COUNT_TOTAL_Q} A requirement and the definition it is typed by count once.", rows),
            ("How many requirements does nothing in the model satisfy?", [r for r in rows if not r["satisfied_by"]]),
            ("How many requirements does no verification case verify?", [r for r in rows if not r["verified_by"]]),
            ("How many requirements are both satisfied and verified?",
             [r for r in rows if r["satisfied_by"] and r["verified_by"]]),
            ("How many requirements are satisfied but not verified?",
             [r for r in rows if r["satisfied_by"] and not r["verified_by"]]),
        ]
        for q, members in groups:
            items.append(_item("req_count", "requirements", q, "value", [str(len(members))],
                               evidence=[r["id"] for r in members],
                               line=(members or rows)[0]["line"]))
    by_elem = defaultdict(list)
    for row in rows:
        for x in row["satisfied_by"]:
            by_elem[x].append(row)
    names = defaultdict(int)
    for e in el.values():
        names[e.name] += 1
    for x, hit in by_elem.items():
        if len(hit) == 1 and x in el and names[el[x].name] == 1 and not el[x].name.startswith("<") \
                and len(rows) - 1 >= 3:
            rel = next((r for r in index.relations if r.kind == "satisfy" and r.resolved and r.src == x
                        and r.dst in (hit[0]["id"], hit[0]["defined_by"])), None)
            items.append(_item("req_of", "requirements",
                               f"Which requirement does '{el[x].name}' satisfy? The file names exactly one.",
                               "ids", [hit[0]["id"]], evidence=[x, hit[0]["id"]],
                               line=rel.line if rel else hit[0]["line"]))
    return items


def build_items(index, views=None) -> list[Item]:
    views = views or build_views(index)
    el = index.elements
    items: list[Item] = []
    for r in views["requirements"]:
        items.append(_item("satisfy", "requirements",
                           f"Which model element satisfies the requirement '{r['name']}'? Answer 'none' if nothing does.",
                           "ids", r["satisfied_by"], evidence=[r["id"]] + r["satisfied_by"], line=r["line"]))
        items.append(_item("verify", "requirements",
                           f"Which verification case verifies the requirement '{r['name']}'? Answer 'none' if nothing does.",
                           "ids", r["verified_by"], evidence=[r["id"]] + r["verified_by"], line=r["line"]))
    types = {r.src: r.dst for r in index.relations if r.kind == "typed_by" and r.resolved}
    for e in el.values():
        if e.kind == "part" and e.id in types and e.parent in el:
            items.append(_item("type_of", "structure",
                               f"What is the definition (type) of the part '{el[e.parent].name}.{e.name}'?",
                               "ids", [types[e.id]], evidence=[e.id, types[e.id]], line=e.line))
        if e.kind in STRUCT_DEFS:
            parts = [c for c in e.children if el[c].kind == "part"]
            if parts:                      # was `>= 2`, which dropped every block that holds a single part
                q = (f"Which parts does '{e.name}' contain directly?" if len(parts) > 1
                     else f"Which part does '{e.name}' contain directly?")
                items.append(_item("contains", "structure", q, "ids", parts, evidence=[e.id] + parts, line=e.line))
    items += _structure_items(index, views, types)
    items += _requirement_items(index, views)
    trans_owner, succ_owner = defaultdict(list), defaultdict(list)
    port_links = defaultdict(int)          # the reverse question is only exact for a port with a single connection
    for r in index.relations:
        if r.resolved and r.kind == "connect":
            port_links[r.src] += 1
            port_links[r.dst] += 1
    for r in index.relations:
        if not r.resolved:
            continue
        if r.kind == "connect":
            a = f"{_s(r.src_part)}.{_s(r.src)}" if r.src_part else _s(r.src)
            items.append(_item("connected", "structure", f"Which port is '{a}' connected to?", "ids", [r.dst],
                               alt=[r.dst_part] if r.dst_part else [], evidence=[r.src, r.dst], line=r.line))
            b = f"{_s(r.dst_part)}.{_s(r.dst)}" if r.dst_part else _s(r.dst)
            if port_links[r.src] == 1 and port_links[r.dst] == 1 and r.src != r.dst:
                items.append(_item("connected", "structure", f"Which port is '{b}' connected to?", "ids", [r.src],
                                   alt=[r.src_part] if r.src_part else [], evidence=[r.dst, r.src], line=r.line))
        elif r.kind == "transition" and r.dst in el:
            trans_owner[el[r.dst].parent].append(r)
        elif r.kind == "succession" and r.dst in el:
            succ_owner[el[r.dst].parent].append(r)
    for owner, rs in trans_owner.items():
        sm = el[owner].name if owner in el else "the state machine"
        nxt = defaultdict(list)
        for r in rs:
            nxt[r.src].append(r)
            if r.label:
                items.append(_item("trigger", "behavior",
                                   f"In '{sm}', which event triggers the transition from '{_s(r.src)}' to '{_s(r.dst)}'?",
                                   "value", [r.label], evidence=[r.src, r.dst], line=r.line))
        for src, out in nxt.items():
            if src in el and el[src].kind == "state":
                items.append(_item("next_states", "behavior", f"In '{sm}', which states can '{_s(src)}' go to next?",
                                   "ids", sorted({r.dst for r in out}), evidence=[src] + [r.dst for r in out],
                                   line=out[0].line))
    for owner, rs in succ_owner.items():
        act = el[owner].name if owner in el else "the activity"
        for r in rs:
            items.append(_item("after", "behavior",
                               f"In the activity '{act}', which action comes right after '{_s(r.src)}'?",
                               "ids", [r.dst], evidence=[r.src, r.dst], line=r.line))
    for e in el.values():
        if e.kind == "attribute" and e.value and e.parent in el and el[e.parent].pillar != "behavior":
            owner = el[e.parent]
            attrs = [c for c in owner.children if el[c].kind == "attribute"]
            shown = owner.kind in STRUCT_DEFS and attrs.index(e.id) < 8    # the BDD lists up to 8 attributes
            items.append(_item("value", "structure" if owner.pillar == "structure" else "requirements",
                               f"What value does the model give '{owner.name}.{e.name}'?", "value", [e.value],
                               diagram_ok=shown, evidence=[e.id], line=e.line))
    soi = guess_soi(index)
    defs = ([soi] if soi else []) + [k for k, e in el.items() if e.kind == "part def" and k != soi]
    for d in defs[:3]:
        names = " ".join(el[c].name.lower() for c in el[d].children if el[c].kind == "attribute")
        for attr in UNANSWERABLE_ATTRS:
            if attr.split()[-1] not in names:
                items.append(_item("abstain", "unanswerable",
                                   f"What is the {attr} of '{el[d].name}' according to the model?", "abstain", [],
                                   evidence=[d], line=el[d].line))
                break
    seen, unique = set(), []
    for it in items:
        if it.question not in seen:
            seen.add(it.question)
            unique.append(it)
    return unique


def select(items: list[Item], n: int | None = None, offset: int = 0, category: str | None = None) -> list[Item]:
    """Deterministic, stratified pick: round-robin over kinds so a small set still covers every kind."""
    pool = [i for i in items if not category or category == "all" or i.category == category]
    by_kind = defaultdict(list)
    for it in sorted(pool, key=lambda i: i.id):
        by_kind[it.kind].append(it)
    kinds = sorted(by_kind)
    out, k = [], 0
    while any(by_kind.values()) and (n is None or len(out) < n + offset):
        kind = kinds[k % len(kinds)]
        if by_kind[kind]:
            out.append(by_kind[kind].pop(0))
        k += 1
    return out[offset:offset + n] if n is not None else out


# ==========================================================================
# scoring (rubric per answer type)
# ==========================================================================

ABSTAIN_RE = re.compile(r"\b(not (?:specified|stated|modell?ed|defined|given|included|in the (?:model|file))"
                        r"|no (?:such|information|value)|unknown|cannot be determined"
                        r"|does not (?:specify|say|include|contain|define))\b", re.IGNORECASE)
NONE_RE = re.compile(r"\b(none|nothing|no element|no verification|not satisfied|not verified)\b", re.IGNORECASE)
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def score(item: Item, resp: dict, index) -> dict:
    ids = [x for x in (resp.get("answer_ids") or []) if isinstance(x, str)]
    text = str(resp.get("answer_text") or "")
    abstained = bool(resp.get("abstain")) or bool(ABSTAIN_RE.search(text))
    pred = {index.resolve_id(x) for x in ids} - {None}
    invented = [x for x in ids if index.resolve_id(x) is None and x.strip().lower() not in ("none", "")]
    if item.answer == "abstain":
        s = 1.0 if abstained else 0.0
    elif item.answer == "ids":
        gold = set(item.gold)
        pred = {g for g in gold for p in pred if p == g or p in item.alt} | (pred - set(item.alt))
        if not gold:
            s = 1.0 if not pred and (NONE_RE.search(text) or abstained or not ids) else 0.0
        else:
            tp = len(pred & gold)
            prec, rec = (tp / len(pred) if pred else 0.0), tp / len(gold)
            s = round(2 * prec * rec / (prec + rec), 3) if tp else 0.0
    else:
        g = str(item.gold[0])
        hay = " ".join([text] + [index.elements[p].name for p in pred if p in index.elements] + ids)
        gnums = _NUM.findall(g)
        if gnums and re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", g):
            s = 1.0 if any(abs(float(x) - float(gnums[0])) < 1e-9 for x in _NUM.findall(hay)) else 0.0
        else:
            norm = lambda v: re.sub(r"[\s_'\"]", "", v.lower())   # noqa: E731
            s = 1.0 if norm(g) and norm(g) in norm(hay) else 0.0
    # lenient: the written answer names every gold element even if the cited ids were wrong (a model that
    # cites the parent activity but writes "heatAndSpin" understood the model; the strict score stays as is)
    lenient = s
    if s < 1.0 and item.answer == "ids" and item.gold and not abstained:
        names = [re.escape(_s(g)) for g in item.gold]
        if all(re.search(rf"(?<![\w]){n}(?![\w])", text, re.I) for n in names):
            lenient = 1.0
    return {"score": s, "lenient": lenient, "abstained": abstained, "pred": sorted(pred), "invented": invented}


# ==========================================================================
# understanding quiz (multiple choice, no model calls)
# ==========================================================================

NOT_SPECIFIED = "The model does not specify this"
NONE_LABEL = "Nothing in the model does this"


def _label(index, ids):
    return ", ".join(sorted(_s(i) for i in ids)) if ids else NONE_LABEL


def _src_line(index, line: int) -> str:
    lines = index.source.splitlines()
    return lines[line - 1].strip() if 0 < line <= len(lines) else ""


def _names(ids, limit: int = 6) -> str:
    ids = list(ids)
    text = ", ".join(_s(i) for i in ids[:limit])
    return text + (f" and {len(ids) - limit} more" if len(ids) > limit else "")


def _rels(index, kind: str) -> list:
    return [r for r in index.relations if r.resolved and r.kind == kind]


def _what_is_true_of(index, it: Item, eid: str) -> tuple[str, int]:
    """What the file says about one element that a wrong option named, as (sentence, line)."""
    el = index.elements
    e = el.get(eid)
    name, line = _s(eid), (e.line if e else it.line)
    k = it.kind
    if k in ("satisfy", "verify"):
        verb = "satisfies" if k == "satisfy" else "verifies"
        hits = [r for r in _rels(index, k) if eid in (r.src, r.src_part)]
        if hits:
            return f"{name} {verb} {_names(r.dst for r in hits)}, not this requirement.", hits[0].line
        return f"{name} {verb} no requirement in the file.", line
    if k == "req_of":
        row = next((r for r in requirement_table(index) if r["id"] == eid), None)
        by = _names(row["satisfied_by"]) if row and row["satisfied_by"] else "nothing"
        return f"{name} is satisfied by {by}, not by {_names(it.evidence[:1])}.", (row["line"] if row else line)
    if k == "type_of":
        kind = f" ({e.kind})" if e else ""
        return (f"{name}{kind} is declared at line {line}, but it is not the type of this part; "
                f"the file types it as {_names(it.gold)} (line {it.line}).", line)
    if k == "contains":
        owner = el[e.parent].name if e and e.parent in el else "somewhere else"
        return f"{name} is not a direct part of this block; it belongs to {owner}.", line
    if k == "connected":
        links = [r for r in _rels(index, "connect") if eid in (r.src, r.dst)]
        partners = [r.dst if r.src == eid else r.src for r in links]
        if partners:
            return f"{name} is connected to {_names(partners)}, not to the port in the question.", links[0].line
        return f"{name} has no connection in the file.", line
    if k == "port_of":
        ports = [c for c in e.children if el[c].kind == "port"] if e else []
        own = f"declares {_names(ports)}" if ports else "declares no ports"
        return f"{name} {own}, not this port; the file puts it on {_names(it.gold)} (line {it.line}).", line
    if k == "crosses":
        kind = f" ({e.kind})" if e else ""
        return (f"{name}{kind} is declared at line {line}, but it is not what crosses here; "
                f"the file gives {_names(it.gold)} (line {it.line}).", line)
    if k == "unconnected":
        links = [r for r in _rels(index, "connect") + _rels(index, "bind") if eid in (r.src, r.dst)]
        partners = [r.dst if r.src == eid else r.src for r in links]
        if partners:
            return f"{name} is connected to {_names(partners)} (line {links[0].line}), so it is not the unconnected port.", links[0].line
        return f"{name} is not connected to anything either, but the file leaves another port in the question unconnected.", line
    if k == "next_states":
        preds = [r.src for r in _rels(index, "transition") if r.dst == eid]
        return (f"No transition from this state goes to {name}" + (f"; {name} is entered from {_names(preds)}." if preds else "."), line)
    if k == "after":
        preds = [r.src for r in _rels(index, "succession") if r.dst == eid]
        return (f"{name} follows {_names(preds)}, not this action." if preds else f"{name} is not placed right after this action.", line)
    return f"{name} is declared at line {line} but is not the answer to this question.", line


def _value_note(index, it: Item, value: str) -> tuple[str, int]:
    """Why a wrong value (or a wrong 'not specified') is wrong."""
    el = index.elements
    if it.answer == "abstain":
        owner = el.get(it.evidence[0]) if it.evidence else None
        asked = (re.search(r"What is the (.+?) of", it.question) or [None, "value"])[1]
        inside = [el[c].name for c in owner.children if not el[c].name.startswith("<")] if owner else []
        listed = (f"{owner.name} contains only: {_names(inside, 8)}, and none of them is a {asked}." if inside
                  else f"{owner.name if owner else 'It'} contains nothing that gives a {asked}.")
        return f"The file gives no such value. {listed}", (owner.line if owner else it.line)
    if value == NOT_SPECIFIED:
        return f"The file does give a value: {it.gold[0]} (line {it.line}).", it.line
    if it.kind == "req_status":
        row = next((r for r in requirement_table(index) if r["id"] == it.evidence[0]), None)
        if row:
            sat = _names(row["satisfied_by"]) if row["satisfied_by"] else "nothing"
            ver = _names(row["verified_by"]) if row["verified_by"] else "no verification case"
            return (f"{row['name']} is satisfied by {sat} and verified by {ver}, so its status is "
                    f"'{it.gold[0]}', not '{value}'."), it.line
    if it.kind == "req_count":
        who = f": {_names(it.evidence)}" if it.evidence else "; no requirement qualifies"
        return f"Counting as the question defines it gives {it.gold[0]}, not {value}{who}.", it.line
    if it.kind == "trigger":
        hits = [r for r in _rels(index, "transition") if r.label == value]
        if hits:
            r = hits[0]
            return f"'{value}' triggers {_s(r.src)} to {_s(r.dst)} (line {r.line}), a different transition.", r.line
        return f"No transition in the file uses '{value}' as a trigger.", it.line
    hits = [e for e in el.values() if e.kind == "attribute" and e.value == value and e.id not in it.evidence]
    if hits:
        e = hits[0]
        owner = el[e.parent].name if e.parent in el else ""
        return f"{value} is the value of {owner + '.' if owner else ''}{e.name} (line {e.line}), not of this attribute.", e.line
    return f"The value {value} does not appear anywhere in the file.", it.line


def explain_choice(index, it: Item, label: str, ids: list, correct: bool) -> dict:
    """Evidence for one answer choice, from the parser only: what the file says, with its source line."""
    el = index.elements
    if correct:
        if it.answer == "ids" and not it.gold:
            note, line = "Correct: the file relates nothing to it in this way.", it.line
        elif it.answer == "abstain":
            note, line = _value_note(index, it, NOT_SPECIFIED)[0].replace("The file gives no such value.", "Correct: the file never gives this value."), it.line
        else:
            note, line = "Correct: this is what the file says.", it.line
        shown = [e for e in it.evidence if e in el]
    elif it.answer == "ids":
        gold = set(it.gold)
        extra = [i for i in ids if i not in gold and i not in it.alt]
        missing = [g for g in it.gold if g not in ids and not any(a in ids for a in it.alt)]
        bits, line = [], it.line
        if not ids:
            bits.append(f"The file does relate something this way: {_names(it.gold)}.")
        for n, i in enumerate(extra[:3]):
            text, ln = _what_is_true_of(index, it, i)
            bits.append(text)
            line = ln if n == 0 else line
        if missing and ids and set(ids) & gold:       # a partly right list: say what it leaves out
            bits.append(f"It leaves out {_names(missing)}"
                        + (f" (line {el[missing[0]].line})." if missing[0] in el else "."))
        note = " ".join(bits) or "The file does not say this."
        shown = [i for i in dict.fromkeys(extra + missing + list(it.gold)) if i in el]
    else:
        note, line = _value_note(index, it, label)
        shown = [e for e in it.evidence if e in el]
    return {"label": label, "correct": correct, "note": note, "ids": shown[:8], "line": line,
            "source_line": _src_line(index, line)}


def quiz_item(index, items: list[Item], item_id: str) -> dict | None:
    it = next((i for i in items if i.id == item_id), None)
    if it is None:
        return None
    rng = random.Random(it.id)
    el = index.elements
    option_ids: dict = {}
    if it.answer == "abstain":
        correct = NOT_SPECIFIED
        fakes = ["0.8 kg", "1.5 kg", "350 g", "$120", "5 years", "12 V", "2.4 kg"]
        distractors = rng.sample(fakes, 3)
    elif it.kind == "req_status":
        correct = str(it.gold[0])
        distractors = [lab for lab in STATUS_LABELS if lab != correct]        # the four fixed options
    elif it.kind == "req_count":
        correct = str(it.gold[0])
        a, total = int(correct), len(requirement_table(index))
        is_total = it.question.startswith(COUNT_TOTAL_Q)
        near = [n for n in range(max(0, a - 3), a + 4) if n != a and (is_total or n <= total)]
        near.sort(key=lambda n: (abs(n - a), rng.random()))                  # small integers close to the answer
        distractors = [str(n) for n in near[:3]]
    elif it.kind == "req_of":
        pool = [r["id"] for r in requirement_table(index) if r["id"] != it.gold[0]]
        correct = _label(index, it.gold)
        picked = rng.sample(pool, 3)
        opts = {_s(p): [p] for p in picked}
        distractors = sorted(opts)
        option_ids = {**opts, correct: list(it.gold)}
    elif it.answer == "value":
        correct = str(it.gold[0])
        same = sorted({str(i.gold[0]) for i in items if i.kind == it.kind and str(i.gold[0]) != correct})
        distractors = rng.sample(same, min(3, len(same)))
        try:
            base = float(correct)
            distractors += [f"{base * f:g}" for f in (2, 0.5, 1.5)]
        except ValueError:
            pass
        distractors = [d for d in dict.fromkeys(distractors) if d != correct][:3] + [NOT_SPECIFIED]
        distractors = distractors[:3]
    elif it.kind in ("port_of", "crosses", "unconnected"):
        # only real elements of the file: the pools are computed from the parser, never made up
        if it.kind == "unconnected":
            sc = next(s for s in _unconnected_scopes(index) if s["gold"] == it.gold[0])
            pool = sorted(sc["connected"])
            correct = _port_label(el, it.gold[0])
            label_of = lambda i: _port_label(el, i)                      # noqa: E731
        else:
            pool = (_port_owner_pool(index, it.gold[0]) if it.kind == "port_of"
                    else _carrier_pool(index, it.gold[0]))
            pool = [p for p in pool if p not in it.alt]
            correct = _label(index, it.gold)
            label_of = lambda i: _s(i)                                    # noqa: E731
        same = [p for p in pool if el[p].kind == el[it.gold[0]].kind]
        picked = rng.sample(same, min(3, len(same)))
        picked += rng.sample([p for p in pool if p not in picked], min(3 - len(picked), len(pool) - len(picked)))
        opts = {label_of(p): [p] for p in picked}
        distractors = sorted(opts)[:3]
        option_ids = {**opts, correct: list(it.gold)}
    else:
        correct = _label(index, it.gold)
        kinds = {el[g].kind for g in it.gold if g in el} or {"part", "part def"}
        asked = {n.split(".")[-1] for n in re.findall(r"'([^']+)'", it.question)}    # never offer the question's own subject
        pool = sorted(k for k, e in el.items() if e.kind in kinds and k not in it.gold and k not in it.evidence
                      and e.name not in asked and not e.name.startswith("<"))
        opts = {}                                  # label -> the ids it names, for the per-choice evidence
        for _ in range(30):
            if len(opts) >= 3 or not pool:
                break
            if len(it.gold) > 1:
                swap = list(it.gold)
                swap[rng.randrange(len(swap))] = rng.choice(pool)
                cand = rng.choice([swap, it.gold[:-1], list(it.gold) + [rng.choice(pool)]])
            else:
                cand = [rng.choice(pool)] if it.gold else [rng.choice(pool)]
            lab = _label(index, cand)
            if lab != correct:
                opts.setdefault(lab, list(cand))
        if it.gold and len(opts) < 3:
            opts.setdefault(NONE_LABEL, [])
        distractors = sorted(opts)[:3]
        option_ids = {**opts, correct: list(it.gold)}
    labels = [correct] + [d for d in distractors if d != correct]
    rng.shuffle(labels)
    keys = "abcd"
    options = [{"key": keys[n], "label": lab} for n, lab in enumerate(labels[:4])]
    correct_key = next(o["key"] for o in options if o["label"] == correct)
    choices = [{"key": o["key"], **explain_choice(index, it, o["label"], option_ids.get(o["label"], []), o["key"] == correct_key)}
               for o in options]
    return {"id": it.id, "question": it.question, "category": it.category, "kind": it.kind, "options": options,
            "correct_key": correct_key, "correct_label": correct, "evidence": [e for e in it.evidence if e in el],
            "line": it.line, "source_line": _src_line(index, it.line), "choices": choices}


def quiz(index, views=None, n: int = 5, offset: int = 0, category: str | None = None) -> list[dict]:
    items = build_items(index, views)
    picked = select(items, n=n, offset=offset, category=category)
    out = []
    for it in picked:
        q = quiz_item(index, items, it.id)
        out.append({k: q[k] for k in ("id", "question", "category", "kind", "options")})   # answer stays server-side
    return out
