# SysML Lens: status

As of 2026-11-27. Read this first when resuming. How the system works: [ARCHITECTURE.md](ARCHITECTURE.md). Setup: [README.md](../README.md).

## Current state

- **Pipeline:** parser, four pillar agents, validator, synthesizer, selective redo, saved results and the stakeholder guide all work.
  The 113 offline tests in `test_sysml_agents.py` pass (checked 2026-11-27).
- **GUI:** React + shadcn/ui, built output committed. Earlier sessions checked it in a browser against the mock backend: upload, live
  progress, every view that existed then (Structure, Requirements, Behavior and Packages, now replaced by the Diagrams tab), Inspector,
  Guide, fact-check panel, assumptions block, the full quiz flow, theme toggle, confirm-on-new-file, reopening a result from the URL,
  and phone width. The tabs are Overview, Diagrams, Source and Final report. For the Diagrams tab and the three example models, this
  file records only the offline tests; no browser pass on all three models, both themes and phone width is recorded here yet.
- **Diagrams (branch `sysml-nine-diagrams`, 2026-11-17, not committed):** the nine SysML diagrams in Cameo notation, built from the
  parser with no model call. Spec, catalog, notation and known gaps: [DIAGRAMS.md](DIAGRAMS.md). Parser fixes for connection ends,
  `redefines`, `first start` and `then done` nodes, bare comments, transition effects and messages; new rule checks for the
  Fischertechnik slips. Examples are now `Fischertechnik.sysml`, `lawnmowerPackage.sysml` and `milk_frother.sysml`; the drone is in
  `tests_fixtures/`.
- **Final report figures (2026-11-17, not committed):** the nine figures are now Cameo-style diagram specs with plain names, drawn by the Diagrams tab
  renderer into a light and a dark PNG ([REPORT_SPEC.md](REPORT_SPEC.md) section 6, [web_src/README.md](../sysml_agents/web_src/README.md)). Cytoscape, dagre and
  fcose are removed. The main JS file is 658.66 kB (it was 1,233.07 kB). Checked in a browser on the mock backend: the milk frother for all three roles (7, 6 and 8
  figures), light and dark PNGs, a 320 px width for one role, the Word file (the figures are embedded), and the Fischertechnik and lawnmower reports. Not checked: a
  real print preview or PDF, and Safari or Firefox.
- **Personas:** `mechanical.md`, `pm.md` and `se.md` all have real content. `mechanical.md` also has a "How to explain to this person"
  section; the other two do not. Their `report_sections` hold the version 2 section ids in each role's order (2026-11-16); the
  fallback lists in `personas.py` still hold the version 1 ids.
- **Models:** the hosted API works with `gpt-oss-120b` pillars and a `claude-on-arc` validator. `claude-on-arc` also works as a pillar
  model (all agents passed). The cluster path (Qwen2.5-14B under `ai4mbse`) is in [ARC_SETUP.md](ARC_SETUP.md).
- **Final report:** version 3 backend done 2026-11-16 ([REPORT_SPEC.md](REPORT_SPEC.md)). No model-written text by default (with a complete
  names file: 0 calls, identical every run); `SYSML_REPORT_NOTES=1` or `--notes` turns on the notes and their fact check for the RQ1
  test. Title block, names table without a source column, Word export (`report_docx.py`, `POST /api/report/docx`, `--docx`).
  10 new offline tests. Section 1 of every role report is now a detailed executive summary and the package figure is the last
  figure, in a new last body section "Model organization" (2026-11-19, backend and templates done; the built UI is not rechecked for it).
  After pilot feedback (2026-11-27): section 1 is two short paragraphs plus a Terms table, each body section opens with a shaded
  "Key points" box, and the mechanical and systems engineer reports set equations apart, numbered, with a "where" list that explains
  units and constants from the names file ([REPORT_SPEC.md](REPORT_SPEC.md) section 16). Backend, templates, Word and Markdown export
  done and tested; the UI source is changed but `sysml_agents/web` is not rebuilt (no Node.js on the machine used; see to-do 15).
  **UI part in progress, checked later:** the whitepaper-style sheet, print rules and "Download Word" button
  are being built and are not verified. Until the UI is rebuilt, the built UI (`sysml_agents/web`) does not match version 3.
