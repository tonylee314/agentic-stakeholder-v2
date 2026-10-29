# SysML Lens: SysML v2 explainer on the VT ARC LLM API

Upload a SysML v2 textual model (`.sysml`). Four pillar agents analyze it in
parallel, an independent validator checks them against the file, a synthesizer
collects only what passed, and a web GUI shows the
model and explains it to a mechanical engineer, project manager or systems
engineer at novice, practitioner or expert level.

The design-fixation study (`frother/`, `run_all.py`, `slurm/`, `README_ARC.md`)
is untouched. This app only *imports* the template's cached LLM client
(`frother/llm.py`), so every call is cached in sqlite and a repeated run or
question costs nothing.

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

Agents: 4 pillar agents + 1 validator + 1 synthesizer. A clean run on a typical
file uses **6 LLM calls**, plus 1 per redo (and 1 validator re-check per round of
redos), and 2 per new stakeholder question (the answer, plus its fact check; set `CLAIM_CHECK=0` for 1).
A run never uses more than `RUN_MAX_CALLS` calls or `RUN_TIMEOUT_S` seconds.

## Status and next session

*Last updated 2026-10-28 (third session).* Read this first when resuming.

**New in the third session (literature-driven upgrades, see "What the research changed" below)**
- Agents read pre-rendered text views of the model, and every agent shares one identical system message and file prefix.
- Run budgets, an event log per run (`results_sysml/<key>/events.jsonl`), a prompt-injection check, and validator rules for invented
  numbers, assumptions and added requirements.
- Guide answers are fact-checked claim by claim, and list what the model does not say.
- An evaluation harness (`run_sysml.py eval`) and an understanding quiz (Quiz tab, saved to `results_sysml/<key>/quiz.jsonl`).
- Study instruments in `docs/TASK_WALKTHROUGHS.md`: a pre/post quiz protocol, NASA-TLX and a CSI subset. (The Quiz tab no longer asks for a confidence rating; see that file if the study still needs calibration.)
- A code review followed; its fixes are in (24 offline tests pass): the run budget counts each run's own calls, a degraded saved
  result (validator down, budget hit, unvalidated pillar) is recomputed on re-upload instead of replayed, negated or wrong-kind claims
  are no longer overruled by the parser, percent values are flagged, malformed validator replies and list-valued answers no longer
  crash, the parser's id cache is thread-safe, and the validator's notes survive a failed automatic check.
  **Left as is, on purpose:** a pillar the validator never checked (outage, budget, skipped) is still labeled "validated" and used by
  the synthesizer. Decide whether to change that. Also not done: parsing blocks the server on very large files.
- Checked in a browser against the mock: fact-check panel, assumptions block, the full quiz flow with
  `quiz.jsonl` written, light theme and phone width. **Not yet run on a real model** (see items 7 and 8 below).

**Working and verified**
- Parser, four pillar agents, validator, synthesizer, selective redo, saved results, stakeholder guide.
- **The GUI was rebuilt in React + shadcn/ui** (`nova` preset, dark by default, light toggle). Sources are in
  `sysml_agents/web_src/`; the **built** UI is committed in `sysml_agents/web/`, so running needs only Python. Checked in a browser
  against the mock backend: upload, live progress, every view, Inspector, Guide, theme toggle, confirm-on-new-file, reopening a
  result from the URL, and phone width (no sideways scroll).
- **Stakeholder personas are now files**: `sysml_agents/personas/*.md` (see "Personas" below). The three shipped files are
  **placeholders seeded from the old built-in text**; the user said they will supply the real content.
- **Human-centered-design pass done** (audit, fixes, and `docs/TASK_WALKTHROUGHS.md` with three role-based task scripts). Open items
  are listed in that file (graph nodes are not keyboard reachable; no copy/export of answers).
- Pillars on the cluster: `slurm/sysml_vllm.sh` ran under `ai4mbse` on `l40s_normal_q` (Qwen2.5-14B), reached through an
  SSH tunnel, and produced full analyses. `sbatch --test-only` and `squeue -o "%i %a %P %T %N"` confirmed the account.
- Hosted API: `claude-on-arc` works as a pillar model (all agents passed). `check` confirms both the pillar endpoint and the
  validator endpoint.
