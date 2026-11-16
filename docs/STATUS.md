# SysML Lens: status

As of 2026-11-16. Read this first when resuming. How the system works: [ARCHITECTURE.md](ARCHITECTURE.md). Setup: [README.md](../README.md).

## Current state

- **Pipeline:** parser, four pillar agents, validator, synthesizer, selective redo, saved results and the stakeholder guide all work.
  The offline tests in `test_sysml_agents.py` pass (checked 2026-11-16).
- **GUI:** React + shadcn/ui, built output committed. Earlier sessions checked it in a browser against the mock backend: upload, live
  progress, every view, Inspector, Guide, fact-check panel, assumptions block, the full quiz flow, theme toggle, confirm-on-new-file,
  reopening a result from the URL, and phone width.
- **Personas:** `mechanical.md`, `pm.md` and `se.md` all have real content. `mechanical.md` also has a "How to explain to this person"
  section; the other two do not. Their `report_sections` hold the version 2 section ids in each role's order (2026-11-16); the
  fallback lists in `personas.py` still hold the version 1 ids.
- **Models:** the hosted API works with `gpt-oss-120b` pillars and a `claude-on-arc` validator. `claude-on-arc` also works as a pillar
  model (all agents passed). The cluster path (Qwen2.5-14B under `ai4mbse`) is in [ARC_SETUP.md](ARC_SETUP.md).
- **Final Report:** version 2 backend done 2026-11-16 (templates, `report_facts.py`, `report_names.py`, `report_render.py`, `report_figures.py`;
  `POST /api/report` and `python run_sysml.py report` return the version 2 JSON). The UI for version 2 is in progress: the built UI
  (`sysml_agents/web`, from the 2026-11-15 sources) still expects the version 1 JSON and does not show version 2 yet.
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
3. **A user-supplied `.sysml` file** other than the two examples. The GUI lists anything the parser could not read.
4. **Task walkthroughs with real people** (one ME, one PM, one SE): [TASK_WALKTHROUGHS.md](TASK_WALKTHROUGHS.md). The tool has not been
   tested with real users yet.
5. **Open usability items:** graph nodes are not keyboard reachable and answers cannot be copied or exported (audit items 10 and 11 in
   [TASK_WALKTHROUGHS.md](TASK_WALKTHROUGHS.md)); there is no visible re-run button (only a new upload, or `analyze --fresh` on the CLI).
6. **The synthesizer's own output gets no validator pass.** It gets the automatic check with one retry.
7. **Final report, not yet checked:** a real print dialog (the print rules were checked by applying them on screen, so page breaks and
   repeated table headers are untested); a report built by a real model (only the mock was used, so the wait and the claim-check
   wording are untested); a screen reader; the `prefers-reduced-motion` setting (the rules are in `index.css`, not exercised).
8. **Final report, ids in the body:** table rows carry an "Open in Inspector" column built from each row's `ids` (the backend gives ids per
   row, not per cell). Text blocks carry ids too, but only the "About this report" table shows them as buttons; the numbered next
   actions do not. Decide whether the next actions should open the Inspector.
9. **Final report, first open costs model calls:** a report is requested when its tab first shows for an audience, so opening a new analysis
   on a real model starts that audience's calls (version 2: 2 per audience with a complete names file, plus one shared plain-name call per
   model without one). Items 7 and 8 describe the built version 1 UI and must be rechecked after the version 2 rebuild.
10. **Quiz fit with the version 2 report (researcher decides):** checked 2026-11-16, see "Quiz fit with the version 2 report" in
    [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 3. Of 30 questions, 26 are answerable from the report body. Not answerable from the
    project manager report: questions 1, 5 and 8 (the requirement-limit values; the report carries no limits). Mechanical engineer
    question 10 was weak and is now in the body (the template names the port type); systems engineer question 7 is answerable only
    from appendix table C and Figure 4. `study_sets/` is unchanged. Replace the three project manager questions or tell participants
    to use the Requirements tab, then redraw with a new recorded seed if any question changes.

## Planned next (approved)

1. **Rewrite the persona files as short explanation guidance** instead of job descriptions.
2. **Pilot study** per [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md): the milk frother in Cameo (before) and in SysML Lens (after), one participant per role.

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
