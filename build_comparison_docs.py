"""Build two evidence-backed comparison documents from saved results (no model calls).

1. Stakeholders: the Guide answers (SE, ME, PM) from compare_audiences.py. Saved files from before 2026-11-15 also
   hold three experience levels per role, and those still build; newer files have one answer per role.
2. Base models: every agent's output for the same file under different base models (run_model_variant.py).

    python build_comparison_docs.py --stakeholders results_sysml/compare/milk_frother-<stamp>.json \
        --models gpt-oss-120b=<key> claude-on-arc=<key> qwen2.5-14b=<key>

Evidence is the source line of each cited element (from the parser), the fact-check evidence, and the parser's
own relation list. Writes results_sysml/compare/*.md
"""
import argparse
import json
import os
import re

from sysml_agents.parser import parse_sysml
from sysml_agents.validator import DIRECTED_KINDS, relation_pairs

OUT = os.path.join("results_sysml", "compare")
ROLE_ORDER = [("se", "Systems engineer (SE)"), ("mechanical", "Mechanical engineer (ME)"), ("pm", "Project manager (PM)")]
LEVELS = ["novice", "practitioner", "expert"]      # only in saved comparison files from before the level was removed
PILLARS = ["requirements", "structure", "behavior", "packages"]
TERMS = {   # simple word-stem counts, to back up statements about emphasis
    "traceability": r"traceab|trace\b|satisf",
    "verification": r"verif|test",
    "requirements": r"requirement",
    "interfaces and ports": r"interface|port\b|ports\b|connect|flow",
    "physical detail": r"tolerance|material|dimension|load|torque|thermal|heat",
    "status and risk": r"risk|gap|missing|unsatisfied|orphan|incomplete|unverified|schedule",
    "behavior": r"state|transition|behavio|activity|action",
    "parametrics": r"parametric|equation|constraint|bound",
}
SYSML_WORDS = r"part def|port def|requirement def|state def|action def|satisfy|verify|\bbind|connection|attribute|parametric|constraint"
CHECKED_KINDS = ("satisfy", "verify", "connect", "flow", "transition", "succession", "bind")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def short(i):
    return str(i).split("::")[-1]


class Evidence:
    """Source line and kind for any element id, from the parser."""

    def __init__(self, source):
        self.index = parse_sysml(source)
        self.lines = source.splitlines()

    def line_of(self, eid):
        e = self.index.elements.get(eid)
        return e.line if e else 0

    def ref(self, eid, width=110):
        e = self.index.elements.get(eid)
        if not e:
            return f"`{short(eid)}` (not an element id in the file)"
        text = self.lines[e.line - 1].strip() if 0 < e.line <= len(self.lines) else ""
        return f"`{short(eid)}` ({e.kind}, line {e.line}): `{text[:width]}`"


def words(s):
    return len((s or "").split())


def sentences(s):
    return max(1, len(re.findall(r"[.!?](\s|$)", s or "")))


def full_text(o):
    return "\n".join([o.get("answer", "")] + list(o.get("key_points") or []))


def jaccard(a, b):
    return round(len(a & b) / len(a | b), 2) if (a | b) else 1.0


def cited(o):
    ids = set(o.get("related_ids") or [])
    for c in (o.get("fact_check") or {}).get("claims", []):
        ids.update(c.get("ids") or [])
    return ids


def bullets(items, limit=None):
    items = list(items or [])[:limit]
    return "\n".join(f"- {x}" for x in items) if items else "- (none)"


def fmt(x):
    """A finding, story step or cross-check can be a string or a small dict."""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        head = x.get("severity") or x.get("kind") or x.get("status") or ""
        body = x.get("text") or x.get("finding") or x.get("message") or x.get("step") or x.get("check") or ""
        rest = {k: v for k, v in x.items() if k not in ("severity", "kind", "status", "text", "finding", "message", "step", "check")}
        return (f"{head}: " if head else "") + (body or json.dumps(x, ensure_ascii=False)) + (f" {json.dumps(rest, ensure_ascii=False)}" if body and rest else "")
    return str(x)


# ==========================================================================
# document 1: stakeholders
# ==========================================================================