- **Experience level:** removed everywhere on 2026-11-15. The Python side has one `READER_BASELINE` (`/api/explain` ignores a `level`
  field; `/api/personas` returns `levels: []`) and the top bar has only the "I am a" menu.

## Open to-dos

1. **Prefix cache: measured once, no baseline.** On job 714654 (Qwen2.5-14B, vLLM), after two fresh analyses (delivery drone, milk frother;
   about 10 cluster requests), vLLM reported `Prefix cache hit rate: 29.2%`, so prefix caching is on and the shared prefix is reused.
   There is no before/after number, because the old prompts were never measured. The four pillar calls start together, so they cannot
   reuse each other's prefix; the synthesizer call can. A possible step is one 1-token warm-up request with the shared prefix before the
   four pillars, so three of them hit the cache. It only helps on a self-hosted vLLM and costs one extra call. Not built.
2. **Larger-file evaluation.** The evaluation below used two small files. Test a model over about 24,000 characters, and the cluster's
   smaller model, where the text views may matter more. Use more than 30 questions (`--n`).
3. **A user-supplied `.sysml` file** other than the three examples. The GUI lists anything the parser could not read.
4. **Task walkthroughs with real people** (one ME, one PM, one SE): [TASK_WALKTHROUGHS.md](TASK_WALKTHROUGHS.md). The tool has not been
   tested with real users yet.
5. **Open usability items:** answers cannot be copied or exported (audit item 11 in [TASK_WALKTHROUGHS.md](TASK_WALKTHROUGHS.md)); there is
   no visible re-run button (only a new upload, or `analyze --fresh` on the CLI). Diagram elements can be reached with Tab and
   opened with Enter or Space (audit item 10), but this has not been tested with a screen reader.
6. **The synthesizer's own output gets no validator pass.** It gets the automatic check with one retry.
7. **Final report, not yet checked:** a real print dialog (the print rules were checked by applying them on screen, so page breaks and
   repeated table headers are untested); a report built by a real model (only the mock was used, so the wait and the claim-check
   wording are untested); a screen reader; the `prefers-reduced-motion` setting (the rules are in `index.css`, not exercised).
8. **Final report, ids in the body:** table rows carry an "Open in Inspector" column built from each row's `ids` (the backend gives ids per
   row, not per cell). Text blocks carry ids too, but only the "About this report" table shows them as buttons; the numbered next
   actions do not. Decide whether the next actions should open the Inspector.
9. **Final report, first open costs model calls:** a report is requested when its tab first shows for an audience. Version 3 with notes off
   makes no call with a complete names file (one shared plain-name call per model without one); with notes on, 2 per audience.
   Items 7 and 8 describe the built version 1 UI and must be rechecked after the UI rebuild.
