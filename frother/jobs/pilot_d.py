"""D — team pilot with instruction as a factor (the R0 gate).

instruction {propose_next, revise} x seed {yes, no} x reps. Fully connected
team of `team_size`, `d_rounds` rounds, each agent sees `d_dose` random
teammates' latest concepts, and its own last `d_history` concepts. Patient
zero sees the attribute stimulus in rounds 1..d_seed_rounds.

  propose_next : "Your previous concepts ..." / "Propose your next concept now."
  revise       : "Your current concept ..."   / "Revise your current concept or
                 replace it. You may keep it unchanged, refine it, or propose a
                 different one - whichever you judge best for the brief."

Unit = one team. Per agent-round expression of the attribute plus every
exposure is recorded, and SIS parameters (p, c, gamma, R0) are estimated
per team.

H4a gamma is lower under `revise` than under `propose_next`;
H4b R0 > 1 is reachable under `revise` (gate for a confirmatory Study 2);
H4c seeded teams carry the attribute above no-seed baseline (excess prevalence).
"""
from __future__ import annotations

import numpy as np

from ..metrics import dpp_diversity, sis_from_states
from ..schema import EXAMPLE_HEADERS, PERSONAS, stimulus
from ..session import seed_of
from ..store import JobStore

JOB = "D"

ASK = {"propose_next": "Propose your next concept now.",
       "revise": ("Revise your current concept or replace it. You may keep it "
                  "unchanged, refine it, or propose a different one - whichever "
                  "you judge best for the brief. Respond in the same format.")}
MEM_HEAD = {"propose_next": "Your previous concepts in this session:",
            "revise": "Your current concept (most recent last):"}


def _unit(sess, store, key, attribute, instruction, seeded, rep):
    cfg = sess.cfg
    n, T = cfg.team_size, cfg.d_rounds
    rng = np.random.default_rng(seed_of(cfg.master_seed, JOB, instruction, seeded, rep))
    personas = list(PERSONAS[:n]) + [f"{PERSONAS[i % len(PERSONAS)]} (2)" for i in range(len(PERSONAS), n)]
    rng.shuffle(personas)
    p0 = int(rng.integers(n)) if seeded else -1
    seed_block = (EXAMPLE_HEADERS["seed"] + "\n" + stimulus(0, attribute)) if seeded else ""
    hist = {a: [] for a in range(n)}
    states = np.zeros((T, n), dtype=bool)
    crows, exposures = [], []
    for t in range(T):
        latest = {a: hist[a][-1] for a in range(n) if hist[a]}
        for a in range(n):
            others = [b for b in latest if b != a]
            rng.shuffle(others)
            vis = others[:cfg.d_dose]
            own = hist[a][-cfg.d_history:] if cfg.d_history > 0 else hist[a]
            mem = ""
            if own:
                mem = MEM_HEAD[instruction] + "\n" + "\n\n".join(f"{i+1}. {h['text']}" for i, h in enumerate(own))
            obs = ""
            if vis:
                obs = EXAMPLE_HEADERS["teammates"] + "\n" + "\n\n".join(latest[b]["text"] for b in vis)
            show_seed = seeded and a == p0 and t < cfg.d_seed_rounds
            blocks = [mem, obs, seed_block if show_seed else ""]
            ask = "Propose your concept now." if not hist[a] else ASK[instruction]
            c = sess.generate(brief="neutral", blocks=blocks, persona=personas[a],
                              setting="participating in a team design session",
                              seed=seed_of(cfg.master_seed, JOB, instruction, seeded, rep, t, a), ask=ask)
            hist[a].append(c)
            states[t, a] = attribute in c["features"]
            for b in vis:
                exposures.append({"round": t + 1, "viewer": a, "source": b,
                                  "source_expressing": bool(attribute in latest[b]["features"])})
            crows.append({"job": JOB, "unit": key, "attribute": attribute, "instruction": instruction,
                          "seeded": int(seeded), "rep": rep, "round": t + 1, "agent": a,
                          "is_patient_zero": int(a == p0), "seed_shown": int(bool(show_seed)),
                          "n_visible": len(vis), "visible": sorted(vis),
                          "n_visible_with_attr": int(sum(attribute in latest[b]["features"] for b in vis)),
                          "has_attr": int(states[t, a]),
                          "prev_has_attr": int(states[t - 1, a]) if t > 0 else 0,
                          "features": c["features"], "title": c["title"],
                          "description": c["description"], "rationale": c["rationale"]})
    sis = sis_from_states(states, exposures)
    prev = states.mean(axis=1)
    cum = np.maximum.accumulate(states, axis=0).mean(axis=1)
    # self-persistence in feature space: Jaccard of consecutive own concepts
    jac = []
    for a in range(n):
        for t in range(1, T):
            A, B = set(hist[a][t - 1]["features"]), set(hist[a][t]["features"])
            jac.append(len(A & B) / len(A | B) if (A | B) else np.nan)
    vecs = sess.embed([hist[a][-1]["text"] for a in range(n)])
    row = {"job": JOB, "attribute": attribute, "instruction": instruction, "seeded": int(seeded),
           "rep": rep, "patient_zero": p0,
           "seeding_success": int(seeded and states[:cfg.d_seed_rounds, p0].any()),
           "terminal_prevalence": float(prev[-1]), "mean_prevalence": float(prev.mean()),
           "terminal_cumulative": float(cum[-1]),
           "mean_prevalence_excl_p0": float(np.delete(states, p0, axis=1).mean()) if seeded else float(states.mean()),
           "self_jaccard": float(np.nanmean(jac)) if jac else np.nan,
           "terminal_dpp": dpp_diversity(vecs),
           **{f"prev_round{t+1}": float(prev[t]) for t in range(T)},
           **sis}
    store.commit(key, row, crows, extra={"exposures.csv": [
        {"unit": key, "instruction": instruction, "seeded": int(seeded), "rep": rep, **e} for e in exposures]})


def run(sess, cfg):
    store = JobStore(cfg.results_dir, JOB)
    attr = sess.attribute()
    store.log(f"seeded attribute = {attr}")
    keys, spec = [], {}
    for instr in ("propose_next", "revise"):
        for seeded in (1, 0):
            for rep in range(cfg.d_reps):
                k = f"{attr}|{instr}|{seeded}|{rep}"; keys.append(k); spec[k] = (attr, instr, bool(seeded), rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)
