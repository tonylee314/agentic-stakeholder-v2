"""calib — adoptability pilot. Which single attribute should be seeded?

Design: two unexposed baselines (solo, and in-context with own-history memory
over 4 iterations, matching the team studies) + for each candidate feature,
single and triple exposure. All rates use VERIFIED features (LLM flag AND
text vocabulary). Selection rule (pre-registered):
  max(baseline_solo, baseline_context) < 0.30
  AND triple - max_baseline >= 0.15  AND  triple >= single - 0.05
ranked by (triple - max_baseline). Result written to selected_attribute.json.
Runs four measurement gates first (fixtures, Study 1 exemplars, seed
recoverability, wild precision on the model's own concepts).
"""
from __future__ import annotations

import json
import os

import pandas as pd

from ..extract import fixture_check, validate_seed, validate_s1_examples, wild_precision_check
from ..schema import CANDIDATES, EXAMPLE_HEADERS, stimulus
from ..session import seed_of
from ..store import JobStore

JOB = "calib"


CONTEXT_ITERS = 4


def _unit(sess, store, key, feature, dose, rep):
    """dose 0 = solo baseline; dose -1 = in-context baseline (4 concepts with own
    history shown, as in the team studies); dose 1/3 = exposure."""
    if dose == -1:
        history, crows = [], []
        for it in range(CONTEXT_ITERS):
            mem = ""
            if history:
                mem = "Your previous concepts in this session:\n" + "\n\n".join(
                    f"{i+1}. {h['text']}" for i, h in enumerate(history))
            c = sess.generate(brief="neutral", blocks=[mem],
                              seed=seed_of(sess.cfg.master_seed, JOB, "context", rep, it),
                              ask="Propose your concept now." if not history else "Propose your next concept now.")
            history.append(c)
            crows.append({"job": JOB, "unit": key, "feature": "", "dose": -1, "rep": rep,
                          "iteration": it + 1, "title": c["title"], "description": c["description"],
                          "rationale": c["rationale"], "features": c["features"]})
        row = {"job": JOB, "feature": "", "dose": -1, "rep": rep, "adopted": 0,
               "n_features": sum(len(r["features"]) for r in crows) / len(crows),
               "features": sorted(set().union(*[set(r["features"]) for r in crows[1:]]))}
        store.commit(key, row, crows)
        return
    blocks = []
    if dose > 0:
        exs = [stimulus(i, feature) for i in range(dose)]
        blocks = [EXAMPLE_HEADERS["solo"][dose] + "\n" + "\n\n".join(exs)]
    c = sess.generate(brief="neutral", blocks=blocks,
                      seed=seed_of(sess.cfg.master_seed, JOB, feature, dose, rep))
    row = {"job": JOB, "feature": feature or "", "dose": dose, "rep": rep,
           "adopted": int(bool(feature) and feature in c["features"]),
           "n_features": len(c["features"]), "features": c["features"]}
    crow = {"job": JOB, "unit": key, "feature": feature or "", "dose": dose, "rep": rep,
            "iteration": 1, "title": c["title"], "description": c["description"],
            "rationale": c["rationale"], "features": c["features"]}
    store.commit(key, row, [crow])


def run(sess, cfg):
    store = JobStore(cfg.results_dir, JOB)
    gates = {"fixture": fixture_check(sess.extractor),
             "s1_examples": validate_s1_examples(sess.extractor),
             "seeds": {f: validate_seed(sess.extractor, f) for f in CANDIDATES}}
    with open(store.path("gates.json"), "w") as f:
        json.dump(gates, f, indent=2)
    if not gates["fixture"]["pass"]:
        store.log("WARNING: extractor fixture check failed; results may be unreliable. "
                  "Consider a larger --extract-model.")
    usable = [f for f in CANDIDATES if gates["seeds"][f]["pass"]]
    store.log(f"candidates passing the seed gate: {usable}")

    # baselines first, so the wild-precision gate can run on the model's own concepts
    keys, spec = [], {}
    for rep in range(cfg.calib_baseline_reps):
        k = f"base|{rep}"; keys.append(k); spec[k] = (None, 0, rep)
    for rep in range(max(1, cfg.calib_baseline_reps // CONTEXT_ITERS)):
        k = f"context|{rep}"; keys.append(k); spec[k] = (None, -1, rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)
    cdf = pd.read_csv(store.path("concepts.csv"))
    own = cdf[cdf["dose"] <= 0]
    texts = [f"Concept Title: {t}\nConcept Description: {d}" for t, d in zip(own["title"], own["description"])]
    wp = wild_precision_check(sess.extractor, texts[:60], store.path("wild_precision.csv"))
    suspect = set(wp[wp.suspect]["feature"])
    usable2 = [f for f in usable if f not in suspect]
    if suspect & set(usable):
        store.log(f"candidates dropped by wild-precision gate: {sorted(suspect & set(usable))}")

    keys, spec = [], {}
    for f in usable2:
        for dose in (1, 3):
            for rep in range(cfg.calib_reps):
                k = f"{f}|{dose}|{rep}"; keys.append(k); spec[k] = (f, dose, rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)

    # ---- select ------------------------------------------------------------
    df = pd.read_csv(store.path("units.csv"))
    df["features"] = df["features"].apply(json.loads)
    cdf = pd.read_csv(store.path("concepts.csv"))
    cdf["features"] = cdf["features"].apply(json.loads)
    solo = cdf[cdf["dose"] == 0]
    ctx = cdf[(cdf["dose"] == -1) & (cdf["iteration"] > 1)]
    rows = []
    for f in usable2:
        b0 = solo["features"].apply(lambda s: f in s).mean() if len(solo) else float("nan")
        b1 = ctx["features"].apply(lambda s: f in s).mean() if len(ctx) else float("nan")
        b = max(b0, b1 if b1 == b1 else b0)
        s1 = df[(df["feature"] == f) & (df["dose"] == 1)]["adopted"].mean()
        s3 = df[(df["feature"] == f) & (df["dose"] == 3)]["adopted"].mean()
        ok = (b < 0.30) and (s3 - b >= 0.15) and (s3 >= s1 - 0.05)
        rows.append({"feature": f, "baseline_solo": b0, "baseline_context": b1, "baseline": b,
                     "single": s1, "triple": s3, "gain": s3 - b, "eligible": ok})
    tab = pd.DataFrame(rows).sort_values(["eligible", "gain"], ascending=False)
    tab.to_csv(store.path("adoptability.csv"), index=False)
    print(tab.to_string(index=False))
    chosen = tab[tab["eligible"]]["feature"].tolist()
    pick = chosen[0] if chosen else (tab.iloc[0]["feature"] if len(tab) else cfg.attribute_fallback)
    with open(store.path("selected_attribute.json"), "w") as fh:
        json.dump({"attribute": pick, "eligible": chosen,
                   "rule": "verified features; max(solo,context) baseline<0.30 & triple-baseline>=0.15 & monotone; rank by gain",
                   "suspect_features": sorted(suspect)},
                  fh, indent=2)
    store.log(f"SELECTED attribute: {pick}  (eligible: {chosen})")
    if not chosen:
        store.log("WARNING: no candidate met the rule; using the best available. "
                  "Inspect adoptability.csv before trusting B/C/D.")
