# SysML Lens: architecture

How the pipeline, the validation gates, the GUI and the personas work today. For setup see [README.md](../README.md); for what is
done and what is planned see [STATUS.md](STATUS.md). A 16:9 version of the pipeline diagram for slides is `docs/architecture.svg`.

## Pipeline

```
            .sysml file
                │
          parser.py  ── ground-truth index of elements & relations (no LLM)
                │
   ┌────────────┼────────────┬─────────────┐   in parallel, one LLM call each
Requirements  Structure    Behavior      Packages
   │   (BDD, IBD,        (use case,    (organization,
   │   parametrics)      activity,      reading order)
   │                     state, seq.)
   └── gate 1, free (validate.py): ids exist, key elements covered, fields filled; score >= threshold
                        │            a failing pillar is redone alone, with feedback
                        ▼
              Validator agent (1 call, ideally a different model): reads the original file next to
              all four outputs and rejects claims the source does not support
                        │            a rejected pillar is redone alone with the validator's notes
                        ▼
              Synthesizer (1 call): collects the validated outputs + the original file for traceability
                        ▼
              web GUI  ── stakeholder questions on demand (cached)
```

Agents: 4 pillar agents, 1 validator, 1 synthesizer. A clean run on a typical file uses **6 LLM calls**, plus 1 per redo (and 1
validator re-check per round of redos), and 2 per new stakeholder question (the answer, plus its fact check; `CLAIM_CHECK=0` makes it 1).

**Run budget.** `RUN_MAX_CALLS` and `RUN_TIMEOUT_S` (defaults in the README settings table) limit one analysis. The budget counts pillar
and validator calls, cached replies included, so a rerun is limited the same way. The synthesizer's calls (at most 2) are not counted.
When the budget runs out, redos and validator rounds stop; pillars that never passed gate 1 show as unvalidated and pillars the validator
did not get to judge show as unchecked (labels below). Every run writes an event log to
`results_sysml/<key>/events.jsonl`.

**Saved results.** A finished analysis is saved as `results_sysml/<key>/final.json`, so re-uploading the same file loads it instantly.
A degraded saved result (budget hit, validator unreachable, or a pillar not validated) is recomputed on re-upload instead of replayed;
the model replies stay cached, so only the missing calls are new.

**Model tiering.** The pillars make most of the calls, so a cheaper model there and a stronger one for `ARC_LLM_SYNTH_MODEL` and
`ARC_LLM_VALIDATOR_MODEL` keeps cost down where errors are caught (iDesignGPT used the same split).

## How validation works

Every pillar must clear **two gates** before the synthesizer sees it.

**Gate 1: automatic checks (free).** Each answer is scored against the parsed model:

```
score = 0.5 × grounding     every element id the agent cites must exist in the file
      + 0.4 × coverage      share of that pillar's key elements it explained
      + 0.1 × completeness  required fields (summary, pillar details) present
```

Below `PASS_THRESHOLD` the pillar is called again with a message listing the ids it invented and the elements it missed (a new
seed, so the cache never replays the failed answer). Gate 1 proves an answer is well formed and grounded; it cannot tell whether an
explanation is *true*. Elements and relations that cite ids the model does not contain are dropped from the accepted output.

**Gate 2: the validator agent (one call for all pillars).** It reads the original file, the parser's relation list and per-element
facts next to the four outputs, and returns a verdict per pillar with specific issues. Only **major** issues (a claim the source
contradicts or does not support) cause a redo; minor wording issues never do. The parser is ground truth for whether a relation
exists, so a complaint about a relation the parser found is overruled (kept, but downgraded to minor). The check is direction-aware:
a complaint about a reversed transition or satisfy link is not overruled. A rejected pillar is redone alone with the validator's notes,
then re-checked; passed pillars are never re-run. The validator's prompt caps its minor notes (2 per pillar, short) so the hosted API
does not cut the reply off, and a failed or unusable reply gets one automatic second try after 15 s.

**Pillar labels.** After `MAX_REDO` redos a pillar that is still rejected keeps its best attempt and is **unvalidated** (the validation
line says "not accepted"). A pillar that passed gate 1 but that the validator never judged (outage, budget, omitted from its reply) is
**unchecked**. The GUI shows both with a warning banner. The synthesizer and the stakeholder explanations use only **validated**
pillars. If both validator tries fail, the pillars stay unchecked and re-uploading the file retries.