10. **Quiz fit with the version 3 report:** re-checked 2026-11-27 against the pilot-feedback reports, see "Quiz fit with the version 3
    report (executive summary)" in [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 3. All 30 questions are now answerable from the report body
    (systems engineer question 7 moved from Appendix to Body: the systems engineer structure section now names each part's definition).
    Section 1 alone states 5 of 30 answers (25 before), so limitation 7 is much weaker. Watch points: mechanical engineer question 4 (the
    expression is shown typeset in the body, as written only in Figure 4 alt text and appendix table D) and question 1 (the "where" entry
    "mass: mass of milk heated, kg"). `study_sets/` is unchanged; the researcher decides whether to keep project manager questions 1, 5 and 8.
11. **Final Report version 3, checks for the researcher.** Open one .docx in Word and one printed PDF and confirm the layout (margins,
    table header shading, captions, logo, running header, footer). The UI build is pending verification. The footer total shows
    "of 1" in viewers that never recalculate the page-count field (Word recalculates). RQ1 notes need a run with the switch on
    (`--notes`), since the default reports hold none. Notes are off by default because of two observations from the first real
    run: the model-written lead had a long technical path and one wrong package count ("seven packages" where the parser finds six
    including the root), and the fact check summary does not keep per-claim flags.
12. **Diagrams, known gaps** (listed in [DIAGRAMS.md](DIAGRAMS.md)): no ACT swimlanes or `perform`, SD order is source order and
    lifeline heads lack types, no shipped model has a sequence diagram, REQ derive and refine only for tagged dependencies, STM
    block-style effects, UC `include use case X` placeholder, PAR parameter order. If the advisor wants the missing diagram types for
    the two approved models, add requirements, states and so on to copies of the files and ask for approval again.
13. **Study model (decided 2026-11-18):** `examples/milk_frother.sysml` stays the study model (8 of 9 diagram types; the plain-names
    file, the quiz and the Wizard of Oz reports stay as they are). The baseline condition is the Diagrams tab only, not a Cameo model
    ([STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 1). Still to do for the pilot: fill in Appendix A of the protocol by looking at the
    screen (the "Checked" column), and the facilitator logs the Diagrams list entries opened by hand, because the tool keeps no log.
14. **CATIA reference model (optional, by hand):** A private build guide (kept outside the repo) describes how to rebuild the frother in
    CATIA Magic (Cameo) 2024x as a reference for the advisor and a possible external baseline for a follow-up study. It was written without
    running CATIA, and the model has not been built. It is not needed for the pilot.
15. **Rebuild the UI for the 2026-11-27 report changes:** on a machine with Node.js run `cd sysml_agents/web_src && npm install && npm run build`
    (adds `katex` and `@types/katex`, which updates `package-lock.json`), then check the Final report tab in a browser: the Terms table in
    section 1, the shaded Key points boxes, the numbered equations (mechanical engineer and systems engineer) and the printed page.
16. **Equation constants (researcher confirms):** `names/milk_frother.json` explains 3900 as the specific heat of milk. The meanings of 1
    (volume ratio before frothing), 0.0004 (foam gained per whisk revolution) and 60 (seconds per minute) and all units are the
    researcher's reading of the formulas; the model gives no source.

## Planned next (approved)

1. **Rewrite the persona files as short explanation guidance** instead of job descriptions.
2. **Pilot study** per [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md): the milk frother in the SysML Lens Diagrams tab only (before) and in the same tab plus the role's Final Report (after), one participant per role.

## Results so far

**Evaluation** (`run_sysml.py eval`, hosted `claude-on-arc`; strict / lenient accuracy, where lenient also credits a correct written
answer whose cited ids were wrong):

| file (questions) | raw file | views only | both |
|---|---|---|---|
| milk frother (30) | 0.96 / 1.00 | 0.73 / 0.97 | 0.88 / 0.97 |
| delivery drone (29) | 0.94 / 1.00 | 0.93 / 1.00 | 0.92 / 1.00 |

The text views carry the same information as the raw file but did **not** raise accuracy, because both example files are small enough
to read whole (sysml-bench's gain was measured on larger models). The strict drop for views on the frother was mostly id citation. One
question moves a score about 3 points. Those runs drew from a pool of 36 questions for the frother and 29 for the drone. On 2026-11-15 three structure kinds were added (`port_of`,
`crosses`, `unconnected`) and `connected` and `contains` were widened, so newer eval runs pick a different mix and are not item-for-item
comparable with the numbers above. Existing question ids did not change. Qwen2.5-14B on the
cluster scored 0.15 under all three conditions on 20 frother questions; the cause was not investigated.

**Real run through the React UI** (hosted API, pillars `gpt-oss-120b`, validator `claude-on-arc`): the milk frother ended 4 of 4
validated. The validator raised real problems (an added unit on the HeatingEnergy equation, "supplies voltage" for an input port, a use
case linked to an activity the file never links, an invented stop button); its minor notes are mostly wording nitpicks. A Guide answer
then showed "Fact check 14/14 claims supported" and its content matched the parser facts. Round 3 of that first run failed with a
hosted-API error; re-uploading recovered it with 2 new calls (9 cached).

**Planted-error test** (7 errors planted in the real outputs: an invented connection, an invented temperature, a wrong Jug description, a
false satisfied-and-verified status, an invented noise requirement, an invented transition, a wrong state description). With
`claude-on-arc` as validator all 7 were reported, 6 as major errors. The reversed transition was downgraded by the parser's arbitration,
which is the bug fixed in the fourth session. With the pillars' own model as validator, the invented connection and the false status
were caught but the wrong Jug description was missed. Keep `claude-on-arc` as validator.

## Changelog

- **2026-11-27 (Final Report: pilot feedback):** executive summary cut to two high-level paragraphs per role plus a Terms table (every term
  the report uses; two-pass render, no model call). Shaded "Key points" box (one to four bullets of counts and gaps) at the start of every
  body section. Display equations in the mechanical and systems engineer analysis sections: typeset, numbered at the right, cited as
  "Eq. (n)", with a "where" list; new `equations` block in the names file for units and the meaning of numbers, checked into
  `checks.equation_notes_violations`. Word export writes Office math and shaded key points; Markdown writes `$$ ... \tag{n} $$`.
  Unused section 1 macros removed. The systems engineer's "model describes itself" sentence moved to Model organization. Samples
  regenerated; 6 new offline tests. UI source updated (KaTeX), `web/` not rebuilt. REPORT_SPEC section 16.

- **2026-11-19 (Final Report: executive summary, docs):** section 1 of all three role reports is now "Executive summary" (detailed prose: bottom
  line, findings for the role, what each later section covers, largest gaps; no sentence about the report or the file; parts named with their
  definition, "power base (base, defined as PowerBase)"). The package paragraph and figure moved to a new last body section 8, "Model
  organization" (they cannot sit in the appendix, because `Appendix()` in `report.tsx` renders only tables), so the package figure is now the
  last figure (Figure 6, 7 and 8 for project manager, mechanical engineer and systems engineer). The project manager body is about 1,290 words
  and the test limit is 1,400 words (the 900-word target is dropped). New shared macros in `_macros.j2`. `REPORT_SPEC.md`, the templates README,
  the three samples, the quiz-fit tables in `STUDY_PROTOCOL.md` (version 3, executive summary: 29 of 30 in the body, no question worse) and
  `ARCHITECTURE.md` updated. 107 offline tests pass. Also repaired five rows of the facts table in `REPORT_SPEC.md` (`parts`, `connections`, `flows`,
  `modes`, `equations`) and four rows of its appendix table that held figure text. Not committed; the built UI was not rechecked.

- **2026-11-18 (study baseline changed, docs only):** the "before" condition of the pilot is now the SysML Lens Diagrams tab only (nine
  diagram types in Cameo notation, the frother has eight), with the Overview tab and the side panel closed, in place of a Cameo model.
  The "after" condition is the same tab plus the role Final Report. [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) is updated (RQ2 wording, design,
  session script, rules, logging, SF3 and O7 wording, limitations, checklist, and Appendix A, now the check of the diagrams against the
  file). A CATIA build guide was written as a private reference, kept outside the repo. Study model, quiz and reports unchanged. No code change in this entry.

- **2026-11-17 (nine SysML diagrams):** the Structure, Requirements, Behavior and Packages tabs are replaced by one **Diagrams** tab with
  REQ, UC, ACT, SD, STM, BDD, IBD, PAR and PKG in Cameo notation (`sysml_agents/diagrams.py`, the two `/api/diagrams` endpoints,
  `web_src/src/components/diagram/`, ELK as a lazy chunk). The requirement trace table and the package tree are entries in the
  list. Parser fixes and new rule checks (see [DIAGRAMS.md](DIAGRAMS.md)); `guess_soi` handles usage-only models; `GET /api/examples`
  returns `{file, label}`. Fischertechnik and lawnmower examples added unchanged, `delivery_drone.sysml` moved to `tests_fixtures/`
  with the sequence fixture and the frother parse snapshot. 97 offline tests pass. `PIPELINE_VERSION` stays 4. Not committed.

- **2026-11-16 (Final Report version 3):** model-written notes are off by default (`SYSML_REPORT_NOTES`, `--notes`); with notes on, `A::B::C`
  paths in notes are replaced by plain names (`checks.paths_replaced`). Title block (`front` macro, header fields `title`, `subtitle`,
  `role_line`, `role`, `meta_line`); header line and About table mention notes only when they exist; the names table lost its source
  column. Word export `report_docx.py` (adapted from the MIT-licensed nathan-whitepaper skill), `POST /api/report/docx`, `--docx`.
  10 new tests. Docs and the three samples in `docs/report_samples/` updated. UI part in progress, checked later.

- **2026-11-16 (study documents for Final Report version 2):** `STUDY_PROTOCOL.md` describes the version 2 report, has the RQ1 measures on
  the version 2 fields, a debrief question on figures, two new limitations and the quiz-fit tables. Personas' `report_sections` and the
  one persona test updated; `TASK_WALKTHROUGHS.md` uses the version 2 section names.
- **2026-11-16 (Final Report version 2, backend):** the report is now template text filled with parser facts: three Jinja2 templates, a facts
  dictionary, plain names (override file, one cached call, rule), eight figure graphs, short model notes with the old checks, and the
  version 2 JSON and Markdown. Version 1 section builders and renderer deleted. Jinja2 added to `requirements_sysml.txt`. The three trims
  approved on the samples are applied (REPORT_SPEC section 13). `docs/report_samples/` holds real mock output. The UI is not rebuilt yet.
- **2026-11-15 (UI for the Final Report):** the **Final report** tab is first and the default. It shows one report per audience (cached
  per audience, with a skeleton while loading and a Retry on error), a table of contents, Markdown download and print to PDF with a
  print stylesheet. The Overview header no longer shows element, relation and model-call counts; they moved to the validation details.
  After a clean run the strip and validation panel fold into one status line. The experience dropdown is gone from the top bar.
- **2026-11-15 (backend for the Final Report):** `report.py` builds the per-role report (parser tables, one narrative call, claim check,
  Markdown); `POST /api/report` and `run_sysml.py report` expose it; the mock answers `TASK: report`; personas carry `report_sections`.
  The experience level is gone from `synthesizer.py`, `server.py` and the comparison scripts. `PIPELINE_VERSION` is unchanged (the saved
  analysis format did not change). 54 offline tests pass. UI part in progress.
- **2026-11-15:** documentation split into `README.md`, `CLAUDE.md` and `docs/`; study instruments moved out of the walkthrough file to
  `STUDY_PROTOCOL.md`; the old `README_SYSML.md` removed.
- **Fourth session (by 2026-10-29):** pillars the validator never judged are labeled **unchecked**, not validated, and are kept out of the
  synthesizer's and the Guide's context. Large files: a 2 MB file took about 2 minutes to parse and now takes about 5 seconds, and
  parsing runs off the server's event loop. Direction-aware arbitration. `web_legacy/` deleted. Validator failures fixed (the earlier 413
  errors and "malformed JSON" were the hosted API cutting a long validator reply short): minor notes capped, one automatic retry; the
  planted-error test still reported all 7 errors, in half the time (23 s against 43 s). First real run and planted-error test (above).
- **Third session (2026-10-28):** literature-driven upgrades (the table in [ARCHITECTURE.md](ARCHITECTURE.md)): text views, shared prompt
  prefix, run budget, event log, prompt-injection check, claim-by-claim fact check, the eval harness and the Quiz. A code review followed.
  Its fixes: the budget counts each run's own calls; a degraded saved result is recomputed on re-upload; negated or wrong-kind claims
  are no longer overruled by the parser; percent values are flagged; malformed validator replies and list-valued answers no longer
  crash; the parser's id cache is thread-safe; the validator's notes survive a failed automatic check. 24 tests passed then.
- **Sessions 1 and 2 (before 2026-10-28; undated in the old notes):** parser, pillar agents, validator, synthesizer, selective redo,
  saved results and the stakeholder guide; the GUI rebuilt in React + shadcn/ui; personas as markdown files; a human-centered-design pass
  (interface audit and three task scripts); the first cluster run with Qwen2.5-14B; the hosted API.
