"""E — assimilation versus contrast (does exposure copy or repel, by facet?).

Solo agents, no memory, one exemplar (or none). The exemplar is always the
same base concept plus an integrated heater (a rare, peripheral feature) and
differs only in its MECHANISM sentence:
    common  = rotating whisk           (the model's own default, ~57% baseline)
    rare    = venturi air-injection    (~0% baseline)
crossed with FRAMING of where the exemplar came from:
    prior     = "a designer who worked on it before you"
    teammate  = "your teammate has just proposed"
    reference = "retrieved from a design database"
plus an unexposed baseline cell. Unit = one generation.

For every feature in the exemplar we measure exposed rate minus baseline.
  H5a contrast:     seeing the COMMON mechanism lowers its use below baseline
  H5b assimilation: seeing the RARE mechanism raises its use above baseline
  H5c peripheral:   the heater (rare, non-core) is copied under both exemplars
  H5d framing:      contrast is strongest under 'prior', weakest under 'teammate'
"""
from __future__ import annotations

from ..schema import EXAMPLE_HEADERS, stimulus
from ..session import seed_of
from ..store import JobStore

JOB = "E"
MECHS = {"common": None, "rare": "aerator_nozzle"}
PERIPHERAL = "integrated_heating"
FRAMINGS = ("prior", "teammate", "reference")
# every feature the exemplars carry, for per-feature tracking
TRACKED = ("whisk_coil", "aerator_nozzle", "battery_motor", "stainless_steel",
           "integrated_heating", "one_touch_auto")


def exemplar(mech: str) -> str:
    attrs = [PERIPHERAL] + ([MECHS[mech]] if MECHS[mech] else [])
    return stimulus(0, attrs)


def _unit(sess, store, key, mech, framing, rep):
    blocks = []
    if mech != "none":
        blocks = [EXAMPLE_HEADERS[framing] + "\n" + exemplar(mech)]
    c = sess.generate(brief="neutral", blocks=blocks,
                      seed=seed_of(sess.cfg.master_seed, JOB, mech, framing, rep))
    row = {"job": JOB, "mechanism_shown": mech, "framing": framing, "rep": rep,
           **{f"has_{f}": int(f in c["features"]) for f in TRACKED},
           "n_features": len(c["features"]), "features": c["features"],
           "title": c["title"], "description": c["description"], "rationale": c["rationale"]}
    store.commit(key, row, [dict(row, unit=key)])


def run(sess, cfg):
    store = JobStore(cfg.results_dir, JOB)
    keys, spec = [], {}
    for rep in range(cfg.e_baseline_reps):
        k = f"none|none|{rep}"; keys.append(k); spec[k] = ("none", "none", rep)
    for mech in ("common", "rare"):
        for fr in FRAMINGS:
            for rep in range(cfg.e_reps):
                k = f"{mech}|{fr}|{rep}"; keys.append(k); spec[k] = (mech, fr, rep)
    store.run_units(keys, lambda k: _unit(sess, store, k, *spec[k]), cfg.workers)
