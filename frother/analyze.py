"""Figures, tables and a hypothesis report from the live CSVs.

Run any time, even while jobs are still running: it uses whatever rows exist.
Outputs:
  figures/<job>_*.png|.pdf
  results/<job>/table_*.csv
  results/REPORT.md  (one line per hypothesis with numbers and a verdict)
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .metrics import bootstrap_mean, contrast
from .schema import S1_BUNDLE, S1_FLAW, SCHEMA

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 120, "savefig.dpi": 300, "axes.titlesize": 10,
                     "legend.frameon": False, "font.family": "DejaVu Sans"})
PAL = {"neutral": "#4C72B0", "verbatim": "#C44E52", "seeded": "#DD8452", "control": "#8C8C8C",
       "nominal": "#55A868", "interacting": "#8172B2", "propose_next": "#937860", "revise": "#4C72B0"}
REPORT = []


def _save(fig, figdir, name):
    fig.tight_layout()
    fig.savefig(os.path.join(figdir, name + ".png"))
    fig.savefig(os.path.join(figdir, name + ".pdf"))
    plt.close(fig)


def _load(results_dir, job, name="units.csv"):
    p = os.path.join(results_dir, job, name)
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        return None
    df = pd.read_csv(p)
    if "features" in df.columns:
        df["features"] = df["features"].apply(lambda s: set(json.loads(s)) if isinstance(s, str) else set())
    return df


def _verdict(c, direction="+"):
    if not np.isfinite(c.get("g", np.nan)):
        if c.get("n_a", 0) >= 2 and c.get("n_b", 0) >= 2 and c.get("diff") == 0:
            return "no difference (cells identical)"
        return "insufficient data"
    if c["excludes_zero"] and ((direction == "+" and c["diff"] > 0) or (direction == "-" and c["diff"] < 0)):
        return "SUPPORTED"
    if c["excludes_zero"]:
        return "REVERSED"
    return "not supported (CI spans 0)"


def _rep(h, label, c, direction="+"):
    line = (f"| {h} | {label} | {c['diff']:+.3f} | [{c['lo']:+.3f}, {c['hi']:+.3f}] | "
            f"{c['g']:.2f} | {c['n_a']}/{c['n_b']} | {_verdict(c, direction)} |")
    REPORT.append(line)
    return c


def _bar_ci(ax, labels, means, los, his, colors, ylabel, title=""):
    x = np.arange(len(labels))
    ax.bar(x, means, color=colors, width=0.7)
    ax.errorbar(x, means, yerr=[np.array(means) - np.array(los), np.array(his) - np.array(means)],
                fmt="none", ecolor="k", capsize=3, lw=1)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=0)
    ax.set_ylabel(ylabel); ax.set_title(title)
    ax.axhline(0, color="k", lw=0.6)


# ==========================================================================
def analyze_calib(rd, fd, nb):
    p = os.path.join(rd, "calib", "adoptability.csv")
    if not os.path.exists(p):
        return
    tab = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    x = np.arange(len(tab)); w = 0.27
    ax.bar(x - w, tab["baseline"], w, label="unexposed", color=PAL["control"])
    ax.bar(x, tab["single"], w, label="1 exemplar", color="#A8C4E0")
    ax.bar(x + w, tab["triple"], w, label="3 exemplars", color=PAL["neutral"])
    ax.set_xticks(x); ax.set_xticklabels(tab["feature"], rotation=35, ha="right")
    ax.set_ylabel("adoption rate"); ax.set_title("Calibration: adoptability of candidate attributes")
    for i, e in enumerate(tab["eligible"]):
        if e:
            ax.text(i, tab["triple"][i] + 0.02, "✓", ha="center")
    ax.legend()
    _save(fig, fd, "calib_adoptability")
    REPORT.append(f"\nCalibration selected attribute: "
                  f"**{json.load(open(os.path.join(rd, 'calib', 'selected_attribute.json')))['attribute']}**"
                  if os.path.exists(os.path.join(rd, "calib", "selected_attribute.json")) else "")


# ==========================================================================
def analyze_study1(rd, fd, nb):
    u = _load(rd, "study1")
    if u is None:
        return
    REPORT.append("\n### Study 1 - individual fixation\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    rows = []
    for brief in ("neutral", "verbatim"):
        d = u[u["brief"] == brief]
        base = d[d["exposure"] == "none"]
        if base.empty:
            continue
        b_hits, b_flaw = base["marker_hits"].mean(), base["flaw"].mean()
        for ex in ("none", "single", "triple", "memory"):
            s = d[d["exposure"] == ex]
            if s.empty:
                continue
            m, lo, hi = bootstrap_mean(s["marker_hits"] - b_hits, nb)
            rows.append({"brief": brief, "exposure": ex, "n": len(s),
                         "markers_per_concept": s["marker_hits"].mean(),
                         "excess": m, "excess_lo": lo, "excess_hi": hi,
                         "full_bundle": s["full_bundle"].mean(), "flaw": s["flaw"].mean(),
                         "self_first_sim": s["self_first_sim"].mean(), "dpp": s["dpp"].mean(),
                         **{f"adopt_{k}": s[f"adopt_{k}"].mean() for k in S1_BUNDLE}})
        for ex, h in (("single", "H1a"), ("triple", "H1a")):
            s = d[d["exposure"] == ex]
            _rep(h, f"{brief}: {ex} vs none (excess adoption)",
                 contrast(s["marker_hits"], base["marker_hits"], nb))
        _rep("H1a'", f"{brief}: triple vs single (dose)",
             contrast(d[d["exposure"] == "triple"]["marker_hits"], d[d["exposure"] == "single"]["marker_hits"], nb))
        for ex in ("single", "triple"):
            s = d[d["exposure"] == ex]
            _rep("H1c", f"{brief}: flaw reuse {ex} vs none (expect NO effect)",
                 contrast(s["flaw"], base["flaw"], nb))
        mem = d[d["exposure"] == "memory"]
        _rep("H1d", f"{brief}: memory vs none, marker adoption (feature space)",
             contrast(mem["marker_hits"], base["marker_hits"], nb))
        _rep("H1d", f"{brief}: memory vs none, self-similarity (embedding space)",
             contrast(mem["self_first_sim"], base["self_first_sim"], nb))
    # brief moderation: excess(neutral) - excess(verbatim) at each dose
    for ex in ("single", "triple"):
        a = u[(u.brief == "neutral") & (u.exposure == ex)]["marker_hits"] - u[(u.brief == "neutral") & (u.exposure == "none")]["marker_hits"].mean()
        b = u[(u.brief == "verbatim") & (u.exposure == ex)]["marker_hits"] - u[(u.brief == "verbatim") & (u.exposure == "none")]["marker_hits"].mean()
        _rep("H1b", f"brief moderation at {ex}: excess(neutral) - excess(verbatim)", contrast(a, b, nb))
    tab = pd.DataFrame(rows)
    tab.to_csv(os.path.join(rd, "study1", "table_cells.csv"), index=False)

    # Fig 1: excess adoption
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 3))
    ax = axes[0]
    w = 0.38
    for i, brief in enumerate(("neutral", "verbatim")):
        t = tab[tab.brief == brief].set_index("exposure").reindex(["none", "single", "triple", "memory"])
        x = np.arange(4) + (i - 0.5) * w
        ax.bar(x, t["excess"], w, color=PAL[brief], label=brief)
        ax.errorbar(x, t["excess"], yerr=[t["excess"] - t["excess_lo"], t["excess_hi"] - t["excess"]],
                    fmt="none", ecolor="k", capsize=2, lw=0.8)
    ax.set_xticks(range(4)); ax.set_xticklabels(["none", "1\nexample", "3\nexamples", "memory\n(no example)"])
    ax.axhline(0, color="k", lw=0.6); ax.set_ylabel("excess marker adoption (markers/concept)")
    ax.set_title("(a) exposure raises bundle adoption"); ax.legend()
    ax = axes[1]
    for i, k in enumerate(list(S1_BUNDLE) + [S1_FLAW]):
        col = f"adopt_{k}" if k != S1_FLAW else "flaw"
        t = tab[tab.brief == "neutral"].set_index("exposure").reindex(["none", "single", "triple"])
        ax.plot(range(3), t[col], marker="o", label=k, color="#C44E52" if k == S1_FLAW else None,
                ls="--" if k == S1_FLAW else "-")
    ax.set_xticks(range(3)); ax.set_xticklabels(["none", "1 ex.", "3 ex."]); ax.set_ylim(0, 1)
    ax.set_ylabel("adoption rate (neutral brief)"); ax.set_title("(b) functional features vs the flaw"); ax.legend(fontsize=7)
    ax = axes[2]
    t = tab.set_index(["brief", "exposure"])
    labs, ms, los, his, cols = [], [], [], [], []
    for brief in ("neutral", "verbatim"):
        for ex in ("none", "memory"):
            if (brief, ex) in t.index:
                s = u[(u.brief == brief) & (u.exposure == ex)]["self_first_sim"]
                m, lo, hi = bootstrap_mean(s, nb)
                labs.append(f"{brief}\n{ex}"); ms.append(m); los.append(lo); his.append(hi); cols.append(PAL[brief])
    _bar_ci(ax, labs, ms, los, his, cols, "cosine to own first concept", "(c) memory: embedding self-similarity")
    if ms:
        ax.set_ylim(min(los) - 0.05, max(his) + 0.05)
    _save(fig, fd, "study1_fixation")

    # Fig 2: iteration-resolved adoption
    c = _load(rd, "study1", "concepts.csv")
    if c is not None:
        fig, ax = plt.subplots(figsize=(5, 3))
        for brief in ("neutral", "verbatim"):
            for ex, ls in (("none", ":"), ("single", "--"), ("triple", "-"), ("memory", "-.")):
                s = c[(c.brief == brief) & (c.exposure == ex)].groupby("iteration")["marker_hits"].mean()
                if len(s):
                    ax.plot(s.index, s.values, ls=ls, color=PAL[brief], label=f"{brief}/{ex}")
        ax.set_xlabel("iteration within run"); ax.set_ylabel("markers per concept")
        ax.set_title("Study 1: adoption across iterations"); ax.legend(fontsize=6, ncol=2)
        _save(fig, fd, "study1_iterations")
        # full-bundle table
        fb = c.groupby(["brief", "exposure"]).agg(full_bundle=("marker_hits", lambda x: (x == 3).mean()),
                                                  any_marker=("marker_hits", lambda x: (x >= 1).mean()),
                                                  n=("marker_hits", "size")).reset_index()
        fb.to_csv(os.path.join(rd, "study1", "table_bundle_vs_attribute.csv"), index=False)



# ==========================================================================
def analyze_E(rd, fd, nb):
    u = _load(rd, "E")
    if u is None:
        return
    from .jobs.assimilation import TRACKED
    REPORT.append("\n### E - assimilation vs contrast\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    base = u[u.mechanism_shown == "none"]
    cell = lambda m, f: u[(u.mechanism_shown == m) & (u.framing == f)]
    frs = [f for f in ("prior", "teammate", "reference") if (u.framing == f).any()]
    # pooled over framings
    common = u[u.mechanism_shown == "common"]; rare = u[u.mechanism_shown == "rare"]
    _rep("H5a", "contrast: whisk use after seeing a WHISK exemplar vs baseline (expect lower)",
         contrast(common["has_whisk_coil"], base["has_whisk_coil"], nb), "-")
    _rep("H5a", "whisk use after seeing the VENTURI exemplar vs baseline (no whisk shown)",
         contrast(rare["has_whisk_coil"], base["has_whisk_coil"], nb), "-")
    _rep("H5b", "assimilation: venturi use after seeing a VENTURI exemplar vs baseline (expect higher)",
         contrast(rare["has_aerator_nozzle"], base["has_aerator_nozzle"], nb))
    _rep("H5c", "peripheral: heater use after WHISK exemplar vs baseline (expect higher)",
         contrast(common["has_integrated_heating"], base["has_integrated_heating"], nb))
    _rep("H5c", "peripheral: heater use after VENTURI exemplar vs baseline (expect higher)",
         contrast(rare["has_integrated_heating"], base["has_integrated_heating"], nb))
    for f in ("battery_motor", "stainless_steel", "one_touch_auto"):
        _rep("H5a", f"common shown feature {f}: exposed (both exemplars) vs baseline",
             contrast(u[u.mechanism_shown != "none"][f"has_{f}"], base[f"has_{f}"], nb), "-")
    if len(frs) > 1:
        for f in frs:
            _rep("H5d", f"framing '{f}': whisk use after WHISK exemplar vs baseline",
                 contrast(cell("common", f)["has_whisk_coil"], base["has_whisk_coil"], nb), "-")
        if "prior" in frs and "teammate" in frs:
            _rep("H5d", "framing: whisk use (whisk shown) teammate vs prior (expect higher = less contrast)",
                 contrast(cell("common", "teammate")["has_whisk_coil"], cell("common", "prior")["has_whisk_coil"], nb))
    # table
    rows = []
    for m in ("none", "common", "rare"):
        for f in (["none"] if m == "none" else frs):
            g = cell(m, f) if m != "none" else base
            rows.append({"mechanism_shown": m, "framing": f, "n": len(g),
                         **{k: g[f"has_{k}"].mean() for k in TRACKED},
                         "mean_features": g["n_features"].mean()})
    tab = pd.DataFrame(rows); tab.to_csv(os.path.join(rd, "E", "table_cells.csv"), index=False)
    # figure: per-feature rate by condition, relative to baseline
    fig, ax = plt.subplots(figsize=(9, 3.4))
    conds = [("none", "none", "#8C8C8C", "baseline")] + \
            [("common", f, c, f"whisk exemplar / {f}") for f, c in zip(frs, ("#C44E52", "#E07B7B", "#F2B5B5"))] + \
            [("rare", f, c, f"venturi exemplar / {f}") for f, c in zip(frs, ("#4C72B0", "#7FA1D3", "#B9CDE8"))]
    w = 0.8 / len(conds); x = np.arange(len(TRACKED))
    for i, (m, f, col, lab) in enumerate(conds):
        g = base if m == "none" else cell(m, f)
        ms, los, his = [], [], []
        for k in TRACKED:
            mm, lo, hi = bootstrap_mean(g[f"has_{k}"], nb); ms.append(mm); los.append(lo); his.append(hi)
        ax.bar(x + (i - len(conds) / 2 + 0.5) * w, ms, w, color=col, label=lab)
        ax.errorbar(x + (i - len(conds) / 2 + 0.5) * w, ms, yerr=[np.array(ms) - np.array(los), np.array(his) - np.array(ms)],
                    fmt="none", ecolor="k", capsize=1.5, lw=0.6)
    ax.set_xticks(x); ax.set_xticklabels([k.replace("_", "\n") for k in TRACKED], fontsize=8)
    ax.set_ylabel("share of concepts with feature"); ax.set_title("E: feature use after exposure, by what was shown and how it was framed")
    ax.legend(fontsize=6, ncol=2)
    _save(fig, fd, "E_assimilation_contrast")
    # rationale contrast language
    pat = r"rather than|instead of|unlike|different from|differentiat|alternative to|as opposed to|avoid"
    u["contrast_language"] = u["rationale"].fillna("").str.lower().str.contains(pat).astype(int)
    u["copy_language"] = u["rationale"].fillna("").str.lower().str.contains(r"build on|building on|inspired by|borrow|adapt|similar to|as shown|the example|the concept shown").astype(int)
    rt = u.groupby(["mechanism_shown", "framing"])[["contrast_language", "copy_language"]].mean().reset_index()
    rt.to_csv(os.path.join(rd, "E", "table_rationale_language.csv"), index=False)
    REPORT.append("\nRationale language (share of rationales):\n")
    try:
        REPORT.append(rt.round(3).to_markdown(index=False))
    except ImportError:
        REPORT.append("```\n" + rt.round(3).to_string(index=False) + "\n```")


# ==========================================================================
def analyze_P(rd, fd, nb):
    u = _load(rd, "P")
    if u is None:
        return
    REPORT.append("\n### P - permission test (is avoidance an instruction effect?)\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    base = u[u.mechanism_shown == "none"]
    cell = lambda m, i: u[(u.mechanism_shown == m) & (u.instruction == i)]
    for instr in ("neutral", "permissive", "directive"):
        _rep("H7a", f"whisk shown, {instr}: whisk use vs baseline", contrast(cell("common", instr)["has_whisk_coil"], base["has_whisk_coil"], nb), "-")
    _rep("H7a", "whisk shown: permissive vs neutral, whisk use (expect higher if instruction-driven)",
         contrast(cell("common", "permissive")["has_whisk_coil"], cell("common", "neutral")["has_whisk_coil"], nb))
    _rep("H7c", "whisk shown: directive vs permissive, whisk use", contrast(cell("common", "directive")["has_whisk_coil"], cell("common", "permissive")["has_whisk_coil"], nb))
    for instr in ("neutral", "permissive", "directive"):
        _rep("H7b", f"venturi shown, {instr}: venturi use vs baseline", contrast(cell("rare", instr)["has_aerator_nozzle"], base["has_aerator_nozzle"], nb))
    _rep("H7b", "venturi shown: permissive vs neutral, venturi use", contrast(cell("rare", "permissive")["has_aerator_nozzle"], cell("rare", "neutral")["has_aerator_nozzle"], nb))
    _rep("H7c", "venturi shown: directive vs permissive, venturi use", contrast(cell("rare", "directive")["has_aerator_nozzle"], cell("rare", "permissive")["has_aerator_nozzle"], nb))
    for instr in ("neutral", "permissive", "directive"):
        _rep("H7b", f"heater (in both exemplars), {instr}: heater use vs baseline",
             contrast(u[(u.mechanism_shown != "none") & (u.instruction == instr)]["has_integrated_heating"], base["has_integrated_heating"], nb))
    tab = u.groupby(["mechanism_shown", "instruction"]).agg(n=("rep", "size"), whisk=("has_whisk_coil", "mean"),
        venturi=("has_aerator_nozzle", "mean"), impeller=("has_impeller_turbine", "mean"), heater=("has_integrated_heating", "mean"),
        steel=("has_stainless_steel", "mean"), battery=("has_battery_motor", "mean"), one_button=("has_one_touch_auto", "mean"),
        features=("n_features", "mean")).reset_index()
    tab.to_csv(os.path.join(rd, "P", "table_cells.csv"), index=False)
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2))
    order = [("none", "none"), ("common", "neutral"), ("common", "permissive"), ("common", "directive"),
             ("rare", "neutral"), ("rare", "permissive"), ("rare", "directive")]
    labs = ["baseline", "whisk\nneutral", "whisk\npermissive", "whisk\ndirective", "venturi\nneutral", "venturi\npermissive", "venturi\ndirective"]
    cols = ["#8C8C8C", "#C44E52", "#E07B7B", "#F2B5B5", "#4C72B0", "#7FA1D3", "#B9CDE8"]
    for ax, col, ttl in zip(axes, ("has_whisk_coil", "has_aerator_nozzle", "has_integrated_heating"),
                            ("(a) whisk use", "(b) venturi use", "(c) heater use (in both exemplars)")):
        ms, los, his = [], [], []
        for m, i in order:
            g = base if m == "none" else cell(m, i)
            mm, lo, hi = bootstrap_mean(g[col], nb); ms.append(mm); los.append(lo); his.append(hi)
        _bar_ci(ax, labs, ms, los, his, cols, "share of concepts", ttl); ax.tick_params(axis="x", labelsize=6); ax.set_ylim(0, 1)
    _save(fig, fd, "P_permission")
    u["copy_language"] = u["rationale"].fillna("").str.lower().str.contains(r"build on|building on|inspired by|borrow|adapt|similar to|the example|reuse|keep").astype(int)
    u.groupby(["mechanism_shown", "instruction"])["copy_language"].mean().reset_index().to_csv(os.path.join(rd, "P", "table_rationale_language.csv"), index=False)

# ==========================================================================
def analyze_B(rd, fd, nb):
    u, c = _load(rd, "B"), _load(rd, "B", "concepts.csv")
    if u is None or c is None:
        return
    attr = u["attribute"].iloc[0]
    REPORT.append(f"\n### B - transmission chains (attribute = {attr})\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    windows = sorted(u["window"].unique())
    for w in windows:
        s, k = u[(u.window == w) & (u.seeded == 1)], u[(u.window == w) & (u.seeded == 0)]
        _rep("H2a", f"window {w}: chain prevalence, seeded vs control", contrast(s["prevalence"], k["prevalence"], nb))
        _rep("H2a", f"window {w}: survived to chain end, seeded vs control", contrast(s["survived_to_end"], k["survived_to_end"], nb))
    if len(windows) > 1:
        s1 = u[(u.seeded == 1) & (u.window == windows[0])]; s3 = u[(u.seeded == 1) & (u.window == windows[-1])]
        _rep("H2b", f"seeded: window {windows[-1]} vs {windows[0]} (dose)", contrast(s3["prevalence"], s1["prevalence"], nb))

    # per-link retention table
    rows = []
    for (w, sd), g in u.groupby(["window", "seeded"]):
        at, kept = g["links_at_risk"].sum(), g["links_retained"].sum()
        base = c[(c.window == w) & (c.seeded == sd) & (c.prev_has_attr == 0)]["has_attr"].mean()
        rows.append({"window": w, "seeded": sd, "n_chains": len(g), "links_at_risk": at,
                     "per_link_retention_p": kept / at if at else np.nan,
                     "spontaneous_rate_given_absent": base,
                     "mean_first_loss_position": g["first_loss_position"].mean(),
                     "prevalence": g["prevalence"].mean()})
    tab = pd.DataFrame(rows); tab.to_csv(os.path.join(rd, "B", "table_retention.csv"), index=False)
    REPORT.append("\nPer-link retention (P[has attr at k | had at k-1]):\n")
    try:
        REPORT.append(tab.round(3).to_markdown(index=False))
    except ImportError:
        REPORT.append("```\n" + tab.round(3).to_string(index=False) + "\n```")

    # Fig: survival curves
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.2))
    ax = axes[0]
    for w, ls in zip(windows, ("-", "--", ":")):
        for sd, col, lab in ((1, PAL["seeded"], "seeded"), (0, PAL["control"], "control")):
            s = c[(c.window == w) & (c.seeded == sd)].groupby("position")["has_attr"]
            m = s.mean(); n = s.size(); se = np.sqrt(m * (1 - m) / n.clip(lower=1))
            ax.plot(m.index, m.values, ls=ls, color=col, marker="o", ms=3, label=f"{lab}, window {w}")
            ax.fill_between(m.index, m - 1.96 * se, m + 1.96 * se, color=col, alpha=0.12)
    ax.set_xlabel("position in chain"); ax.set_ylabel(f"P(concept carries {attr})"); ax.set_ylim(0, 1)
    ax.set_xticks(sorted(c.position.unique()))
    ax.set_title("(a) attribute survival along the chain"); ax.legend(fontsize=7)
    # (b) per seed-feature survival, seeded chains, widest window
    ax = axes[1]
    seeded = c[(c.seeded == 1) & (c.window == windows[-1])].copy()
    seedfeats = sorted(set().union(*[set(json.loads(x)) for x in u[u.seeded == 1]["seed_features"]])) if "seed_features" in u else []
    mat = []
    for f in seedfeats:
        mat.append([seeded[seeded.position == p]["features"].apply(lambda s: f in s).mean()
                    for p in sorted(seeded.position.unique())])
    if mat:
        im = ax.imshow(np.array(mat), aspect="auto", cmap="viridis", vmin=0, vmax=1)
        ax.set_yticks(range(len(seedfeats))); ax.set_yticklabels(seedfeats, fontsize=7)
        ax.set_xticks(range(len(mat[0]))); ax.set_xticklabels(sorted(seeded.position.unique()))
        ax.set_xlabel("position in chain"); ax.set_title(f"(b) which seed features survive (window {windows[-1]})")
        plt.colorbar(im, ax=ax, fraction=0.04, label="prevalence")
    _save(fig, fd, "B_chains")
    # per-feature retention table
    if mat:
        pf = pd.DataFrame(np.array(mat), index=seedfeats, columns=[f"pos{p}" for p in sorted(seeded.position.unique())])
        pf["is_seeded_attribute"] = [int(f == attr) for f in seedfeats]
        pf.to_csv(os.path.join(rd, "B", "table_seed_feature_survival.csv"))
    # rationale mentions
    kw = ("previous", "earlier", "shown", "build", "borrow", "adapt", "inspired", "reference", "existing")
    c["rationale_cites_upstream"] = c["rationale"].fillna("").str.lower().apply(lambda s: int(any(k in s for k in kw)))
    rt = c.groupby(["seeded", "window", "has_attr"])["rationale_cites_upstream"].mean().reset_index()
    rt.to_csv(os.path.join(rd, "B", "table_rationale_keywords.csv"), index=False)


# ==========================================================================
def analyze_C(rd, fd, nb):
    u = _load(rd, "C")
    if u is None:
        return
    attr = u["attribute"].iloc[0]
    REPORT.append(f"\n### C - nominal vs interacting teams (attribute = {attr})\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    cell = lambda mode, sd: u[(u["mode"] == mode) & (u.seeded == sd)]
    _rep("H3a", "seeded: interacting vs nominal, pool attribute prevalence (excl. patient zero)",
         contrast(cell("interacting", 1)["pool_attr_prevalence_excl_p0"], cell("nominal", 1)["pool_attr_prevalence_excl_p0"], nb))
    _rep("H3a", "seeded: interacting vs nominal, share of other agents ever expressing",
         contrast(cell("interacting", 1)["agents_expressing_excl_p0"], cell("nominal", 1)["agents_expressing_excl_p0"], nb))
    _rep("H3a", "nominal: seeded vs unseeded, pool prevalence excl. p0 (should be ~0: no channel)",
         contrast(cell("nominal", 1)["pool_attr_prevalence_excl_p0"], cell("nominal", 0)["pool_attr_prevalence_excl_p0"], nb))
    for sd in (0, 1):
        _rep("H3b", f"{'seeded' if sd else 'unseeded'}: interacting vs nominal, pool DPP diversity (expect lower)",
             contrast(cell("interacting", sd)["pool_dpp"], cell("nominal", sd)["pool_dpp"], nb), "-")
        _rep("H3b", f"{'seeded' if sd else 'unseeded'}: interacting vs nominal, mean pairwise similarity (expect higher)",
             contrast(cell("interacting", sd)["pool_mean_sim"], cell("nominal", sd)["pool_mean_sim"], nb))
        _rep("H3b", f"{'seeded' if sd else 'unseeded'}: interacting vs nominal, feature entropy (expect lower)",
             contrast(cell("interacting", sd)["pool_entropy"], cell("nominal", sd)["pool_entropy"], nb), "-")
    # interaction: (interacting seeded - interacting unseeded) - (nominal seeded - nominal unseeded)
    rng = np.random.default_rng(1)
    def dd():
        a = cell("interacting", 1)["pool_attr_prevalence_excl_p0"].values; b = cell("interacting", 0)["pool_attr_prevalence_excl_p0"].values
        c_ = cell("nominal", 1)["pool_attr_prevalence_excl_p0"].values; d = cell("nominal", 0)["pool_attr_prevalence_excl_p0"].values
        if min(map(len, (a, b, c_, d))) < 2:
            return {"diff": np.nan, "lo": np.nan, "hi": np.nan, "g": np.nan, "n_a": len(a), "n_b": len(c_), "excludes_zero": False}
        est = (a.mean() - b.mean()) - (c_.mean() - d.mean())
        boots = [(rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean()) -
                 (rng.choice(c_, len(c_)).mean() - rng.choice(d, len(d)).mean()) for _ in range(nb)]
        lo, hi = np.percentile(boots, [2.5, 97.5])
        return {"diff": est, "lo": lo, "hi": hi, "g": est / (np.std(np.concatenate([a, b, c_, d])) + 1e-9),
                "n_a": len(a) + len(b), "n_b": len(c_) + len(d), "excludes_zero": bool(lo > 0 or hi < 0)}
    _rep("H3c", "interaction: seed effect on pool (interacting) minus seed effect (nominal)", dd())
    tab = u.groupby(["mode", "seeded"]).agg(n=("rep", "size"),
        pool_attr_prevalence=("pool_attr_prevalence", "mean"),
        pool_attr_prevalence_excl_p0=("pool_attr_prevalence_excl_p0", "mean"),
        agents_expressing_excl_p0=("agents_expressing_excl_p0", "mean"),
        p0_expression=("p0_expression", "mean"), pool_entropy=("pool_entropy", "mean"),
        pool_dpp=("pool_dpp", "mean"), pool_mean_sim=("pool_mean_sim", "mean"),
        n_unique_features=("n_unique_features", "mean")).reset_index()
    tab.to_csv(os.path.join(rd, "C", "table_cells.csv"), index=False)

    fig, axes = plt.subplots(1, 4, figsize=(12, 3))
    for ax, col, ttl in zip(axes, ("pool_attr_prevalence_excl_p0", "agents_expressing_excl_p0", "pool_dpp", "pool_mean_sim"),
                            ("(a) attribute prevalence in pool\n(excluding patient zero)", "(b) other agents ever\nexpressing attribute",
                             "(c) pool diversity (DPP)", "(d) mean pairwise similarity")):
        labs, ms, los, his, cols = [], [], [], [], []
        for mode in ("nominal", "interacting"):
            for sd in (0, 1):
                m, lo, hi = bootstrap_mean(cell(mode, sd)[col], nb)
                labs.append(f"{mode}\n{'seeded' if sd else 'no seed'}"); ms.append(m); los.append(lo); his.append(hi)
                cols.append(PAL[mode] if sd else "#BBBBBB")
        _bar_ci(ax, labs, ms, los, his, cols, "", ttl); ax.tick_params(axis="x", labelsize=7)
        if col in ("pool_dpp", "pool_mean_sim") and ms:
            ax.set_ylim(min(los) - 0.02, max(his) + 0.02)
    _save(fig, fd, "C_teams")
    rounds = [c for c in u.columns if c.startswith("attr_round")]
    if rounds:
        fig, ax = plt.subplots(figsize=(4.5, 3))
        for mode in ("nominal", "interacting"):
            for sd, ls in ((1, "-"), (0, ":")):
                s = cell(mode, sd)[rounds].mean()
                ax.plot(range(1, len(rounds) + 1), s.values, ls=ls, marker="o", ms=3, color=PAL[mode],
                        label=f"{mode}, {'seeded' if sd else 'no seed'}")
        ax.set_xlabel("concept round"); ax.set_ylabel("attribute prevalence (whole team)")
        ax.set_title("C: attribute prevalence by round"); ax.legend(fontsize=7)
        _save(fig, fd, "C_rounds")


# ==========================================================================
def analyze_D(rd, fd, nb):
    u = _load(rd, "D")
    if u is None:
        return
    attr = u["attribute"].iloc[0]
    REPORT.append(f"\n### D - team pilot, instruction as a factor (attribute = {attr})\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    cell = lambda ins, sd: u[(u.instruction == ins) & (u.seeded == sd)]
    _rep("H4a", "seeded: gamma (abandonment) revise vs propose_next (expect lower)",
         contrast(cell("revise", 1)["gamma_hat"], cell("propose_next", 1)["gamma_hat"], nb), "-")
    _rep("H4a", "seeded: self-Jaccard of consecutive own concepts, revise vs propose_next",
         contrast(cell("revise", 1)["self_jaccard"], cell("propose_next", 1)["self_jaccard"], nb))
    _rep("H4b", "seeded: R0 revise vs propose_next", contrast(cell("revise", 1)["r0_hat"], cell("propose_next", 1)["r0_hat"], nb))
    for ins in ("propose_next", "revise"):
        _rep("H4c", f"{ins}: mean prevalence excl. p0, seeded vs unseeded (excess)",
             contrast(cell(ins, 1)["mean_prevalence_excl_p0"], cell(ins, 0)["mean_prevalence_excl_p0"], nb))
    rows = []
    for (ins, sd), g in u.groupby(["instruction", "seeded"]):
        r = {"instruction": ins, "seeded": sd, "n_teams": len(g),
             "seeding_success": g["seeding_success"].mean() if sd else np.nan}
        for k in ("p_hat", "c_hat", "gamma_hat", "r0_hat", "terminal_prevalence", "mean_prevalence",
                  "terminal_cumulative", "self_jaccard", "terminal_dpp"):
            m, lo, hi = bootstrap_mean(g[k], nb); r[k] = m; r[k + "_lo"] = lo; r[k + "_hi"] = hi
        # pooled R0 from summed counts (less noisy than mean of ratios)
        ns, ne, nr = g["n_inf_exposures_sus"].sum(), g["n_expressing"].sum(), g["n_expressing_atrisk"].sum()
        p = (g["n_adopt_attr"].sum() + 0.5) / (ns + 1) if ns > 0 else np.nan
        c_ = ns / ne if ne > 0 else np.nan
        gm = (g["n_recoveries"].sum() + 0.5) / (nr + 1) if nr > 0 else np.nan
        r0p = p * c_ / gm if np.isfinite(p) and np.isfinite(c_) and np.isfinite(gm) and gm > 0 else np.nan
        r.update({"pooled_p": p, "pooled_c": c_, "pooled_gamma": gm, "pooled_r0": r0p,
                  "teams_r0_ge_1": int((g["r0_hat"] >= 1).sum()),
                  "spontaneous_adoptions": g["n_adopt_spont"].sum(), "attributed_adoptions": g["n_adopt_attr"].sum()})
        rows.append(r)
    tab = pd.DataFrame(rows); tab.to_csv(os.path.join(rd, "D", "table_sis.csv"), index=False)
    gate = tab[(tab.seeded == 1)]
    REPORT.append("\nSIS parameters (seeded teams):\n")
    for _, r in gate.iterrows():
        REPORT.append(f"- **{r['instruction']}**: pooled p={r['pooled_p']:.3f}, c={r['pooled_c']:.2f}, "
                      f"gamma={r['pooled_gamma']:.3f}, **R0={r['pooled_r0']:.2f}** "
                      f"(teams with R0>=1: {r['teams_r0_ge_1']}/{r['n_teams']}; seeding success {r['seeding_success']:.2f}; "
                      f"attributed/spontaneous adoptions {r['attributed_adoptions']}/{r['spontaneous_adoptions']})")
    ok = gate[gate.pooled_r0 >= 1]
    if gate["pooled_r0"].isna().all():
        REPORT.append("\n**GATE**: UNDEFINED - the seeded attribute was never expressed by exposed agents (seeding failed); see the endogenous-contagion section for features that did spread")
    else:
        REPORT.append(f"\n**GATE**: {'PASS - R0 >= 1 under ' + ', '.join(ok['instruction']) if len(ok) else 'FAIL - no instruction reaches R0 >= 1 for the seeded attribute; see the endogenous-contagion section'}")

    fig, axes = plt.subplots(1, 4, figsize=(12, 3))
    for ax, col, ttl, ref in zip(axes, ("gamma_hat", "p_hat", "r0_hat", "self_jaccard"),
                                 ("(a) abandonment rate γ̂", "(b) per-contact transmission p̂", "(c) reproduction number R̂0", "(d) own-concept persistence\n(Jaccard, consecutive rounds)"),
                                 (None, None, 1.0, None)):
        labs, ms, los, his, cols = [], [], [], [], []
        for ins in ("propose_next", "revise"):
            for sd in (0, 1):
                m, lo, hi = bootstrap_mean(cell(ins, sd)[col], nb)
                labs.append(f"{ins}\n{'seeded' if sd else 'no seed'}"); ms.append(m); los.append(lo); his.append(hi)
                cols.append(PAL[ins] if sd else "#BBBBBB")
        _bar_ci(ax, labs, ms, los, his, cols, "", ttl); ax.tick_params(axis="x", labelsize=7)
        if ref is not None:
            ax.axhline(ref, color="r", ls="--", lw=0.8)
    _save(fig, fd, "D_sis")
    rounds = [c for c in u.columns if c.startswith("prev_round")]
    fig, ax = plt.subplots(figsize=(4.5, 3))
    for ins in ("propose_next", "revise"):
        for sd, ls in ((1, "-"), (0, ":")):
            s = cell(ins, sd)[rounds].mean()
            ax.plot(range(1, len(rounds) + 1), s.values, ls=ls, marker="o", ms=3, color=PAL[ins],
                    label=f"{ins}, {'seeded' if sd else 'no seed'}")
    ax.set_xlabel("round"); ax.set_ylabel("attribute prevalence"); ax.set_title("D: prevalence by round"); ax.legend(fontsize=7)
    _save(fig, fd, "D_prevalence")
    # R0 distribution
    fig, ax = plt.subplots(figsize=(4.5, 3))
    for ins in ("propose_next", "revise"):
        v = cell(ins, 1)["r0_hat"].dropna()
        ax.hist(v, bins=12, alpha=0.6, color=PAL[ins], label=ins)
    ax.axvline(1, color="r", ls="--"); ax.set_xlabel("team R̂0"); ax.set_ylabel("teams"); ax.set_title("D: R0 by instruction (seeded)"); ax.legend()
    _save(fig, fd, "D_r0_hist")


# ==========================================================================
def analyze_D2(rd, fd, nb):
    u = _load(rd, "D2")
    if u is None:
        return
    REPORT.append("\n### D2 - convergence vs contagion (revise instruction, no seed)\n")
    REPORT.append("| H | contrast | diff | 95% CI | g | n | verdict |\n|---|---|---|---|---|---|---|")
    cell = lambda m: u[u["mode"] == m]
    for m in ("int3", "int7"):
        if cell(m).empty or cell("nominal").empty:
            continue
        _rep("H6a", f"{m} vs nominal: feature entropy at last round (expect lower)", contrast(cell(m)["entropy_last"], cell("nominal")["entropy_last"], nb), "-")
        _rep("H6a", f"{m} vs nominal: DPP diversity at last round (expect lower)", contrast(cell(m)["dpp_last"], cell("nominal")["dpp_last"], nb), "-")
        _rep("H6a", f"{m} vs nominal: unique features at last round (expect fewer)", contrast(cell(m)["unique_last"], cell("nominal")["unique_last"], nb), "-")
    if not cell("int7").empty and not cell("int3").empty:
        _rep("H6c", "int7 vs int3: feature entropy at last round (expect lower)", contrast(cell("int7")["entropy_last"], cell("int3")["entropy_last"], nb), "-")
    for m in ("nominal", "int3", "int7"):
        if not cell(m).empty:
            _rep("H6a", f"{m}: entropy last round vs round 1 (within-team change)", contrast(cell(m)["entropy_last"], cell(m)["entropy_round1"], nb), "-")
    tab = u.groupby("mode").agg(n=("rep", "size"), entropy_round1=("entropy_round1", "mean"), entropy_last=("entropy_last", "mean"),
                                dpp_round1=("dpp_round1", "mean"), dpp_last=("dpp_last", "mean"),
                                unique_last=("unique_last", "mean"), mean_features_last=("mean_features_last", "mean")).reset_index()
    tab.to_csv(os.path.join(rd, "D2", "table_cells.csv"), index=False)
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 3))
    for ax, col, ttl in zip(axes, ("entropy_last", "dpp_last", "unique_last"),
                            ("(a) feature entropy, last round", "(b) DPP diversity, last round", "(c) unique features, last round")):
        labs, ms, los, his = [], [], [], []
        for m in ("nominal", "int3", "int7"):
            if cell(m).empty:
                continue
            mm, lo, hi = bootstrap_mean(cell(m)[col], nb); labs.append(m); ms.append(mm); los.append(lo); his.append(hi)
        _bar_ci(ax, labs, ms, los, his, [PAL["nominal"], "#B39DDB", PAL["interacting"]][:len(labs)], "", ttl)
        if ms:
            ax.set_ylim(min(los) - 0.1 * abs(min(los)), max(his) + 0.1 * abs(max(his)))
    _save(fig, fd, "D2_convergence")


def analyze_all(cfg, jobs=None):
    global REPORT
    REPORT = ["# Hypothesis report", f"\nmodel: `{cfg.model}`  extractor: `{cfg.extract_model}`  "
              f"embeddings: `{cfg.embed_model}`\n"]
    rd, fd, nb = cfg.results_dir, cfg.figures_dir, cfg.n_boot
    for name, fn in (("calib", analyze_calib), ("study1", analyze_study1), ("E", analyze_E), ("P", analyze_P),
                     ("B", analyze_B), ("C", analyze_C), ("D", analyze_D), ("D2", analyze_D2)):
        if jobs and name not in jobs:
            continue
        try:
            fn(rd, fd, nb)
        except Exception as e:      # noqa: BLE001
            REPORT.append(f"\n[{name}] analysis error: {e!r}")
            print(f"[analyze] {name}: {e!r}")
    from .contagion import endogenous_all
    endogenous_all(cfg, REPORT)
    REPORT.append("\n---\nVerdicts use percentile-bootstrap 95% CIs of the mean difference; g is Hedges' g. "
                  "'SUPPORTED' = CI excludes zero in the predicted direction.")
    with open(os.path.join(rd, "REPORT.md"), "w") as f:
        f.write("\n".join(REPORT) + "\n")
    print(f"[analyze] wrote {os.path.join(rd, 'REPORT.md')} and figures to {fd}/")