- The template (`frother/`, `slurm/` study scripts, `run_all.py`, `README_ARC.md`) is byte-identical to the original.

**Current `.env` layout** (secrets are in `.env`, never in `.env.example`)
- Pillars and synthesizer: the cluster job, `ARC_LLM_BASE_URL=http://localhost:8000` with the job's per-job key and `qwen2.5-14b`.
- Validator: the hosted API, `ARC_LLM_VALIDATOR_MODEL=claude-on-arc` with your personal key. The cluster key is different each job.

**To-do (in suggested order)**
1. **Persona content**: `mechanical.md` is filled in (a "How to explain to this person" section was added to it). `pm.md` and `se.md` are
   still the placeholders.
2. **Prefix cache: measured once, no baseline.** On job 714654 (Qwen2.5-14B, vLLM) after two fresh analyses (delivery drone, milk frother; about
   10 cluster requests) vLLM reported `Prefix cache hit rate: 29.2%`, so prefix caching is on and the shared prefix is being reused. There is
   no before/after number (the old prompts were never measured), and the four pillar calls start at the same moment, so they cannot reuse each
   other's prefix; the synthesizer call can. Possible next step: send one 1-token "warm-up" request with the shared prefix before the four
   pillars, so three of them hit the cache. Only useful on a self-hosted vLLM; costs one extra call. Not built.
3. **Run the walkthroughs and the study protocol with real people** (`docs/TASK_WALKTHROUGHS.md`: tasks, pre/post quiz, NASA-TLX, CSI subset).
   Check the CSI wording against the published instrument first.
4. **Larger-file evaluation.** Eval so far (below) used two small files. Test a model over about 24,000 characters, and the cluster's smaller
   model, where the text views may matter more. Use more than 30 questions (`--n`).
5. Test with a user-supplied `.sysml` file other than the two examples. Parser notes in the GUI list anything it could not read.
6. *Done:* validator failures. The earlier 413 errors and "malformed JSON" were the hosted API cutting a long validator reply short (it listed
   5-6 minor notes per pillar). The validator prompt now caps minor notes (2 per pillar, short), and a failed or unusable reply gets one
   automatic second try after 15 s. The planted-error test still reports all 7 errors, in half the time (23 s vs 43 s). If both tries fail,
   the pillars stay "unchecked" and re-uploading the file retries.
7. Open usability items: graph nodes are not keyboard reachable; no copy/export of answers; no visible "re-run" button.

**Done in the fourth session**
- "Unchecked" pillars: a pillar the validator never judged (outage, budget, omitted) is now labeled **unchecked**, not validated, and is kept
  out of the synthesizer's and the Guide's validated context. The UI shows it as unchecked, with its own banner.
- Large files: parser lookups and snippets were quadratic (a 2 MB file took about 2 minutes); now about 5 seconds, and parsing runs off the
  server's event loop.
- Direction-aware arbitration: the parser no longer overrules a complaint about a **reversed** transition or satisfy link.
- `web_legacy/` deleted.
- **Real run through the React UI** on the hosted API (pillars `gpt-oss-120b`, validator `claude-on-arc`): milk frother ended 4 of 4 validated.
  The validator raised real problems (an added unit on the HeatingEnergy equation, "supplies voltage" for an input port, a use case linked to an
  activity the file never links, an invented stop button) and its minor notes are mostly wording nitpicks. A Guide answer then showed
  "Fact check 14/14 claims supported", and its content matched the parser facts.
- **Planted-error test with `claude-on-arc` as validator** (7 errors planted in the real outputs: an invented connection, an invented
  temperature, a wrong Jug description, a false satisfied-and-verified status, an invented noise requirement, an invented transition, a
  wrong state description): all 7 were reported; 6 as major errors. The reversed transition was downgraded by the parser's arbitration, which
  is the bug fixed above. A same-model validator had missed the wrong Jug description; `claude-on-arc` caught it. Keep it as validator.
- The first run's round 3 failed with a hosted-API error; re-uploading recovered it with 2 new calls (9 cached).

