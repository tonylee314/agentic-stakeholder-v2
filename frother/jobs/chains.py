"""B — transmission chains (serial reproduction).

seed {attribute, control} x window {1, 3} x reps. A chain is `chain_length`
agents; agent 1 sees the seed stimulus, agent k sees the previous `window`
concepts in the chain (the seed counts as position 0). No memory, no team.
Unit = one chain. Every seed feature is tracked, not only the attribute, so
the analysis can show WHICH attributes survive hand-off.

H2a the attribute survives more links than its control baseline;
H2b survival is higher with a wider window (dose);
H2c per-link retention differs across seed features (attribute-wise transmission).
"""
from __future__ import annotations

import numpy as np

from ..schema import EXAMPLE_HEADERS, stimulus
from ..session import seed_of
from ..store import JobStore

JOB = "B"


def _unit(sess, store, key, attribute, seeded, window, rep):
    cfg = sess.cfg
    seed_text = stimulus(0, attribute if seeded else None)
    seed_feats = sess.extractor.extract_one(seed_text, seed=11)
    chain = [{"text": seed_text, "features": seed_feats}]
    crows = []
    for pos in range(1, cfg.chain_length + 1):
        vis = chain[-window:]
        block = EXAMPLE_HEADERS["upstream"] + "\n" + "\n\n".join(v["text"] for v in vis)
        c = sess.generate(brief="neutral", blocks=[block],
                          seed=seed_of(cfg.master_seed, JOB, attribute, seeded, window, rep, pos))
        chain.append(c)
        prev_has = attribute in chain[-2]["features"]
        crows.append({"job": JOB, "unit": key, "attribute": attribute, "seeded": int(seeded),
                      "window": window, "rep": rep, "position": pos,
                      "has_attr": int(attribute in c["features"]),
                      "prev_has_attr": int(prev_has),
                      "n_seed_feats_kept": len(set(c["features"]) & seed_feats),
                      "seed_feats_kept": sorted(set(c["features"]) & seed_feats),
                      "features": c["features"], "title": c["title"],
                      "description": c["description"], "rationale": c["rationale"]})
    has = np.array([r["has_attr"] for r in crows])
    first_loss = int(np.argmin(has) + 1) if (has == 0).any() else cfg.chain_length + 1
    row = {"job": JOB, "attribute": attribute, "seeded": int(seeded), "window": window,
           "rep": rep, "seed_features": sorted(seed_feats),
           "prevalence": float(has.mean()), "survived_to_end": int(has[-1]),
           "first_loss_position": first_loss,
           "links_retained": int(sum(r["has_attr"] and r["prev_has_attr"] for r in crows)),
           "links_at_risk": int(sum(r["prev_has_attr"] for r in crows))}
    store.commit(key, row, crows)


def run(sess, cfg):
    store = JobStore(cfg.results_dir, JOB)
    attr = sess.attribute()
    store.log(f"seeded attribute = {attr}")
    keys, spec = [], {}
    for seeded in (1, 0):
        for w in cfg.chain_windows:
            for rep in range(cfg.chains_reps):
                k = f"{attr}|{seeded}|{w}|{rep}"; keys.append(k); spec[k] = (attr, bool(seeded), w, rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)
