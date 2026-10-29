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

from .views import STRUCT_DEFS, build_views, guess_soi

UNANSWERABLE_ATTRS = ("mass", "unit cost", "service life", "operating voltage")


@dataclass
class Item:
    id: str
    category: str                 # requirements | structure | behavior | unanswerable
    kind: str                     # satisfy, verify, type_of, contains, connected, trigger, next_states, after, value, abstain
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
            if len(parts) >= 2:
                items.append(_item("contains", "structure", f"Which parts does '{e.name}' contain directly?",
                                   "ids", parts, evidence=[e.id] + parts, line=e.line))
    trans_owner, succ_owner = defaultdict(list), defaultdict(list)
    for r in index.relations:
        if not r.resolved:
            continue
        if r.kind == "connect":
            a = f"{_s(r.src_part)}.{_s(r.src)}" if r.src_part else _s(r.src)
            items.append(_item("connected", "structure", f"Which port is '{a}' connected to?", "ids", [r.dst],
                               alt=[r.dst_part] if r.dst_part else [], evidence=[r.src, r.dst], line=r.line))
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