def stakeholder_doc(compare_path, ev, key):
    data = load(compare_path)
    by = {(o["_role"], o.get("_level", "practitioner")): o for o in data["answers"]}
    levels = [lv for lv in LEVELS if any(k[1] == lv for k in by)] or ["practitioner"]
    multi = len(levels) > 1
    L = ["# Stakeholder comparison: SE vs ME vs PM", "",
         f"- File: milk_frother.sysml (analysis `{key}`)",
         f"- One question, identical for every cell: *{data['question']}*",
         "- What varies: the audience (persona file)" + (" and the experience level" if multi else "") + ". What does not vary: the four pillar agents, the "
         "validator and the synthesizer, which never see the audience. The audience is applied only at the Guide step, so this is "
         "the only stage where stakeholder outputs can differ.",
         "- Evidence for each statement: the source line of every cited element (from the parser), the fact-checker's evidence "
         "text for each claim, and simple word counts. The fact check is itself a model (claude-on-arc), so treat it as a signal, "
         "not ground truth.", "",
         "## Contents", "1. Emphasis by stakeholder (word counts)"]
    L += (["2. Level of expertise within each stakeholder"] if multi else [])
    L += ["3. " + ("One section per level" if multi else "Answers") + ": key points, shared and unique elements with source lines, "
          "evidence, flagged claims", "4. Appendix: full answers", ""]

    L += ["## 1. Emphasis by stakeholder", "",
          "Hits per 1,000 words" + (", over the levels combined" if multi else "") + " (answer text plus key points). Patterns are word stems, listed below the table.", "",
          "| theme | " + " | ".join(n for _, n in ROLE_ORDER) + " |", "|---|" + "---|" * len(ROLE_ORDER)]
    for theme, pat in TERMS.items():
        row = []
        for role, _ in ROLE_ORDER:
            text = " ".join(full_text(by[(role, lv)]) for lv in levels).lower()
            row.append(f"{1000 * len(re.findall(pat, text)) / max(1, words(text)):.1f}")
        L.append(f"| {theme} | " + " | ".join(row) + " |")
    L += ["", "Patterns: " + "; ".join(f"{t}: `{p}`" for t, p in TERMS.items()), ""]

    L += ["## 2. Level of expertise within each stakeholder", "",
          "| stakeholder | level | words | avg words per sentence | SysML terms per 1,000 words | assumptions listed | fact check |",
          "|---|---|---|---|---|---|---|"] if multi else []
    for role, name in (ROLE_ORDER if multi else []):
        for lv in levels:
            o = by[(role, lv)]
            t = full_text(o)
            c = (o.get("fact_check") or {}).get("counts") or {}
            judged = sum(c.get(k, 0) for k in ("supported", "contradicted", "unsupported"))
            L.append(f"| {name} | {lv} | {words(o.get('answer'))} | {words(o.get('answer')) / sentences(o.get('answer')):.1f} | "
                     f"{1000 * len(re.findall(SYSML_WORDS, t.lower())) / max(1, words(t)):.1f} | {len(o.get('assumptions') or [])} | "
                     f"{c.get('supported', 0)}/{judged} |")
    L.append("")

    for lv in levels:
        L += [f"## 3. {lv.capitalize()} level" if multi else "## 3. Answers", "", "### At a glance", "",
              "| stakeholder | words | key points | elements referenced | claims checked | flagged |", "|---|---|---|---|---|---|"]
        for role, name in ROLE_ORDER:
            o = by[(role, lv)]
            claims = (o.get("fact_check") or {}).get("claims", [])
            flagged = sum(1 for c in claims if c.get("verdict") in ("contradicted", "unsupported"))
            L.append(f"| {name} | {words(o.get('answer'))} | {len(o.get('key_points') or [])} | {len(cited(o))} | {len(claims)} | {flagged} |")
        L += ["", "### Key points side by side", ""]
        for role, name in ROLE_ORDER:
            L += [f"**{name}**", bullets(by[(role, lv)].get("key_points")), ""]

        sets = {role: cited(by[(role, lv)]) for role, _ in ROLE_ORDER}
        allthree = set.intersection(*sets.values())
        L += ["### Elements the answers refer to", "",
              "Pairwise overlap (Jaccard, 1.0 = identical sets): " + "; ".join(
                  f"{a.upper()} vs {b.upper()} = {jaccard(sets[a], sets[b])}"
                  for a, b in (("se", "mechanical"), ("se", "pm"), ("mechanical", "pm"))), "",
              f"**Referenced by all three ({len(allthree)})**", "",
              bullets((ev.ref(i) for i in sorted(allthree, key=ev.line_of)), 10), ""]
        for role, name in ROLE_ORDER:
            others = set().union(*[s for r, s in sets.items() if r != role])
            only = sorted(sets[role] - others, key=ev.line_of)
            L += [f"**Only {name} refers to ({len(only)})**", "", bullets((ev.ref(i) for i in only), 8), ""]

        L += ["### Evidence behind each answer's claims", "",
              "Supported claims (up to 5 per stakeholder) with the fact-checker's evidence, then anything flagged.", ""]
        for role, name in ROLE_ORDER:
            claims = (by[(role, lv)].get("fact_check") or {}).get("claims", [])
            ok = [c for c in claims if c.get("verdict") == "supported" and c.get("ids")][:5]
            bad = [c for c in claims if c.get("verdict") in ("contradicted", "unsupported")]
            L += [f"**{name}**", ""]
            L += [f"- supported: {c['text']}  \n  evidence: `{(c.get('evidence') or '')[:160]}`" for c in ok]
            L += [f"- **{c['verdict'].upper()}**: {c['text']}  \n  evidence: `{(c.get('evidence') or '')[:200]}`" for c in bad]
            if not bad:
                L.append("- flagged: none")
            L.append("")
        L += ["### What each says is not in the model", ""]
        for role, name in ROLE_ORDER:
            L += [f"**{name}**", bullets(by[(role, lv)].get("assumptions")), ""]
        L += ["### Suggested follow-up questions", ""]
        for role, name in ROLE_ORDER:
            L += [f"**{name}**", bullets(by[(role, lv)].get("follow_ups"), 4), ""]

    L += ["## 4. Appendix: full answers", ""]
    for role, name in ROLE_ORDER:
        for lv in levels:
            L += [f"<details><summary>{name}{' / ' + lv if multi else ''}</summary>", "", by[(role, lv)].get("answer", ""), "", "</details>", ""]
    return "\n".join(L)


