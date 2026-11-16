"""Draw ONE quiz of 10 questions per role (the same questions are asked before and after the tool). No model call.

Unlike make_quiz_sets.py, this checks that no question gives away another one: two questions conflict when they quote
the same element, or when one question's correct answer is an element the other question quotes. Run from this folder:

    python make_final_quiz.py --seed 20261115 --out study_sets
Writes study_sets/final_quiz.json (with the key) and study_sets/GOOGLE_FORMS_QUIZ.md (questions, options, correct answer marked).
"""
import argparse, hashlib, json, os, random, re, sys
from collections import defaultdict

sys.path.insert(0, os.getcwd())
from sysml_agents import evalset                      # noqa: E402
from sysml_agents.parser import parse_sysml           # noqa: E402

TARGETS = {   # kind -> how many questions, per role; "req_value" = value questions about requirement limits
    "mechanical": {"connected": 2, "port_of": 2, "contains": 1, "crosses": 1, "unconnected": 1, "value": 2, "abstain": 1},
    "pm": {"req_status": 2, "req_count": 2, "satisfy": 1, "verify": 1, "req_of": 1, "abstain": 1, "req_value": 2},
    "se": {"satisfy": 1, "verify": 1, "trigger": 1, "next_states": 1, "after": 1, "connected": 1, "type_of": 1,
           "contains": 1, "crosses": 1, "port_of": 1},
}
NAMES = {"mechanical": "Mechanical Engineer", "pm": "Project Manager", "se": "Systems Engineer"}
IGNORE = {"MilkFrother"}                               # the system of interest is named in many stems; it is not a fact


def tail(s):
    return re.split(r"\.|::", s.strip())[-1]


def stem_ids(q):
    return {tail(x) for x in re.findall(r"'([^']+)'", q["question"])} - IGNORE


def answer_ids(q):
    lab = next(o["label"] for o in q["options"] if o["key"] == q["correct_key"])
    return {tail(p) for p in lab.split(",")} - IGNORE


REQ_KINDS = {"satisfy", "verify", "req_status", "req_of"}   # all four are about the same requirement facts


def conflict(a, b):
    """True when one question gives away, or repeats, a fact another question asks for."""
    sa, sb = stem_ids(a), stem_ids(b)
    if answer_ids(a) & sb or answer_ids(b) & sa:     # an answer is quoted in the other stem
        return True
    if a["kind"] in REQ_KINDS and b["kind"] in REQ_KINDS and sa & sb:   # same requirement asked twice
        return True
    return bool(sa) and sa == sb                      # the same element asked about twice


ap = argparse.ArgumentParser()
ap.add_argument("--model", default="examples/milk_frother.sysml")
ap.add_argument("--seed", required=True)
ap.add_argument("--out", default="study_sets")
a = ap.parse_args()

src = open(a.model, encoding="utf-8").read()
idx = parse_sysml(src)
items = evalset.build_items(idx)
pool = defaultdict(list)
for it in sorted(items, key=lambda i: i.id):
    q = evalset.quiz_item(idx, items, it.id)
    if q and len(q["options"]) == 4:                  # a two-option item has a 50% chance level
        entry = {"id": it.id, "kind": it.kind, "question": q["question"], "options": q["options"],
                 "correct_key": q["correct_key"], "gold_empty": not it.gold}
        if it.kind == "value" and it.category == "requirements":
            pool["req_value"].append(entry)
        else:
            pool[it.kind].append(entry)

rng = random.Random(a.seed)
final, report = {}, {}
for role, want in TARGETS.items():
    best = None
    for attempt in range(4000):
        chosen, ok = [], True
        for kind, n in rng.sample(list(want.items()), len(want)):
            cands = pool[kind][:]
            rng.shuffle(cands)
            got = 0
            for c in cands:
                if got < n and all(not conflict(c, o) for o in chosen):
                    chosen.append(c); got += 1
            if got < n:
                ok = False
        sn = [c for c in chosen if c["kind"] in ("satisfy", "verify")]
        if role == "pm" and sn and sum(c["gold_empty"] for c in sn) != 1:
            ok = False                                 # not all "nothing" answers: that would be guessable
        if best is None or len(chosen) > len(best):
            best = chosen
        if ok:
            best = chosen
            break
    need = sum(want.values())
    for kind in rng.sample(list(want), len(want)):    # top up with one more of a role kind if a target could not be met
        for c in pool[kind]:
            if len(best) < need and c not in best and all(not conflict(c, o) for o in best):
                best = best + [c]
    ok = len(best) == need
    final[role] = rng.sample(best, len(best))
    report[role] = {"questions": len(best), "complete": ok, "attempts": attempt + 1}
    print(role, report[role])

meta = {"seed": a.seed, "model_sha256": hashlib.sha256(src.encode()).hexdigest(),
        "evalset_sha256": hashlib.sha256(open(evalset.__file__, "rb").read()).hexdigest(), "targets": TARGETS,
        "report": report}
os.makedirs(a.out, exist_ok=True)
json.dump({"meta": meta, "quiz": final}, open(os.path.join(a.out, "final_quiz.json"), "w", encoding="utf-8"), indent=1)

out = ["# Final quiz for Google Forms: questions and correct answers\n",
       "Private study file: it contains the answer keys. Do not share it with participants.",
       f"One quiz of 10 per role, asked before and after the tool (same questions, shuffle question and option order the second time). Seed {a.seed}.",
       "In Google Forms: add each question as Multiple choice, enter the options as shown, then mark the CORRECT option under Answer key.\n"]
for role in TARGETS:
    out.append(f"\n## {NAMES[role]} ({len(final[role])} questions)\n")
    for i, q in enumerate(final[role], 1):
        out.append(f"**{i}. {q['question']}**")
        for o in q["options"]:
            out.append(f"- ({o['key']}) {o['label']}" + ("  <- CORRECT" if o["key"] == q["correct_key"] else ""))
        out.append(f"_kind: {q['kind']}_\n")
open(os.path.join(a.out, "GOOGLE_FORMS_QUIZ.md"), "w", encoding="utf-8").write("\n".join(out))
