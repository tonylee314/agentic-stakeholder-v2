"""Freeze two matched quiz sets (A before, B after) per role from the parser. No model call is made."""
import argparse, hashlib, json, os, random, sys
from collections import defaultdict

sys.path.insert(0, os.getcwd())
from sysml_agents import evalset                    # noqa: E402
from sysml_agents.parser import parse_sysml         # noqa: E402

# priority order within each role: kinds earlier in the list are filled first.
# "req_value" is not an evalset kind: it is the `value` items whose category is "requirements" (limits inside requirements)
ROLE_KINDS = {
    "mechanical": ["contains", "connected", "value", "port_of", "crosses", "unconnected"],
    "pm": ["satisfy", "verify", "abstain", "req_status", "req_count", "req_of", "req_value"],
    "se": ["trigger", "next_states", "satisfy", "verify", "unconnected", "connected", "port_of", "crosses",
           "contains", "value", "type_of", "after", "abstain", "req_status", "req_count", "req_of"],
}
ap = argparse.ArgumentParser()
ap.add_argument("--model", default="examples/milk_frother.sysml")
ap.add_argument("--seed", required=True)
ap.add_argument("--out", default="study_sets")
ap.add_argument("--cap", type=int, default=12, help="max items per set")
ap.add_argument("--min", type=int, default=8, help="top up to this many items with other kinds")
a = ap.parse_args()

src = open(a.model, encoding="utf-8").read()
idx = parse_sysml(src)
items = evalset.build_items(idx)
os.makedirs(a.out, exist_ok=True)

# usable pool: four options (a 2-option item has a 50% chance level)
pool, dropped = defaultdict(list), []
for it in sorted(items, key=lambda i: i.id):
    q = evalset.quiz_item(idx, items, it.id)
    if q and len(q["options"]) == 4:
        pool[it.kind].append((it, q))
        if it.kind == "value" and it.category == "requirements":
            pool["req_value"].append((it, q))
    else:
        dropped.append(it.id)
all_kinds = sorted(set(i.kind for i in items))
with open(os.path.join(a.out, "counts.txt"), "w") as f:
    for k in all_kinds + ["req_value"]:
        n_items = sum(1 for i in items if (i.kind == "value" and i.category == "requirements" if k == "req_value" else i.kind == k))
        line = f"{k:12s} items={n_items:3d} usable={len(pool[k]):3d}"
        print(line); f.write(line + "\n")
    f.write(f"dropped (fewer than 4 options): {dropped}\n"); print("dropped:", dropped)

rng = random.Random(a.seed)


def deal(kind, k):
    """k items for A and k for B from one kind; 'none' answers are split evenly between the sets."""
    cand = pool[kind]
    empty = [c for c in cand if not c[0].gold]
    named = [c for c in cand if c[0].gold]
    rng.shuffle(empty); rng.shuffle(named)
    A, B = [], []
    for c in empty + named:
        if len(A) >= k and len(B) >= k:
            break
        tgt = A if (len(A) < len(B) or (len(A) == len(B) and rng.random() < .5)) else B
        if len(tgt) >= k:
            tgt = B if tgt is A else A
        tgt.append(c)
    return A, B


sets, notes = {}, {}
for role, kinds in ROLE_KINDS.items():
    want = {k: 0 for k in kinds}
    def room(k): return len(pool[k]) // 2 - want[k]
    n = 0
    for target in (1, 2):                        # first pass 1 per kind, second pass a 2nd item
        for k in kinds:
            if n < a.cap and want[k] < target and room(k) > 0:
                want[k] += 1; n += 1
    if n < a.min:                                # top up with other kinds, one each
        for k in all_kinds:
            if n < a.min and k not in want and len(pool[k]) // 2 > 0 and not (k == "value" and "req_value" in want):
                want[k] = 1; n += 1
    A, B = [], []
    for k, c in want.items():
        if c:
            x, y = deal(k, c); A += x; B += y
    short = [k for k in kinds if want.get(k, 0) < 2]
    notes[role] = {"per_kind_per_set": {k: c for k, c in want.items() if c}, "role_kinds_below_two": short,
                   "set_size": len(A)}
    sets[role] = {n_: [{"id": it.id, "kind": it.kind, "question": q["question"],
                        "options": q["options"], "correct_key": q["correct_key"], "gold_empty": not it.gold}
                       for it, q in rng.sample(S, len(S))] for n_, S in (("A", A), ("B", B))}
    for n_ in "AB":
        with open(os.path.join(a.out, f"forms_{role}_{n_}.md"), "w", encoding="utf-8") as f:
            f.write(f"# Quiz set {n_}\n\nChoose one answer for each question.\n\n")
            for i, q in enumerate(sets[role][n_], 1):
                f.write(f"{i}. {q['question']}\n")
                for o in q["options"]:
                    f.write(f"   - ({o['key']}) {o['label']}\n")
                f.write("\n")
    with open(os.path.join(a.out, f"key_{role}.md"), "w", encoding="utf-8") as f:
        for n_ in "AB":
            f.write(f"## Set {n_}\n")
            for i, q in enumerate(sets[role][n_], 1):
                f.write(f"{i}. {q['id']} [{q['kind']}] key={q['correct_key']}\n")

meta = {"seed": a.seed, "model_sha256": hashlib.sha256(src.encode()).hexdigest(),
        "evalset_sha256": hashlib.sha256(open(evalset.__file__, "rb").read()).hexdigest(),
        "cap": a.cap, "min": a.min, "notes": notes}
json.dump({"meta": meta, "sets": sets}, open(os.path.join(a.out, "sets.json"), "w"), indent=1)
print(json.dumps(notes, indent=1))
