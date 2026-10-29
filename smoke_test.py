#!/usr/bin/env python3
"""End-to-end check with a fake LLM (no Ollama needed). ~1 minute.
Runs every job at tiny size into results_smoke/, then the analysis."""
import shutil, sys
from frother.config import Config
from frother.session import Session
from frother.analyze import analyze_all
from frother.jobs import calib, study1, chains, teams, pilot_d, assimilation, teams_dynamics, permission
from frother.rescore import rescore_all

cfg = Config(backend="mock", results_dir="results_smoke", figures_dir="figures_smoke",
             cache_dir="cache_smoke").quick().resolve()
for d in (cfg.results_dir, cfg.figures_dir, cfg.cache_dir):
    shutil.rmtree(d, ignore_errors=True)
cfg.resolve()
sess = Session(cfg)
for name, job in (("calib", calib), ("study1", study1), ("E", assimilation), ("P", permission), ("B", chains), ("C", teams), ("D", pilot_d), ("D2", teams_dynamics)):
    print(f"--- {name}")
    job.run(sess, cfg)
analyze_all(cfg)
print("--- rescore")
rescore_all(sess, cfg)
analyze_all(cfg)
import os
need = ["results_smoke/calib/units.csv", "results_smoke/study1/units.csv", "results_smoke/B/units.csv",
        "results_smoke/C/units.csv", "results_smoke/D/units.csv", "results_smoke/REPORT.md",
        "figures_smoke/study1_fixation.png", "figures_smoke/B_chains.png", "figures_smoke/C_teams.png",
        "figures_smoke/D_sis.png", "results_smoke/E/units.csv", "figures_smoke/E_assimilation_contrast.png",
        "results_smoke/calib/wild_precision.csv", "results_smoke/D/units.before_rescore.csv",
        "results_smoke/D2/units.csv", "figures_smoke/D2_convergence.png", "figures_smoke/D_endogenous_trajectories.png",
        "results_smoke/D/table_endogenous_D.csv", "results_smoke/P/units.csv", "figures_smoke/P_permission.png"]
missing = [p for p in need if not os.path.exists(p)]
print("\nSMOKE TEST:", "PASS" if not missing else f"FAIL, missing {missing}")
sys.exit(1 if missing else 0)