The synthesizer gets only the validated outputs plus the original file. Its own output gets the automatic check with one retry at most,
and no validator pass. Rule-based checks also run on the parsed model: requirements nothing satisfies or verifies, ports that are never
connected, states that are never entered or have no way out, parser notes, and text that reads like an instruction to an AI. For models
with slips in their connections they also report a connection from an `in` port to an `out` port, the same connection written twice,
connected ports whose types do not match, a feature named like a type but with no type, and a top-level part nothing uses. The
system-of-interest guess (`guess_soi`) also handles models with part usages and no part definitions.

The validator is an LLM and can be wrong in both directions, so it should run on a different model than the pillars, which then do not
share its blind spots. That is why `ARC_LLM_VALIDATOR_MODEL` exists; measured results are in [STATUS.md](STATUS.md).

## What the research changed

| change | where | source |
|---|---|---|
| Agents get **pre-rendered text views** (trace table, decomposition and connections, state tables, package tree) with ids on every line, instead of only raw element lists | `views_text.py` | sysml-bench (Dunn 2026): rendered views raised explanation accuracy from 0.56 to 0.89; graph/retrieval tools did not help |
| **One shared system message and file prefix** for every agent, then the agent-specific part. vLLM's prefix cache can reuse the file across all calls | `prompting.py` | efficiency; Massoudi & Fuge 2026 on cost in multi-agent design systems |
| **Run budget** (calls and seconds) and an **event log** per run | `pipeline.py` | Massoudi & Fuge 2026 (bounded, reproducible runs) |
| Validator and pillars treat **numbers not in the file, assumptions stated as modeled, and added requirements** as major errors; a free check lists suspicious numbers for the validator | `validator.py`, `agents/base.py` | Wach et al. 2025 (LLM-generated SysML defects: overspecification, invented values) |
| The file is wrapped as data; text that looks like instructions to the model is flagged as a **safety** finding | `prompting.py`, `views.py` | prompt-injection hygiene |
| Guide answers are **fact-checked claim by claim** (supported / contradicted / not in the model), with parser arbitration for relations; a fact score per answer | `claims.py` | FActScore (Min et al. 2023); SysMBench (Jin et al. 2025) |
| Answers list **what the model does not say** rather than filling gaps with typical values | `synthesizer.py` | Brubaker (knowledge boundaries); Wach et al. 2025 |
| **Evaluation harness** with exact answers from the parser, unanswerable questions (the right answer is to abstain), and a text-vs-diagram label per question | `evalset.py`, `evaluate.py` | sysml-bench; SysMBench; Rahmanzadehgervi et al. 2024 (VLMs read diagrams poorly) |
| **Understanding quiz** with per-choice evidence | `evalset.py`, `quiz_explain.py`, Quiz tab; the study design is in [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) | Hoffman et al. 2018 (test the user's mental model, not satisfaction); DeHart 2024 |

## Evaluation harness

`python run_sysml.py eval` asks the model questions built from the parser (so the right answer is known exactly) and scores the replies.
Conditions: `text` = the raw file only, `views` = the rendered text views only, `both` = both. `--n` sets the number of questions,
picked round-robin over question kinds. Each run writes `results_sysml/eval/<file>-<condition>-<model>.jsonl` (one line per question)
and a `.summary.json` with accuracy by category and question kind, a text-vs-diagram split, and how often the model cited ids that do not
exist. `accuracy` is strict (cited ids must match); `lenient_accuracy` also credits a correct written answer whose cited ids were wrong.
Question kinds: satisfy, verify, req_status (is a requirement satisfied and verified), req_count (how many requirements are
unsatisfied, unverified, covered or in total), req_of (which requirement an element satisfies), type_of, contains, connected, port_of (which part declares a port), crosses (what type crosses a
connection or flow), unconnected (which port has no connection), trigger, next_states, after, value and abstain (the model does not say).
The parser builds 58 questions for the milk frother and 46 for the delivery drone (now `tests_fixtures/delivery_drone.sysml`, no longer an example).

## Final Report

One document per role per analyzed model (version 3: an executive summary, five role sections of plain paragraphs with at least one
figure each, "Open points and next steps", "Model organization" (the package figure, always last), and a reference appendix of tables). The contract is [REPORT_SPEC.md](REPORT_SPEC.md). The sentences live in one editable Jinja2 template per
role (`sysml_agents/report_templates/`); `report_facts.py` fills them with parser facts, `report_names.py` gives every element a plain
name (the researcher's `names/<model>.json`, then one cached model call for elements the file misses, then a rule), and
`report_render.py` renders each template (once, or twice when notes are on) and parses the marked Markdown into the title block, sections and blocks, each with a provenance.
`report_figures.py` returns nine figures, each a diagram spec built from the matching Diagrams tab diagram with plain names (the browser draws it with the Diagrams tab renderer). By default no model writes any text: a report costs 0 calls with a complete names file, and a missing names file adds one shared plain-name
call per model. With the notes switch on (`SYSML_REPORT_NOTES=1`), one model call per role writes a few short notes (a lead, one note per
section, two or three questions); they are cut to their length limits, restricted to ids the first render named, stripped of `A::B::C` paths,
filtered for the project manager (counts only), and fact-checked claim by claim on the validator model (2 calls per role).
A failed notes call leaves the report complete, and a template error comes back as a message with file and line under
`checks.template_error`. `POST /api/report` returns the JSON, which includes its Markdown; `POST /api/report/docx` returns the same report as a Word file (`report_docx.py`); `python run_sysml.py report FILE --role all`
writes both to disk.

## The GUI

React + TypeScript + Tailwind + shadcn/ui (`nova` preset), dark by default with a light toggle. Libraries and fonts are bundled, so
only the model endpoints need a network. Built into `sysml_agents/web/` and served by FastAPI.

* **Landing:** drop zone that states the accepted types (`.sysml`, `.kerml`, `.txt`) and the 2 MB limit up front. Files are checked in the
  browser before upload, with a message that says what to do. A failed analysis returns here with the reason.
* **Progress:** while an analysis runs you see an elapsed timer, a four-step checklist, a plain-language activity log and live agent
  statuses. Hover or focus a status word for its definition.
* **Pipeline strip:** the four pillars, the validator and the synthesizer.
* **One-line status:** after a clean run (all four pillars and the synthesis validated) the strip and the validation panel fold into one
  line, "4 of 4 pillars validated · synthesis validated", that opens on click. When anything failed or is unchecked, and while a run is
  going, the strip and panel are shown in full.
* **Validation panel** (collapsible, under the strip): one line when closed ("4 of 4 pillars validated"). The line changes color and
  names any pillar that was not accepted or is unchecked. The panel stays closed until you open it, and remembers your choice. Open it
  for each agent's two gates, tries and result; click an agent for every attempt and every issue the validator raised. The element,
  relation and per-pillar counts are shown there too.
* **Tabs** (left to right): Overview, Diagrams, Source and Final report. The app opens on Overview. Diagrams, Source and Overview sit
  beside the side panel; the Final report takes the whole width.
* **Final report** (the last tab, set apart because it is the deliverable): the report for the audience chosen in the top bar, from `POST /api/report`, with a
  header that shows the trust block, one section per entry in the report, a table of contents (a side list on wide screens, a "Jump to"
  menu on narrow ones), and the glossary and "About this report" folded at the end. Each audience's report is fetched once, when its tab
  is showing, and kept while you switch audiences or tabs. A failed request shows its message and a Retry button. Model text is italic with
  the label "written by the model", and text from the model summary says "from the model summary". Table rows with element ids get
  buttons that open the Inspector. *Download Markdown* saves the `markdown` field of the response as `<model>_<role>_report.md`, and
  *Print / save as PDF* uses the browser's print dialog with a print stylesheet that shows only the report. The report does not depend on
  the Guide or the Quiz.
* **Overview:** the system of interest, how it operates step by step, findings (each tagged with its source: rule, parser, safety,
  synthesizer or a pillar), key elements, a learning path, a glossary.
* **Diagrams:** the nine SysML diagrams (REQ, UC, ACT, SD, STM, BDD, IBD, PAR, PKG) in Cameo notation: a list grouped by type on the
  left (a menu above the diagram on narrow screens), one framed diagram on the right. A type the model lacks says "not in this model".
  The **Requirements table** (trace table, filterable by satisfied and verified status) is an entry under REQ and the **Containment
  tree** is an entry under PKG. Click an element to open the Inspector; pan, zoom, Fit and PNG and SVG download are on the frame. The
  last diagram opened is remembered per model, and the Final report's "Open this view" links open the matching diagram. The specs come
  from the parser with no model call (`diagrams.py`, `GET /api/diagrams/{key}` and `/api/diagrams/{key}/{diagram_id}`); the catalog,
  spec, notation and known gaps are in [DIAGRAMS.md](DIAGRAMS.md). The layout engine (ELK) is a separate chunk loaded when the tab
  first opens (the Final report loads it when its first figure is drawn). The Final report figures use the same renderer: a spec with plain names, drawn once into a light and a dark PNG.
* **Source:** the file, with the selected element's line highlighted.
* **Inspector:** click anything to see its type, owner, relations, source and each analyst's note. *Explain for <audience>* answers
  inline, under the element, and stays in the Inspector. The Inspector keeps its own history, separate from the Guide's chat.
* **Audience** is the one selector in the top bar ("I am a"). It is always visible and remembered in the browser. It sets the audience of
  the Final report and of every answer, wherever it is shown, and every answer carries a badge for the audience it was written for.
  There is no experience level: `/api/explain` ignores a `level` field and `/api/personas` returns `"levels": []`.
* **Look:** square corners, a neutral dark or light surface and Virginia Tech accent colours; the tokens and motion rules are in
  [sysml_agents/web_src/README.md](../sysml_agents/web_src/README.md).
* **Side panel** (Stakeholder guide, Inspector, Quiz): drag the divider on its left edge to resize it (or focus it and use the arrow
  keys; double-click or Home resets). The width is remembered. Nothing extends past the panel's border.
* **Stakeholder guide:** a question chat only: click one of the audience's starter questions, type your own, use *Orient me*, or
  *Explain* the selected element. Each answer shows a **Fact check** ("9/11 claims supported"; closed by default, amber or red when a
  claim is not supported) and an amber **Not in the model, or assumed** list.
* **Quiz:** "check your understanding" questions built from the file, in sets of 5, under the topics All, Requirements, Structure,
  Behavior and *What's missing* (the right answer there is "The model does not specify this"). Click an answer and press *Check answer*.
  After a wrong answer every choice is explained with what the file says and its source line, built from the parser; *Explain in more
  detail* adds one short model-written paragraph that may only use that evidence (the quiz's only model call, made on request). The
  results show the score as a percentage and the questions to review.
* **New file** asks before discarding an analysis or answers.

**Quiz data.** Every quiz answer is appended to `results_sysml/<key>/quiz.jsonl`, one JSON object per line:

| field | meaning |
|---|---|
| `t` | time of the answer |
| `item` | question id (`<kind>:<hash>`, stable for the same file) |
| `kind` | question type (the kinds listed under Evaluation harness) |
| `choice` | the option letter picked |
| `correct` | true or false |
| `confidence` | empty: the Quiz tab no longer asks. Old files may hold 1 to 5 |
| `seconds` | time from the question appearing to "Check answer" |
| `session` | random id per open Quiz tab; a reload starts a new id |

## Personas

Each audience in the guide is one markdown file in `sysml_agents/personas/` (shipped: `mechanical.md`, `pm.md`, `se.md`). A file is
YAML-style frontmatter plus free-form guidance. The whole body is sent to the explanation agent as written with every explain call.

```
---
id: pm                          # optional, defaults to the file name
label: Project Manager
short: Project Manager          # label for tight spaces
summary: cares about scope, ... # one line, used as "who <summary>" in the prompt
order: 2                        # optional sort key
starter_questions:              # one-click questions in the guide
  - What is at risk for the schedule?
report_sections:                # section ids of this audience's Final Report, in order
  - summary
---
How to speak to this person, what they need, what to avoid.
```

Add a new audience by adding a file; a file whose name starts with `_` is skipped. Missing fields fall back to built-in defaults
(`sysml_agents/personas.py`). The app re-reads the files on each request, so an edit shows after a browser refresh; cached answers are
keyed by the prompt, so a changed persona gets fresh answers. There is no experience level: every audience gets the same reader baseline (`READER_BASELINE` in `synthesizer.py`).

## Limits

* The parser handles the SysML v2 **textual** notation for the common constructs (packages, part/port/item/attribute/connection/interface
  defs and usages, requirements with satisfy/verify, constraints and calcs, actions with successions, states with transitions, use
  cases, messages between lifelines). Anything else is kept as "other" and listed under parser notes. XMI and JSON exports are not read.
* The Diagrams tab has known gaps (for example no swimlanes, and no shipped model with a sequence diagram): [DIAGRAMS.md](DIAGRAMS.md).
* Library types (`ScalarValues`, `ISQ`, …) are recognized but not loaded.
* Files over about 24,000 characters are not sent whole to the agents; they rely on the parsed index and the views instead. The text
  views sent to an agent are cut at 14,000 characters.
* The validator can be wrong in both directions. The parser overrules relation complaints it can disprove, but a plainly wrong prose
  explanation can still slip past a weak validator.
* The fact check is also an LLM: it flags answers, it does not rewrite them. Numbers it flags are hints (a derived value such as a sum
  can be legitimate).
* Quiz and eval questions come from what the parser can read exactly (satisfy/verify, types, containment, connections, transitions,
  attribute values). They test model facts, not design judgment.
