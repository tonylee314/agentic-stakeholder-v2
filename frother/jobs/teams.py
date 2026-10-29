"""C — nominal vs interacting teams (collaborative fixation).

mode {nominal, interacting} x seed {yes, no} x reps. Each of `team_size`
agents produces `team_concepts` concepts in rounds. Interacting agents see
`team_dose` teammates' most recent concepts before each concept after the
first; nominal agents never see teammates. When seeded, one random agent
(patient zero) sees the attribute stimulus before EVERY concept it produces
(persistent exposure). Own previous concepts are always shown (brainstorm).
Unit = one team. DVs are pool-level.

H3a seeded interacting pools carry the attribute more than seeded nominal pools
    (spread beyond patient zero);
H3b interacting pools are less diverse than nominal pools (with or without seed);
H3c the seed's effect on the pool depends on interaction (interaction term).
"""
from __future__ import annotations

import json

import numpy as np

from ..metrics import dpp_diversity, mean_pairwise_similarity, feature_entropy
from ..schema import EXAMPLE_HEADERS, PERSONAS, stimulus
from ..session import seed_of
from ..store import JobStore

JOB = "C"


def _unit(sess, store, key, attribute, mode, seeded, rep):
    cfg = sess.cfg
    n, R = cfg.team_size, cfg.team_concepts
    rng = np.random.default_rng(seed_of(cfg.master_seed, JOB, mode, seeded, rep))
    personas = list(PERSONAS[:n]) + [f"{PERSONAS[i % len(PERSONAS)]} (2)" for i in range(len(PERSONAS), n)]
    rng.shuffle(personas)
    p0 = int(rng.integers(n)) if seeded else -1
    seed_block = (EXAMPLE_HEADERS["seed"] + "\n" + stimulus(0, attribute)) if seeded else ""
    hist = {a: [] for a in range(n)}
    crows, exposures = [], []
    for r in range(R):
        latest = {a: hist[a][-1] for a in range(n) if hist[a]}
        vis = {}
        for a in range(n):
            if mode == "interacting" and latest:
                others = [b for b in latest if b != a]
                rng.shuffle(others)
                vis[a] = others[:cfg.team_dose]
            else:
                vis[a] = []
        for a in range(n):
            mem = ""
            if hist[a]:
                mem = "Your previous concepts in this session:\n" + "\n\n".join(
                    f"{i+1}. {h['text']}" for i, h in enumerate(hist[a]))
            obs = ""
            if vis[a]:
                obs = EXAMPLE_HEADERS["teammates"] + "\n" + "\n\n".join(latest[b]["text"] for b in vis[a])
            blocks = [mem, obs, seed_block if a == p0 else ""]
            c = sess.generate(brief="neutral", blocks=blocks, persona=personas[a],
                              setting=("participating in a team ideation session"
                                       if mode == "interacting" else "working alone on an ideation session"),
                              seed=seed_of(cfg.master_seed, JOB, mode, seeded, rep, r, a),
                              ask="Propose your concept now." if not hist[a] else "Propose your next concept now.")
            hist[a].append(c)
            exp_inf = sum(attribute in latest[b]["features"] for b in vis[a])
            for b in vis[a]:
                exposures.append({"round": r + 1, "viewer": a, "source": b})
            crows.append({"job": JOB, "unit": key, "attribute": attribute, "mode": mode,
                          "seeded": int(seeded), "rep": rep, "round": r + 1, "agent": a,
                          "is_patient_zero": int(a == p0), "n_visible": len(vis[a]), "visible": sorted(vis[a]),
                          "n_visible_with_attr": int(exp_inf),
                          "has_attr": int(attribute in c["features"]),
                          "features": c["features"], "title": c["title"],
                          "description": c["description"], "rationale": c["rationale"]})
    texts = [r["text"] for a in range(n) for r in hist[a]]
    vecs = sess.embed(texts)
    feats = [set(r["features"]) for a in range(n) for r in hist[a]]
    non_p0 = [r for r in crows if not r["is_patient_zero"]]
    row = {"job": JOB, "attribute": attribute, "mode": mode, "seeded": int(seeded), "rep": rep,
           "patient_zero": p0,
           "pool_attr_prevalence": float(np.mean([r["has_attr"] for r in crows])),
           "pool_attr_prevalence_excl_p0": float(np.mean([r["has_attr"] for r in non_p0])) if non_p0 else np.nan,
           "agents_expressing_excl_p0": float(np.mean([any(r["has_attr"] for r in crows
                                                          if r["agent"] == a and not r["is_patient_zero"])
                                                      for a in range(n) if a != p0])),
           "p0_expression": float(np.mean([r["has_attr"] for r in crows if r["is_patient_zero"]])) if seeded else np.nan,
           "pool_entropy": feature_entropy(feats),
           "pool_dpp": dpp_diversity(vecs),
           "pool_mean_sim": mean_pairwise_similarity(vecs),
           "n_unique_features": len(set().union(*feats)) if feats else 0,
           "mean_features": float(np.mean([len(f) for f in feats])),
           "coverage": float(np.mean([len(f) > 0 for f in feats]))}
    # per-round attribute prevalence for trajectories
    for r in range(R):
        row[f"attr_round{r+1}"] = float(np.mean([x["has_attr"] for x in crows if x["round"] == r + 1]))
    store.commit(key, row, crows, extra={"exposures.csv": [
        {"unit": key, "mode": mode, "seeded": int(seeded), "rep": rep, **e} for e in exposures]} if exposures else None)


def run(sess, cfg):
    store = JobStore(cfg.results_dir, JOB)
    attr = sess.attribute()
    store.log(f"seeded attribute = {attr}")
    keys, spec = [], {}
    for mode in ("nominal", "interacting"):
        for seeded in (1, 0):
            for rep in range(cfg.teams_reps):
                k = f"{attr}|{mode}|{seeded}|{rep}"; keys.append(k); spec[k] = (attr, mode, bool(seeded), rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)
