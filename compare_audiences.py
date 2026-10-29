"""Ask the running SysML Lens server the same question as every audience x level, and save one comparison file.

3 audiences (mechanical, pm, se) x 3 levels (novice, practitioner, expert) = 9 answers, each fact-checked.
Cost: 9 answers + 9 claim checks = 18 model calls (plus the analysis itself if the file is new).

    python compare_audiences.py                                   # milk frother, default question
    python compare_audiences.py --file delivery_drone.sysml
    python compare_audiences.py --question "What should I check before a design review?"
    python compare_audiences.py --server http://localhost:8090

Writes results_sysml/compare/<file>-<timestamp>.md and .json
"""
import argparse
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROLES = ["mechanical", "pm", "se"]
LEVELS = ["novice", "practitioner", "expert"]
QUESTION = "What is this system, how does it work, and what should I pay attention to in this model?"


def call(url, payload=None, timeout=300):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def analyze(server, example):
    """Start (or reuse) the analysis of an example file and wait for its key."""
    boundary = "----sysmllens"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"example\"\r\n\r\n{example}\r\n--{boundary}--\r\n").encode()
    req = urllib.request.Request(f"{server}/api/analyze", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    job = json.loads(urllib.request.urlopen(req, timeout=60).read())["job_id"]
    key = None
    with urllib.request.urlopen(f"{server}/api/jobs/{job}/events", timeout=1200) as r:
        ev = None
        for raw in r:
            line = raw.decode().strip()
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:") and ev in ("done", "error"):
                data = json.loads(line[5:])
                if ev == "error":
                    raise SystemExit(f"analysis failed: {data.get('message')}")
                key = data["key"]
                break
    return key


def ask(server, key, role, level, question):
    t0 = time.time()
    out = call(f"{server}/api/explain", {"key": key, "role": role, "level": level, "question": question})
    out["_role"], out["_level"], out["_seconds"] = role, level, round(time.time() - t0, 1)
    return out


def words(s):
    return len((s or "").split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:8090")
    ap.add_argument("--file", default="milk_frother.sysml", help="an example name served by the app")
    ap.add_argument("--question", default=QUESTION)
    a = ap.parse_args()

    print(f"analyzing {a.file} (reused if already saved) ...", flush=True)
    key = analyze(a.server, a.file)
    final = call(f"{a.server}/api/results/{key}")
    ok = sum(1 for p in final["pillars"].values() if p["validated"])
    print(f"analysis {key}: {ok}/4 pillars validated; asking 9 questions ...", flush=True)

    combos = [(r, l) for r in ROLES for l in LEVELS]
    with ThreadPoolExecutor(max_workers=3) as pool:
        answers = list(pool.map(lambda rl: ask(a.server, key, rl[0], rl[1], a.question), combos))

    rows = ["| audience | level | words | key points | assumptions | follow-ups | ids to look at | fact check | seconds |",
            "|---|---|---|---|---|---|---|---|---|"]
    for o in answers:
        fc = o.get("fact_check") or {}
        c = fc.get("counts") or {}
        fs = f"{c.get('supported', 0)}/{sum(c.get(k, 0) for k in ('supported', 'contradicted', 'unsupported'))}" if c else "n/a"
        rows.append(f"| {o['_role']} | {o['_level']} | {words(o.get('answer'))} | {len(o.get('key_points') or [])} | "
                    f"{len(o.get('assumptions') or [])} | {len(o.get('follow_ups') or [])} | "
                    f"{len(o.get('related_ids') or [])} | {fs} | {o['_seconds']} |")

    md = [f"# Audience x level comparison: {a.file}", "",
          f"- Question (identical for all nine): *{a.question}*",
          f"- Analysis key {key}; pillars validated {ok}/4; pillar model {final['model']}; validator {final['validator']['model']}",
          "", "## At a glance", "", *rows, ""]
    for o in answers:
        md += [f"## {o['_role']} / {o['_level']}", "", o.get("answer", "(no answer)"), ""]
        if o.get("key_points"):
            md += ["**Key points**", *[f"- {k}" for k in o["key_points"]], ""]
        if o.get("assumptions"):
            md += ["**Not in the model / assumed**", *[f"- {k}" for k in o["assumptions"]], ""]
        if o.get("follow_ups"):
            md += ["**Suggested follow-ups**", *[f"- {k}" for k in o["follow_ups"]], ""]
        bad = [c for c in (o.get("fact_check") or {}).get("claims", []) if c.get("verdict") in ("contradicted", "unsupported")]
        if bad:
            md += ["**Flagged claims**", *[f"- ({c['verdict']}) {c.get('text', '')}" for c in bad], ""]
    out_dir = os.path.join("results_sysml", "compare")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, f"{os.path.splitext(a.file)[0]}-{time.strftime('%Y%m%d-%H%M%S')}")
    with open(stem + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    with open(stem + ".json", "w", encoding="utf-8") as f:
        json.dump({"question": a.question, "key": key, "answers": answers}, f, indent=1)
    print("\n".join(rows))
    print(f"\nsaved {stem}.md")


if __name__ == "__main__":
    main()