**Evaluation result so far** (`claude-on-arc`, hosted, 30 questions per file and condition; strict / lenient, where lenient also credits
a correct written answer whose cited ids were wrong): milk frother raw file 0.96 / 1.00, views only 0.73 / 0.97, both 0.88 / 0.97;
delivery drone 0.94 / 1.00, 0.93 / 1.00, 0.92 / 1.00. The text views carry the same information as the raw file but did **not** raise
accuracy, because both example files are small enough to read whole (sysml-bench's gain was measured on larger models). The strict drop
for views on the frother was mostly id citation. One question moves a score about 3 points.

**Resuming**
- Cluster job ids and node names change every session, and a job ends after 4 hours. Follow "Using your ARC allocation" below for a
  new job, tunnel and key. Run `scancel <jobid>` when done, because a running job keeps using the allocation.
- The project has two nested folders both named `frother_gabm-v0.5-arc-full`; run everything from the **inner** one.
- Keep one terminal for `serve`, one for the SSH session, and one for the tunnel. `serve` only reads `.env` at startup, so restart it after editing.
- To work without any network or key: `python run_sysml.py serve --mock`. `MOCK_DELAY=2.5 python run_sysml.py serve --mock`
  slows every mock call so you can watch the progress screen (it only delays calls that are not already cached).
- UI changes: edit `sysml_agents/web_src/src`, then `cd sysml_agents/web_src && npm install && npm run build` (Node 20+). The build
  writes into `sysml_agents/web`. `npm run dev` gives hot reload with `/api` proxied to a running `serve`.

**Gotchas learned**
- ARC's hosted API caps a non-streaming response at 8,000 tokens; `LLM_MAX_TOKENS=8000`. At 4,000 the synthesizer's JSON was cut off.
- Results and LLM calls are cached (`results_sysml/`, `cache_sysml/`). The cache is keyed by the full request, so after changing a prompt
  or the mock, old cached replies can come back. Delete a result folder to force a rebuild; do not delete `cache_sysml/` casually, it holds real runs.
- The shadcn `nova` preset is built on **Base UI**, not Radix: custom triggers use the `render` prop, not `asChild`, and toggle groups
  pass `value` as an array. Generated components import `cn` from the `cn` package (shadcn's own), re-exported by `src/lib/utils.ts`.
- Cytoscape cannot parse the theme's `oklch()` colours, so graphs use the hex palette in `src/lib/graph-style.ts`. Keep it in step with
  the `--pillar-*` tokens in `src/index.css` if you change colours.
- The ARC account list on Falcon is `mediation_agents`, `roberthildebrand` and `ai4mbse`. The job's `--account=` line decides what is charged.
  The template's `slurm/account.conf` still says `theorizing_with_llms`; the instructor said `mediation_agents` for the design-fixation study.

## Setup (laptop or ARC login node)

```
python -m pip install -r requirements_sysml.txt
cp .env.example .env          # then edit .env
python run_sysml.py check     # must print "endpoint OK" and list models
python run_sysml.py serve     # open http://127.0.0.1:8080
```

In `.env`:

| key | what |
|---|---|
| `ARC_LLM_API_KEY` | your personal key: sign in at https://llm.arc.vt.edu → Settings → Account → API keys. Never share it or commit `.env`. |
| `ARC_LLM_BASE_URL` | `https://llm-api.arc.vt.edu/api/v1` (as printed in the ARC docs) |
| `ARC_LLM_MODEL` | a model name from `python run_sysml.py check`, e.g. `gpt-oss-120b` |
| `ARC_LLM_SYNTH_MODEL` | optional: a different model for the synthesizer |
| `ARC_LLM_VALIDATOR_MODEL` | the validator's model. Use a different one than `ARC_LLM_MODEL`; `claude-on-arc` is recommended. Empty = same model as the pillars. |
| `ARC_LLM_VALIDATOR_BASE_URL`, `ARC_LLM_VALIDATOR_API_KEY` | the validator's endpoint and key, only if it differs from the pillars' (for example pillars on a cluster job, validator on the hosted API with your personal key) |
| `PASS_THRESHOLD` | automatic-check score (0–1) a pillar needs, default 0.8 |
| `MAX_REDO` | redos allowed for a failing pillar, default 2 |
| `LLM_JSON_MODE` | set to 0 if a model rejects `response_format` (it also falls back on its own) |
| `RUN_MAX_CALLS`, `RUN_TIMEOUT_S` | run budget, default 24 calls and 900 s. When it runs out, redos stop and unfinished pillars show as unvalidated |
| `CLAIM_CHECK` | 1 (default) fact-checks every guide answer on the validator model, +1 call per new answer; 0 = off |

**Model tiering.** The pillars do the bulk of the calls, so a cheaper model there and a stronger one for
`ARC_LLM_SYNTH_MODEL` and `ARC_LLM_VALIDATOR_MODEL` keeps cost down where errors are caught (iDesignGPT used the same split).

The hosted ARC API needs no Slurm job or allocation; it is free for VT users and
rate-limited, and it caps non-streaming responses at 8,000 tokens (hence
`LLM_MAX_TOKENS=8000`). The Slurm/vLLM path in `README_ARC.md` (with
`ACCOUNT=mediation_agents` in `slurm/account.conf`) is still there for the
study. To point this app at a self-hosted vLLM server instead, set
`ARC_LLM_BASE_URL` to that server.

**Without a key:** `python run_sysml.py serve --mock` runs everything with an
offline fake LLM. The fake Behavior agent fails gate 1 once and the fake validator rejects
Packages once, so you can watch both kinds of selective redo.

## Commands

```
python run_sysml.py serve [--mock] [--port 8080]
python run_sysml.py analyze examples/milk_frother.sysml [--fresh] [--threshold 0.9]
python run_sysml.py parse   examples/milk_frother.sysml      # parser only, no LLM
python run_sysml.py check
python run_sysml.py eval    examples/milk_frother.sysml --condition text|views|both|all [--n 30] [--mock]
python test_sysml_agents.py                                   # offline tests
```

`eval` asks the model questions built from the parser (so the right answer is known exactly) and scores the replies.
Conditions: `text` = the raw file only, `views` = the rendered text views only, `both` = both. Each run writes
`results_sysml/eval/<file>-<condition>-<model>.jsonl` (one line per question) and a `.summary.json` with accuracy by
category and question kind, a text-vs-diagram split, and how often the model cited ids that do not exist. `accuracy` is strict (cited ids
must match); `lenient_accuracy` also credits an answer whose text names the right elements.

Results are written to `results_sysml/<key>/final.json`. The key is a hash of
the file, the models and the threshold, so re-uploading the same file loads the
saved result instantly.

## How validation works

Every pillar must clear **two gates** before the synthesizer sees it.

**Gate 1: automatic checks (free).** Each answer is scored against the parsed model:

```
score = 0.5 × grounding     every element id the agent cites must exist in the file
      + 0.4 × coverage      share of that pillar's key elements it explained
      + 0.1 × completeness  required fields (summary, pillar details) present
```

Below `PASS_THRESHOLD` the pillar is called again with a message listing the ids it
invented and the elements it missed (a new seed, so the cache never replays the
failed answer). Gate 1 proves an answer is well formed and grounded; it cannot tell
whether an explanation is *true*.

**Gate 2: the validator agent (one call for all pillars).** It reads the original file,
the parser's relation list and per-element facts next to the four outputs, and returns
a verdict per pillar with specific issues. Only **major** issues (a claim the source
contradicts or does not support) cause a redo; minor wording issues never do. The
parser is ground truth for whether a relation exists, so a complaint about a relation the
parser found is overruled. A rejected pillar is redone alone with the validator's notes,
then re-checked; passed pillars are never re-run.

After `MAX_REDO` redos a pillar keeps its best attempt marked **unvalidated**: the GUI
shows it with a warning, and the synthesizer and the stakeholder explanations do not
use it. If the validator cannot be reached, pillars keep their gate-1 result and the
GUI says "auto only". Ids that don't exist in the model are removed before anything
reaches the GUI.

The synthesizer gets only the validated outputs plus the original file; its own output
gets the automatic check with one retry at most. Rule-based checks also run on the parsed
model: requirements nothing satisfies or verifies, ports that are never connected,
states that are never entered.

**What the validator catches.** With the pillars' own model as validator, a planted
invented connection and a planted false "satisfied and verified" status were both
caught, but a plainly wrong element description was missed. A different, stronger model
is the remedy, which is why `ARC_LLM_VALIDATOR_MODEL` exists.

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
| **Understanding quiz** with per-choice evidence, and study instruments | Quiz tab, `docs/TASK_WALKTHROUGHS.md` | Hoffman et al. 2018 (test the user's mental model, not satisfaction); DeHart 2024 |

## The GUI

React + TypeScript + Tailwind + shadcn/ui (`nova` preset), dark by default with a light toggle. Fonts are bundled, so only the
model endpoints need a network. Built into `sysml_agents/web/` and served by FastAPI.

* **Landing:** drop zone with the accepted types and size stated up front; files are checked in the browser before upload, with a
  message that says what to do. A failed analysis returns here with the reason.
* **Progress:** while an analysis runs you see an elapsed timer, a four-step checklist, a plain-language activity log and live agent
  statuses. Hover or focus a status word for its definition.
* **Pipeline strip:** the four pillars, the validator and the synthesizer.
* **Validation panel** (collapsible, under the strip): one line when closed ("4 of 4 pillars validated"); it opens by itself when a
  pillar is rejected and remembers your choice. Open it for each agent's two gates, tries and result; click an agent for every
  attempt and every issue the validator raised.
* **Overview:** the system of interest, how it operates step by step, findings, a learning path, a glossary.
* **Structure:** internal structure (IBD) with nested parts, ports and connections; blocks (BDD); parametrics. Graphs have Fit and zoom buttons.
* **Requirements:** trace table (satisfied/verified status, filterable) and a trace graph.
* **Behavior:** operational scenario, state machines with triggers, activity flows, use cases.
* **Packages:** model tree, imports, suggested reading order.
* **Source:** the file, with the selected element's line highlighted.
* **Inspector:** click anything to see its type, owner, relations, source and each analyst's note. *Explain for <audience>* answers
  inline, under the element, and stays in the Inspector. The Inspector keeps its own history, separate from the Guide's chat.
* **Audience and level** are two dropdowns in the top bar ("I am a" and "Experience"), always visible and remembered in the browser.
  They apply to every answer, wherever it is shown, and every answer is tagged with the audience it was written for.
* **Side panel** (Stakeholder guide, Inspector, Quiz): drag the divider on its left edge to resize it (or focus it and use the arrow
  keys; double-click or Home resets). The width is remembered. Nothing extends past the panel's border.
* **Stakeholder guide:** a question chat only: click one of the audience's starter questions, type your own, use *Orient me*, or
  *Explain* the selected element. Each answer shows a **Fact check** ("9/11 claims supported"; it opens by itself when a claim is contradicted or not in the model)
  and an amber **Not in the model, or assumed** list.
* **Quiz:** "check your understanding" questions built from the file (requirements, structure, behavior, what's missing), in sets of 5.
  Click an answer (it is highlighted with a check) and press *Check answer*. After a wrong answer every choice is explained with what the
  file says and its source line, built from the parser; *Explain in more detail* adds one short model-written paragraph that may only use
  that evidence (the quiz's only model call, made on request). The results show the score as a percentage and the questions to review.
  Every answer is appended to `results_sysml/<key>/quiz.jsonl`. The agent cards at the top show scores as percentages, with no bar.
* **New file** asks before discarding an analysis or answers.

## Personas

Each audience in the guide is one markdown file in `sysml_agents/personas/` (shipped: `mechanical.md`, `pm.md`, `se.md`). A file is
YAML-style frontmatter plus free-form guidance that is passed to the explanation agent as written:

```
---
id: pm                          # optional, defaults to the file name
label: Project Manager
short: Project Manager          # label for tight spaces
summary: cares about scope, ... # one line, used as "who <summary>" in the prompt
order: 2                        # optional sort key
starter_questions:              # one-click questions in the guide
  - What is at risk for the schedule?
---
How to speak to this person, what they need, what to avoid.
```

Add a new audience by adding a file. Missing fields fall back to built-in defaults (`sysml_agents/personas.py`). The app re-reads the files
on each request, so an edit shows after a browser refresh; cached answers are keyed by the prompt, so a changed persona gets fresh answers.
The experience level (novice, practitioner, expert) is separate and chosen in the guide. The three shipped files are placeholders.

## Usability

`docs/TASK_WALKTHROUGHS.md` holds three task scripts (mechanical engineer, project manager, systems engineer) on the milk-frother example,
the questions for a cognitive walkthrough, an observation sheet for sessions with real users, and the interface audit with what was fixed
and what is still open.

## Files added

```
run_sysml.py  test_sysml_agents.py  requirements_sysml.txt  .env.example  .gitignore
slurm/sysml_vllm.sh   (optional: serve a model on ARC GPUs under ai4mbse)
examples/milk_frother.sysml  examples/delivery_drone.sysml
sysml_agents/
  config.py      .env -> settings (field names match frother.config so frother.llm works)
  parser.py      tolerant SysML v2 textual parser -> ModelIndex
  agents/        base.py (prompting, JSON), requirements/structure/behavior/packages.py
  validate.py    gate 1: scoring, id grounding, feedback for redos
  validator.py   gate 2: the validator agent, parser arbitration, numeric hints, redo feedback
  synthesizer.py merge + cross-check; stakeholder explanations
  pipeline.py    parallel pillars, validator rounds, selective redo, run budget, saved results + events.jsonl
  prompting.py   the shared system message and file prefix every agent uses
  views_text.py  text views of the model for the agents (trace table, structure, behavior, packages)
  views.py       graph/table data for the GUI, rule-based and prompt-injection checks
  claims.py      claim-by-claim fact check of guide answers
  evalset.py     questions with exact answers from the parser; quiz options
  evaluate.py    the eval harness (text / views / both)
  mock.py        offline fake LLM
  server.py      FastAPI + Server-Sent Events
  personas.py    loads the persona markdown files
  personas/      mechanical.md, pm.md, se.md (placeholders, edit these)
  web/           the BUILT UI (index.html + assets), served by FastAPI; committed
  web_src/       React + shadcn source for web/ (needs Node only to change the UI)
docs/TASK_WALKTHROUGHS.md   role-based task scripts, the interface audit, study instruments
```

## Limits

* The parser handles the SysML v2 **textual** notation for the common constructs
  (packages, part/port/item/attribute/connection/interface defs and usages,
  requirements with satisfy/verify, constraints and calcs, actions with
  successions, states with transitions, use cases). Anything else is kept as
  "other" and listed under parser notes. XMI and JSON exports are not read.
* Library types (`ScalarValues`, `ISQ`, …) are recognized but not loaded.
* The UI bundles its libraries and fonts, so only the model endpoints need a network. Graph nodes are drawn on a canvas and are not
  reachable by keyboard; the Requirements table, Packages tree and Source view reach the same elements.
* Files over about 24,000 characters are not sent whole to the agents; they rely on the parsed index instead.
* The validator is an LLM and can be wrong in both directions. The parser overrules relation complaints it can disprove, but a
  plainly wrong prose explanation can still slip past a weak validator.
* The fact check is also an LLM: it flags answers, it does not rewrite them. Numbers it flags are hints (a derived value such as a sum
  can be legitimate).
* Quiz and eval questions come from what the parser can read exactly (satisfy/verify, types, containment, connections, transitions,
  attribute values). They test model facts, not design judgment.

## Using your ARC allocation (self-hosted model, `ai4mbse`)

The hosted API needs no allocation. To spend your `ai4mbse` GPU allocation instead,
serve a model yourself with `slurm/sysml_vllm.sh` (it carries `--account=ai4mbse`;
the template's `slurm/account.conf` is not touched). This path has been run end to end.
Check `quota` on Falcon first to confirm the account name, and use `sbatch --test-only sysml_vllm.sh` to confirm
it is accepted without queuing anything.

```
# on a Falcon login node, in this folder
sbatch slurm/sysml_vllm.sh
squeue -u $USER                          # note the NODE once the state is R
cat logs/sysml-vllm-<jobid>.log          # shows the node, port and API key; wait for "Application startup complete"

# on your laptop: forward the port (leave this window open)
ssh -L 8000:<NODE>:8000 <pid>@falcon1.arc.vt.edu
python run_sysml.py check                # after editing .env as below
```

`.env` for this mode (the app adds `/v1/...` itself, so leave it off):

```
ARC_LLM_BASE_URL=http://localhost:8000
ARC_LLM_API_KEY=<the API key printed in the job log>
ARC_LLM_MODEL=qwen2.5-14b
```

The job ends after 4 hours; resubmit for a new node and key. Cancel early with `scancel <jobid>`.
