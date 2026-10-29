"""Re-grade every stored concept with the CURRENT extractor (LLM flag + text
verification) and rebuild the per-unit tables from the concepts.

No generation is repeated: concept texts are read from concepts.csv, LLM
extraction calls are served from the cache when the prompt is unchanged, and
verification is pure text. Embedding-based columns (dpp, similarity) are kept
from the existing units.csv because they do not depend on features.

A copy of the pre-rescore files is kept as *.before_rescore.csv the first time.
"""
from __future__ import annotations

import json
import os
import shutil

import numpy as np
import pandas as pd

from .extract import verify
from .metrics import feature_entropy, sis_from_states
from .schema import S1_BUNDLE, S1_FLAW, stimulus
from .store import concept_text


def _backup(path):
    b = path.replace(".csv", ".before_rescore.csv")
    if os.path.exists(path) and not os.path.exists(b):
        shutil.copy(path, b)


VERIFY_ONLY = False     # set by rescore_all: apply text verification to the stored flags, no LLM


def _regrade(sess, df: pd.DataFrame, label: str) -> pd.DataFrame:
    texts = [concept_text(str(t), str(d)) for t, d in zip(df["title"].fillna(""), df["description"].fillna(""))]
    print(f"[rescore] {label}: re-grading {len(texts)} concepts" + (" (verification only)" if VERIFY_ONLY else ""))
    if VERIFY_ONLY:
        feats = [verify(set(json.loads(f)) if isinstance(f, str) else set(), t)
                 for f, t in zip(df["features"], texts)]
    else:
        feats = sess.extractor.extract_many(texts, seed=7)
    df = df.copy()
    df["features_before"] = df["features"]
    df["features"] = [json.dumps(sorted(f)) for f in feats]
    return df


def _sets(col):
    return col.apply(lambda s: set(json.loads(s)) if isinstance(s, str) else set())


def _keep_cols(old: pd.DataFrame, new: pd.DataFrame, key_cols, keep):
    """Carry embedding-based columns from the old units table by unit key."""
    if old is None:
        return new
    o = old.set_index(key_cols)
    n = new.set_index(key_cols)
    for c in keep:
        if c in o.columns:
            n[c] = o[c].reindex(n.index)
    return n.reset_index()


# --------------------------------------------------------------------------
def rescore_calib(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "calib"); _backup(p); c.to_csv(p, index=False)
    fs = _sets(c["features"])
    u = pd.read_csv(os.path.join(d, "units.csv")); _backup(os.path.join(d, "units.csv"))
    rows = []
    for (feat, dose, rep), g in c.groupby(["feature", "dose", "rep"], dropna=False):
        gf = _sets(g["features"])
        feat = "" if pd.isna(feat) else feat
        rows.append({"job": "calib", "feature": feat, "dose": dose, "rep": rep,
                     "adopted": int(bool(feat) and any(feat in s for s in gf)),
                     "n_features": float(gf.apply(len).mean()),
                     "features": json.dumps(sorted(set().union(*gf)))})
    pd.DataFrame(rows).to_csv(os.path.join(d, "units.csv"), index=False)
    # rebuild adoptability table with verified rates (solo and context baselines)
    solo = fs[c["dose"] == 0]
    ctx = fs[(c["dose"] == -1) & (c.get("iteration", pd.Series(1, index=c.index)) > 1)] if "iteration" in c else fs.iloc[0:0]
    cands = sorted(x for x in c["feature"].dropna().unique() if x)
    rows = []
    for f in cands:
        b0 = solo.apply(lambda s: f in s).mean() if len(solo) else np.nan
        b1 = ctx.apply(lambda s: f in s).mean() if len(ctx) else np.nan
        b = np.nanmax([b0, b1])
        s1 = fs[(c["feature"] == f) & (c["dose"] == 1)].apply(lambda s: f in s).mean()
        s3 = fs[(c["feature"] == f) & (c["dose"] == 3)].apply(lambda s: f in s).mean()
        rows.append({"feature": f, "baseline_solo": b0, "baseline_context": b1, "baseline": b,
                     "single": s1, "triple": s3, "gain": s3 - b,
                     "eligible": bool(b < 0.30 and s3 - b >= 0.15 and s3 >= s1 - 0.05)})
    t = pd.DataFrame(rows).sort_values(["eligible", "gain"], ascending=False)
    _backup(os.path.join(d, "adoptability.csv")); t.to_csv(os.path.join(d, "adoptability.csv"), index=False)
    print(t.round(3).to_string(index=False))