# ==========================================================================
# document 2: base models
# ==========================================================================

KIND_ALIASES = {"type": "typed_by", "satisfies": "satisfy", "verifies": "verify", "connects": "connect", "flows": "flow",
                "binds": "bind", "traces to": "satisfy"}


def classify(index, pairs, anyp, src, kind, dst):
    """How well the parser backs one relation a model reported."""
    k = KIND_ALIASES.get(kind, kind)
    if (src, dst, k) in pairs or (k not in DIRECTED_KINDS and (dst, src, k) in pairs):
        return "exact"
    a, b = index.elements.get(src), index.elements.get(dst)
    if kind.startswith(("contain", "own", "part")) and b and b.parent == src:
        return "containment"
    if (src, dst) in anyp:
        return "other kind"
    return "none"


def issue_counts(sem):
    iss = sem.get("issues") or []
    return sum(1 for i in iss if i["severity"] == "major"), sum(1 for i in iss if i["severity"] != "major")


def model_doc(runs, ev):
    names = list(runs)
    L = ["# Base-model comparison: every agent's output, same file", "",
         f"- File: milk_frother.sysml. Models compared: {', '.join(names)}.",
         "- What changes: the base model for the four pillar agents and the synthesizer. What stays the same: the file, the prompts, "
         "the parser, and the validator model for each run as listed below.",
         "- Evidence: the parser's element and relation lists (source line for every id), the automatic Gate-1 report, and the validator's "
         "issues. Relations a model reports that the parser did not find are listed as *not in parser output*.", "",
         "## Runs", "",
         "| model | result key | validator | pillars validated | model calls | summed call seconds | saved |", "|---|---|---|---|---|---|---|"]
    for n, f in runs.items():
        ok = sum(1 for p in f["pillars"].values() if p["validated"])
        # the saved usage block only counts the last (often cached) rerun, so the totals come from the attempt logs
        calls = (sum(len(p["attempts"]) for p in f["pillars"].values()) + len(f["validator"]["rounds"])
                 + len(f["synthesis"]["attempts"]))
        secs = (sum(a.get("seconds", 0) for p in f["pillars"].values() for a in p["attempts"])
                + sum(r.get("seconds", 0) for r in f["validator"]["rounds"])
                + sum(a.get("seconds", 0) for a in f["synthesis"]["attempts"]))
        L.append(f"| {n} | `{f['key']}` | {f['validator']['model']} | {ok}/4 | {calls} | {secs:.0f} | {f['created']} |")
    L += ["", "Model calls = pillar attempts + validator rounds + synthesizer attempts (validator retries are not counted). "
          "Pillars ran in parallel, so wall-clock time is shorter than the summed seconds."]
    L += ["", "**Read before comparing**", "",
          "- Where the validator model equals the pillar model (claude-on-arc), it judged its own work. The README's planted-error "
          "test showed a same-model validator misses things, so that run's validation is weaker evidence than the others.",
          "- The runs were made at different times during development. The pillar prompts are the same (the result key includes the "
          "pipeline version), but the validator's wording and issue counts can differ between runs. Compare pillar outputs first.",
          "- One file, one run per model. Differences may be sampling noise as well as model effects.", ""]

    L += ["## Attempts and Gate-1 scores", "",
          "| model | pillar | attempts | final Gate-1 score | grounding | coverage | validator verdict | major / minor issues (last round only) |",
          "|---|---|---|---|---|---|---|---|"]
    for n, f in runs.items():
        for p in PILLARS:
            rec = f["pillars"][p]
            last = rec["attempts"][-1] if rec["attempts"] else {}
            mj, mn = issue_counts(rec["semantic"])
            state = "validated" if rec["validated"] else ("unchecked" if rec.get("unchecked") else "NOT validated")
            L.append(f"| {n} | {p} | {len(rec['attempts'])} | {rec['score']} | {last.get('grounding', '')} | {last.get('coverage', '')} | "
                     f"{state} ({rec['semantic']['verdict']}) | {mj} / {mn} |")
    L.append("")
    multi = [(n, p) for n, f in runs.items() for p in PILLARS if len(f["pillars"][p]["attempts"]) > 1]
    if multi:
        L += ["### Pillars that needed more than one attempt", ""]
        for n, p in multi:
            L.append(f"**{n} / {p}**")
            for a in runs[n]["pillars"][p]["attempts"]:
                inv, mis = a.get("invented") or [], a.get("missing") or []
                L.append(f"- attempt {a['attempt']} ({a['reason']}): score {a['score']}, passed {a['passed']}"
                         + (f"; invented ids: {', '.join(short(i) for i in inv[:6])}" if inv else "")
                         + (f"; missing: {', '.join(short(i) for i in mis[:6])}" if mis else "")
                         + (f"; error: {a['error'][:120]}" if a.get("error") else ""))
            L.append("")

    pairs = relation_pairs(ev.index)
    anyp = {(a, b) for a, b, _ in pairs} | {(b, a) for a, b, _ in pairs}
    for p in PILLARS:
        L += [f"## Agent: {p.capitalize()}", ""]
        outs = {n: f["pillars"][p]["output"] for n, f in runs.items()}
        L += ["| model | elements explained | relations | findings | summary words |", "|---|---|---|---|---|"]
        L += [f"| {n} | {len(o['elements'])} | {len(o['relations'])} | {len(o['findings'])} | {words(o['summary'])} |" for n, o in outs.items()]
        L += ["", "### Summaries", ""]
        for n, o in outs.items():
            L += [f"**{n}**", "", o["summary"] or "(empty)", ""]

        idsets = {n: {e["id"] for e in o["elements"]} for n, o in outs.items()}
        common = set.intersection(*idsets.values())
        solo = {n: sorted(idsets[n] - set().union(*[s for m, s in idsets.items() if m != n]), key=ev.line_of) for n in outs}
        L += ["### Coverage", "",
              f"Explained by all models: {len(common)}. " + "; ".join(f"only {n}: {len(solo[n])}" for n in outs), ""]
        for n in outs:
            if solo[n]:
                L += [f"**Only {n} explains**", "", bullets((ev.ref(i) for i in solo[n]), 8), ""]

        shared = sorted(common, key=ev.line_of)
        pick = list(dict.fromkeys(shared[round(k * (len(shared) - 1) / 4)] for k in range(5))) if len(shared) >= 5 else shared
        if pick:
            L += ["### The same element explained by each model", "",
                  "Five elements all models cover, spread across the file. Check each explanation against the source line.", ""]
            for i in pick:
                L += [f"**{ev.ref(i)}**", ""]
                for n, o in outs.items():
                    L.append(f"- {n}: " + next((e.get("explanation", "") for e in o["elements"] if e["id"] == i), ""))
                L.append("")

        rels = {n: {(r.get("src"), (r.get("kind") or "").lower(), r.get("dst")) for r in o["relations"]} for n, o in outs.items()}
        L += ["### Relations", "",
              "Each relation a model reports is checked against the parser's relations: **exact** (same kind and ends), **containment** "
              "(the source owns the target), **other kind** (the parser links the same two ids with a different relation kind), or "
              "**no parser relation** (nothing links them; check the source line, because a model may describe a link between a part "
              "and its definition or a package-level summary).", "",
              "| model | reported | exact | containment | other kind | no parser relation |", "|---|---|---|---|---|---|"]
        detail = []
        for n, rs in rels.items():
            cls = {"exact": [], "containment": [], "other kind": [], "none": []}
            for r in sorted(rs, key=str):
                cls[classify(ev.index, pairs, anyp, *r)].append(r)
            L.append(f"| {n} | {len(rs)} | {len(cls['exact'])} | {len(cls['containment'])} | {len(cls['other kind'])} | {len(cls['none'])} |")
            for lab in ("none", "other kind"):
                if cls[lab]:
                    detail.append(f"- {n}, {lab}: " + "; ".join(f"{short(a)} -{k}-> {short(b)}" for a, k, b in cls[lab][:8]))
        L += ["", *detail, "", f"Identical relations in every model (same ids and kind): {len(set.intersection(*rels.values()))}; "
              f"reported by at least one: {len(set.union(*rels.values()))}. Models name kinds differently, so the identical count is a floor.", ""]

        L += ["### Findings", ""]
        for n, o in outs.items():
            L += [f"**{n}**", bullets(fmt(x) for x in o["findings"]), ""]
        L += ["### Pillar-specific details (raw, truncated)", ""]
        for n, o in outs.items():
            L += [f"<details><summary>{n}</summary>", "", "```json", json.dumps(o["details"], indent=1, ensure_ascii=False)[:2500], "```", "", "</details>", ""]

        L += ["### What the validator said", ""]
        for n, f in runs.items():
            sem = f["pillars"][p]["semantic"]
            L.append(f"**{n}** (validator {f['validator']['model']}): final verdict {sem['verdict']}")
            for h in sem.get("history", []):
                for i in h["issues"]:
                    tag = " (overruled by the parser)" if i.get("overruled") else ""
                    L.append(f"- round {h['round']}, {i['severity']}{tag}: {i['claim']} - {i.get('problem', '')[:200]}")
            if not sem.get("history"):
                L.append("- no verdict recorded")
            L.append("")

    L += ["## Agent: Synthesizer", ""]
    for n, f in runs.items():
        s, o = f["synthesis"], f["synthesis"]["output"]
        L += [f"### {n}", "", f"validated {s['validated']}, score {s['score']}, attempts {len(s['attempts'])}", "",
              f"**System of interest:** {fmt(o.get('soi', ''))}", "", f"**Overview:** {fmt(o.get('overview', ''))}", "",
              "**Operational story**", bullets(fmt(x) for x in (o.get("operational_story") or [])), "",
              "**Cross-checks**", bullets(fmt(x) for x in (o.get("cross_checks") or [])), "",
              f"Glossary terms: {len(o.get('glossary') or [])}; learning path steps: {len(o.get('learning_path') or [])}; "
              f"key elements: {len(o.get('key_elements') or [])}", ""]
    L += ["## Questions to ask while reading", "",
          "- Does any model add a number, link or behavior that the source line does not show?",
          "- Which model covers more elements, and are the extra ones useful or filler?",
          "- Do the explanations differ in meaning or only in wording?",
          "- Where the validator disagreed, who was right when you check the source line?", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stakeholders", required=True)
    ap.add_argument("--models", nargs="+", required=True, help="name=resultkey, e.g. gpt-oss-120b=cc9a257ee79fa4a3")
    ap.add_argument("--stakeholder-key", help="result key the stakeholder answers came from (default: first model)")
    a = ap.parse_args()
    runs = {}
    for spec in a.models:
        name, key = spec.split("=", 1)
        runs[name] = load(os.path.join("results_sysml", key, "final.json"))
    sources = {f["source"] for f in runs.values()}
    assert len(sources) == 1, "the runs analyzed different files"
    ev = Evidence(next(iter(sources)))
    skey = a.stakeholder_key or next(iter(runs.values()))["key"]
    os.makedirs(OUT, exist_ok=True)
    p1 = os.path.join(OUT, "1_stakeholder_comparison_milk_frother.md")
    p2 = os.path.join(OUT, "2_base_model_comparison_milk_frother.md")
    with open(p1, "w", encoding="utf-8") as f:
        f.write(stakeholder_doc(a.stakeholders, ev, skey))
    with open(p2, "w", encoding="utf-8") as f:
        f.write(model_doc(runs, ev))
    print("wrote", p1, f"({os.path.getsize(p1) // 1024} KB)")
    print("wrote", p2, f"({os.path.getsize(p2) // 1024} KB)")


if __name__ == "__main__":
    main()
