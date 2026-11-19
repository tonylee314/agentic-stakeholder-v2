# CLAUDE.md

Working rules for any AI model session in this repo. What the project is and how to run it: [README.md](README.md).
Research questions: **RQ1** can an agentic system generate faithful, role-specific explanations of SysML models for SE, ME and PM roles.
**RQ2** do role-specific explanations improve comprehension and accuracy on model questions for those roles.

## Rules

- **The template is read-only.** Do not edit `frother/`, `run_all.py`, the study scripts in `slurm/` (everything except
  `slurm/sysml_vllm.sh`) or `README_ARC.md`. SysML Lens only imports the cached client in `frother/llm.py`.
- **Never print or commit `.env`.** It holds API keys and is git-ignored. Read `.env.example` for key names.
- **Run everything from the inner folder.** Two nested folders share the name `frother_gabm-v0.5-arc-full`; the inner one holds `run_sysml.py`.
- **No real ARC model calls without the user's go-ahead.** Test with `python run_sysml.py serve --mock` and `python test_sysml_agents.py`
  (offline, temporary folders). `compare_audiences.py`, `run_model_variant.py` and `run_sysml.py eval` call real models. `run_sysml.py report` without `--mock` calls real models only
  when notes are on (`SYSML_REPORT_NOTES=1` or `--notes`) or the plain-names file for the model is missing (one names call); with notes off and a complete names file it makes no call.
- **UI source is `sysml_agents/web_src`; the built output `sysml_agents/web` is committed.** After a UI change run
  `cd sysml_agents/web_src && npm run build` so `web/` matches the source. Other UI notes, including the Diagrams tab renderer: [sysml_agents/web_src/README.md](sysml_agents/web_src/README.md).
- **The shadcn `nova` preset is on Base UI, not Radix.** Custom triggers take the `render` prop, not `asChild`; toggle groups take `value` as an
  array; `cn` comes from the `cn` package, re-exported by `src/lib/utils.ts`.
- **Caches.** `cache_sysml/` holds model replies keyed by the full request, so after a prompt, persona or mock change an old cached reply can come
  back, and a changed prompt costs fresh calls. Do not delete it casually: it holds real runs and they cost ARC calls to redo.
  `results_sysml/<key>/final.json` is a saved analysis; the key hashes the file, backend, models, threshold and `PIPELINE_VERSION`. Delete one
  result folder to force a rebuild. Leave `results_sysml/eval` and `results_sysml/compare` alone; they are study output.
- **Docs.** Each fact lives in one file; the link map is in README.md. Plain direct sentences, no em dashes.

## Where each concern lives

- `run_sysml.py`: CLI (`check`, `serve`, `analyze`, `parse`, `eval`, `report`). `serve_hosted.py`: server on the hosted API only.
- `sysml_agents/config.py`: `.env` to settings. `parser.py`: SysML v2 textual parser to `ModelIndex` (ground truth, no model).
- `agents/`: the four pillar specs and `base.py` (prompt, JSON parsing, `call_json`).
- `validate.py`: gate 1, automatic score and id grounding. `validator.py`: gate 2, the validator agent and parser arbitration.
- `synthesizer.py`: merge of validated pillars, and the on-demand stakeholder explanation (`explain`). `READER_BASELINE` is the one
  reader description every prompt uses; there is no experience level.
- `pipeline.py`: parallel pillars, validator rounds, selective redo, run budget, saved results, `events.jsonl`.
- `prompting.py`: shared system message and file prefix. `views_text.py`: text views for agents. `views.py`: GUI table data, the graphs behind the Final Report figures, rule checks.
  `diagrams.py`: the nine SysML diagram specs and the diagram catalog, from the parser with no model call (`docs/DIAGRAMS.md`).
- `claims.py`: claim-by-claim fact check of Guide answers. `evalset.py`: questions with exact answers, quiz options. `evaluate.py`: eval harness.
- `report.py`: the per-role Final Report: parser helpers, the optional short model notes and their checks (setting `report_notes`, env `SYSML_REPORT_NOTES`, off by default), `build_report`, Markdown export (contract: `docs/REPORT_SPEC.md`).
  `report_facts.py`: the facts dictionary the templates read (no model call). `report_names.py`: plain names (override file, one model call, rule).
  `report_render.py`: sandboxed Jinja2, the `tracker`, the parser of the rendered text. `report_figures.py`: the figure graphs.
  `report_docx.py`: the Word export (`POST /api/report/docx`, `run_sysml.py report --docx`).
  `report_templates/`: one editable template per role, `_macros.j2`, `names/<model>.json`, `assets/` (logo) and a README (the sentences and the title block live here, not in Python).
- `quiz_explain.py`: the Quiz's one optional model call. `personas.py` and `personas/*.md`: audiences and explanation guidance.
- `mock.py`: offline fake model. `server.py`: FastAPI and Server-Sent Events, serves `web/`, including `/api/diagrams`.
- `sysml_agents/web_src/src/components/diagram/` and `views/diagrams.tsx`: the Diagrams tab (ELK layout, SVG shapes); how to add a shape or type is in `web_src/README.md`.
- `compare_audiences.py`, `run_model_variant.py`, `build_comparison_docs.py`: comparison runs and the documents built from them.
- `make_quiz_sets.py`: freezes the matched quiz sets for the pilot study (no model call; see `docs/STUDY_PROTOCOL.md`).
- `test_sysml_agents.py`: offline tests. `examples/`: `Fischertechnik.sysml` and `lawnmowerPackage.sysml` (advisor-approved models, load them unchanged) and `milk_frother.sysml`.
  `tests_fixtures/`: test-only models (`delivery_drone.sysml`, `order_sequence.sysml`) and `milk_frother_parse_snapshot.json`; not shown in the app.