def rescore_study1(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "study1"); fs = _sets(c["features"])
    c["marker_hits"] = fs.apply(lambda s: len(s & set(S1_BUNDLE)))
    c["flaw"] = fs.apply(lambda s: int(S1_FLAW in s))
    for m in S1_BUNDLE:
        c[f"has_{m}"] = fs.apply(lambda s: int(m in s))
    _backup(p); c.to_csv(p, index=False)
    old = pd.read_csv(os.path.join(d, "units.csv")); _backup(os.path.join(d, "units.csv"))
    rows = []
    for (brief, ex, rep), g in c.groupby(["brief", "exposure", "rep"]):
        gf = _sets(g["features"])
        rows.append({"job": "study1", "brief": brief, "exposure": ex, "rep": rep,
                     "marker_hits": g["marker_hits"].mean(), "full_bundle": (g["marker_hits"] == 3).mean(),
                     "flaw": g["flaw"].mean(),
                     **{f"adopt_{m}": g[f"has_{m}"].mean() for m in S1_BUNDLE},
                     "coverage": (gf.apply(len) > 0).mean(), "mean_features": gf.apply(len).mean()})
    new = _keep_cols(old, pd.DataFrame(rows), ["brief", "exposure", "rep"], ["self_first_sim", "dpp"])
    new.to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_B(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "B"); fs = _sets(c["features"])
    attr = c["attribute"].iloc[0]
    if VERIFY_ONLY:
        old_u = pd.read_csv(os.path.join(d, "units.csv"))
        seed_feats = {int(sd): verify(set(json.loads(old_u[old_u["seeded"] == sd]["seed_features"].iloc[0])),
                                      stimulus(0, attr if sd else None)) for sd in (0, 1)}
    else:
        seed_feats = {1: sess.extractor.extract_one(stimulus(0, attr), seed=11),
                      0: sess.extractor.extract_one(stimulus(0, None), seed=11)}
    c["has_attr"] = fs.apply(lambda s: int(attr in s))
    c = c.sort_values(["seeded", "window", "rep", "position"]).reset_index(drop=True)
    fs = _sets(c["features"])
    prev, kept, nkept = [], [], []
    for i, r in c.iterrows():
        if r["position"] == 1:
            pf = seed_feats[int(r["seeded"])]
        else:
            pf = fs.iloc[i - 1]
        prev.append(int(attr in pf))
        k = fs.iloc[i] & seed_feats[int(r["seeded"])]
        kept.append(json.dumps(sorted(k))); nkept.append(len(k))
    c["prev_has_attr"], c["seed_feats_kept"], c["n_seed_feats_kept"] = prev, kept, nkept
    _backup(p); c.to_csv(p, index=False)
    _backup(os.path.join(d, "units.csv"))
    rows = []
    for (sd, w, rep), g in c.groupby(["seeded", "window", "rep"]):
        has = g.sort_values("position")["has_attr"].values
        rows.append({"job": "B", "attribute": attr, "seeded": sd, "window": w, "rep": rep,
                     "seed_features": json.dumps(sorted(seed_feats[int(sd)])),
                     "prevalence": has.mean(), "survived_to_end": int(has[-1]),
                     "first_loss_position": int(np.argmin(has) + 1) if (has == 0).any() else len(has) + 1,
                     "links_retained": int(((g["has_attr"] == 1) & (g["prev_has_attr"] == 1)).sum()),
                     "links_at_risk": int((g["prev_has_attr"] == 1).sum())})
    pd.DataFrame(rows).to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_C(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "C"); fs = _sets(c["features"])
    attr = c["attribute"].iloc[0]
    c["has_attr"] = fs.apply(lambda s: int(attr in s))
    c["n_visible_with_attr"] = np.nan          # who was visible is not stored; not recoverable
    _backup(p); c.to_csv(p, index=False)
    old = pd.read_csv(os.path.join(d, "units.csv")); _backup(os.path.join(d, "units.csv"))
    rows = []
    for (mode, sd, rep), g in c.groupby(["mode", "seeded", "rep"]):
        gf = _sets(g["features"]); non = g[g["is_patient_zero"] == 0]
        p0 = g[g["is_patient_zero"] == 1]
        agents = sorted(non["agent"].unique())
        row = {"job": "C", "attribute": attr, "mode": mode, "seeded": sd, "rep": rep,
               "patient_zero": int(p0["agent"].iloc[0]) if len(p0) else -1,
               "pool_attr_prevalence": g["has_attr"].mean(),
               "pool_attr_prevalence_excl_p0": non["has_attr"].mean(),
               "agents_expressing_excl_p0": np.mean([non[non["agent"] == a]["has_attr"].any() for a in agents]),
               "p0_expression": p0["has_attr"].mean() if len(p0) else np.nan,
               "pool_entropy": feature_entropy(list(gf)),
               "n_unique_features": len(set().union(*gf)), "mean_features": gf.apply(len).mean(),
               "coverage": (gf.apply(len) > 0).mean()}
        for r in sorted(g["round"].unique()):
            row[f"attr_round{r}"] = g[g["round"] == r]["has_attr"].mean()
        rows.append(row)
    new = _keep_cols(old, pd.DataFrame(rows), ["mode", "seeded", "rep"], ["pool_dpp", "pool_mean_sim"])
    new.to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_D(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "D"); fs = _sets(c["features"])
    attr = c["attribute"].iloc[0]
    c["has_attr"] = fs.apply(lambda s: int(attr in s))
    ex = pd.read_csv(os.path.join(d, "exposures.csv"))
    _backup(p); _backup(os.path.join(d, "exposures.csv")); _backup(os.path.join(d, "units.csv"))
    old = pd.read_csv(os.path.join(d, "units.csv"))
    rows, ex_rows = [], []
    for (ins, sd, rep), g in c.groupby(["instruction", "seeded", "rep"]):
        T, n = int(g["round"].max()), int(g["agent"].max()) + 1
        states = np.zeros((T, n), dtype=bool)
        featmap = {}
        for _, r in g.iterrows():
            states[int(r["round"]) - 1, int(r["agent"])] = bool(r["has_attr"])
            featmap[(int(r["round"]), int(r["agent"]))] = set(json.loads(r["features"]))
        e = ex[(ex["instruction"] == ins) & (ex["seeded"] == sd) & (ex["rep"] == rep)].copy()
        e["source_expressing"] = [bool(states[int(rr) - 2, int(sv)]) if rr >= 2 else False
                                  for rr, sv in zip(e["round"], e["source"])]
        ex_rows.append(e)
        exposures = e[["round", "viewer", "source", "source_expressing"]].to_dict("records")
        sis = sis_from_states(states, exposures)
        p0 = g[g["is_patient_zero"] == 1]["agent"].iloc[0] if sd else -1
        prev = states.mean(axis=1); cum = np.maximum.accumulate(states, axis=0).mean(axis=1)
        jac = []
        for a in range(n):
            for t in range(2, T + 1):
                A, B = featmap[(t - 1, a)], featmap[(t, a)]
                jac.append(len(A & B) / len(A | B) if (A | B) else np.nan)
        seed_rounds = int(g["seed_shown"].max()) if "seed_shown" in g else 3
        row = {"job": "D", "attribute": attr, "instruction": ins, "seeded": sd, "rep": rep,
               "patient_zero": int(p0),
               "seeding_success": int(sd and states[:sess.cfg.d_seed_rounds, int(p0)].any()),
               "terminal_prevalence": prev[-1], "mean_prevalence": prev.mean(), "terminal_cumulative": cum[-1],
               "mean_prevalence_excl_p0": np.delete(states, int(p0), axis=1).mean() if sd else states.mean(),
               "self_jaccard": np.nanmean(jac) if jac else np.nan,
               **{f"prev_round{t+1}": prev[t] for t in range(T)}, **sis}
        rows.append(row)
    pd.concat(ex_rows).to_csv(os.path.join(d, "exposures.csv"), index=False)
    c.to_csv(p, index=False)
    # prev_has_attr per concept
    new = _keep_cols(old, pd.DataFrame(rows), ["instruction", "seeded", "rep"], ["terminal_dpp"])
    new.to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_E(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    from .jobs.assimilation import TRACKED
    c = _regrade(sess, pd.read_csv(p), "E"); fs = _sets(c["features"])
    for f in TRACKED:
        c[f"has_{f}"] = fs.apply(lambda s: int(f in s))
    c["n_features"] = fs.apply(len)
    _backup(p); c.to_csv(p, index=False)
    _backup(os.path.join(d, "units.csv"))
    c.drop(columns=["unit", "features_before"], errors="ignore").to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_D2(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    c = _regrade(sess, pd.read_csv(p), "D2"); fs = _sets(c["features"])
    _backup(p); c.to_csv(p, index=False)
    old = pd.read_csv(os.path.join(d, "units.csv")); _backup(os.path.join(d, "units.csv"))
    rows = []
    T = int(c["round"].max())
    for (mode, rep), g in c.groupby(["mode", "rep"]):
        f1 = list(_sets(g[g["round"] == 1]["features"])); fl = list(_sets(g[g["round"] == T]["features"]))
        rows.append({"job": "D2", "instruction": "revise", "mode": mode, "dose": int(g["dose"].iloc[0]), "seeded": 0, "rep": rep,
                     "entropy_round1": feature_entropy(f1), "entropy_last": feature_entropy(fl),
                     "unique_round1": len(set().union(*f1)), "unique_last": len(set().union(*fl)),
                     "mean_features_last": float(np.mean([len(x) for x in fl]))})
    new = _keep_cols(old, pd.DataFrame(rows), ["mode", "rep"], ["dpp_round1", "dpp_last"])
    new.to_csv(os.path.join(d, "units.csv"), index=False)


def rescore_profile(sess, d):
    p = os.path.join(d, "concepts.csv")
    if not os.path.exists(p):
        return
    from .extract import fixture_check, wild_precision_check
    gates = {}
    if not VERIFY_ONLY:
        gates["fixture"] = fixture_check(sess.extractor)
    c = _regrade(sess, pd.read_csv(p), "profile")
    _backup(p); c.to_csv(p, index=False)
    if not VERIFY_ONLY:
        pr = c[c["component"] == "prior"].head(60)
        texts = [concept_text(str(t), str(dd)) for t, dd in zip(pr["title"].fillna(""), pr["description"].fillna(""))]
        wp = wild_precision_check(sess.extractor, texts, os.path.join(d, "wild_precision.csv"))
        gates["wild_suspect"] = wp[wp.suspect]["feature"].tolist()
    with open(os.path.join(d, "grader_gates.json"), "w") as f:
        json.dump(gates, f, indent=2, default=float)


def rescore_all(sess, cfg, jobs=None, verify_only=False):
    global VERIFY_ONLY
    VERIFY_ONLY = verify_only
    for name, fn in (("calib", rescore_calib), ("study1", rescore_study1), ("E", rescore_E),
                     ("B", rescore_B), ("C", rescore_C), ("D", rescore_D), ("D2", rescore_D2),
                     ("profile", rescore_profile)):
        if jobs and name not in jobs:
            continue
        d = os.path.join(cfg.results_dir, name)
        if os.path.isdir(d):
            try:
                fn(sess, d)
            except Exception as e:      # noqa: BLE001
                print(f"[rescore] {name} failed: {e!r}")
    print("[rescore] done")
