# SysML Lens: presentation materials

*This file is a snapshot as of 2026-10-29. Later changes are in docs/STATUS.md.*

For the teammates building the deck. About 10 minutes of slides, then a live demo of about 5 minutes. Each slide has
**on the slide** (short bullets to put up) and **say** (speaker notes). Slides marked *optional* can be cut for time.
The architecture diagram is `docs/architecture.svg` (16:9, white background; insert it as a picture, or convert it to PNG).

Sources for every number: `README_SYSML.md` (since split into `README.md`, `docs/ARCHITECTURE.md` and `docs/STATUS.md`), `docs/TASK_WALKTHROUGHS.md`, `sysml_agents/pipeline.py`,
`results_sysml/eval/*.summary.json`.

---

## Slide 1: Problem and goal

**On the slide**
- SysML v2 textual models are precise but hard to read unless you know SysML
- The people who need answers from them (mechanical engineers, project managers) often don't
- SysML Lens: upload a `.sysml` file → diagrams, traceability, and plain-language explanations for each stakeholder,
  at novice / practitioner / expert level
- Each agent's analysis is checked against the file before it is used

**Say.** The goal is not to generate models; it is to help people *understand* an existing model and to know how far to
trust what the tool says about it.

---

## Slide 2: Architecture

**On the slide:** `docs/architecture.svg`

**Say.** Five stages. A parser reads the file without any LLM and builds a ground-truth index of elements and relations.
Four pillar agents analyze the model in parallel, one per SysML viewpoint. Each answer passes an automatic check, then a
validator running on a different, stronger model reads the original file next to all four answers and rejects claims the
file does not support. A pillar that never passes the automatic check skips the validator and is marked unvalidated. A
synthesizer combines only the validated answers. Its own output gets the automatic check but no validator pass (the red box),
which is a known gap. The parser is the ground truth throughout: it feeds every automatic check, the validator's fact lists
and the synthesizer's rule checks (dotted gray lines). Every agent gets the same material: rendered text views of the
model, plus the raw file when it is 24,000 characters or less. The GUI shows every pillar, including unvalidated and
unchecked ones, which carry a warning banner. The stakeholder guide answers questions on demand from the synthesis and the
validated pillars only; the answer comes from the synthesizer model, and a second call on the validator model fact-checks
it claim by claim.

---

## Slide 3: How the agents run (parallel vs. sequential)

**On the slide**

| stage | runs | LLM calls |
|---|---|---|
| Parser + text views | sequential, first; no LLM | 0 |
| 4 pillar agents (Requirements, Structure, Behavior, Packages) | **parallel** | 4 |
| Gate 1 auto-check per pillar | right after each pillar; retry on fail (3 tries on the first pass, 2 per redo round); still failing → skips the validator | 0 (+1 per retry) |
| Validator | **sequential**, one batched call for the pillars that passed Gate 1 | 1 (+1 retry if the reply fails) |
| Selective redo | only rejected pillars, **in parallel**, then re-checked | +1 per redo, +1 re-check |
| Synthesizer | sequential (fan-in); its output gets the automatic check only | 1 (+1 retry) |
| Stakeholder guide | on demand; context = synthesis + validated pillars | 2 per new question (answer on the synthesizer model + fact check on the validator model) |

- Clean run: **6 LLM calls**. Budget: 24 calls / 900 s, counting pillar calls and validator rounds; the two retries
  above fall outside it, so a worst case can go a few calls over 24
- Every call cached in SQLite: repeating a run or a question costs nothing

**Say.** Pattern: fan-out / fan-in with feedback loops. The pillars are independent, so they run at the same time
(`asyncio.gather` over worker threads in `pipeline.py`). Judging is batched into one call to save cost. When the validator
rejects a pillar, only that pillar is redone, with the validator's notes; pillars that passed are never rerun.

**Be precise about one thing:** this is a *fixed agentic workflow*: the orchestration is code, and agents don't talk to
each other or pick their own tools. That was deliberate: it keeps runs bounded, cheap and reproducible.

---

## Slide 4: Agentic patterns used

**On the slide** (pattern → where in the tool)
- **Parallelization by role** (sectioning): 4 viewpoint agents, one per SysML pillar
- **Evaluator–optimizer loop**: gate-1 score → retry with a list of invented ids and missed elements
- **LLM-as-judge, cross-model**: validator on a stronger, different model than the pillars
- **Neuro-symbolic arbitration**: the parser overrules a judge's complaint about a relation it can disprove
- **Selective redo**: only rejected work is regenerated
- **Aggregator**: synthesizer sees validated outputs only
- **Persona-conditioned explanation**: audience (persona markdown file) × experience level [the experience level was later removed, on 2026-11-15]
- **Claim-level fact checking + abstention**: answers list "not in the model" instead of guessing
- **Model tiering, run budgets, caching, event log**: cost control and reproducibility

**Say.** Each of these comes from a known pattern (references on slide 7). The main design idea is that the LLMs never get
the last word on facts the parser can check exactly.

---

## Slide 5: Design decisions and why

**On the slide**

| decision | why |
|---|---|
| 4 pillars: Requirements, Structure, Behavior, Packages | follows the SysML diagram taxonomy; few agents keeps ARC usage low |
| Parser as ground truth (no LLM) | facts that can be checked exactly should not depend on a model |
| Two gates: free automatic check, then an LLM validator | the cheap check catches malformed and invented ids; the validator catches false statements |
| Validator on a different, stronger model (`claude-on-arc`) | a same-model validator missed a plainly wrong description; the different model caught it. Recommended in setup, not enforced by the code (it only records whether the models differ) |
| Only *major* issues trigger a redo | stops redo loops over wording nitpicks |
| Only validated pillars reach the synthesizer and the guide; never-judged ones are labeled "unchecked" | unverified text never becomes "context" for other answers |
| Numbers not in the file, assumptions, added requirements = major errors | the typical defects of LLM-generated SysML |
| Pre-rendered text views + one shared prompt prefix | better grounding; lets vLLM reuse the prefix cache |
| Personas as editable markdown files | domain experts can change the audience without touching code |
| React + shadcn/ui GUI, audited with Norman's principles | visible status, feedback during long runs, every status word explained |
| Course template left byte-identical; the app only imports its cached LLM client | the baseline stays reproducible |

---

## Slide 6: Validation: results so far

**On the slide**

*Validating the agents' output*
- Planted-error test: 7 errors planted in real outputs → **7/7 reported** by the `claude-on-arc` validator (6 as major)
- Real run (pillars `gpt-oss-120b`, validator `claude-on-arc`, milk frother): **4 of 4 pillars validated**; the validator
  raised real problems (an added unit, an invented stop button, a link the file never makes)
- A guide answer on that run: **fact check 14/14 claims supported**

*Question-answering accuracy* (eval harness, `claude-on-arc`, about 30 questions per file; answers are exact facts from the parser)

| file | raw file | text views only | both |
|---|---|---|---|
| milk frother (strict / lenient) | 0.96 / 1.00 | 0.73 / 0.97 | 0.88 / 0.97 |
| delivery drone (strict / lenient) | 0.94 / 1.00 | 0.93 / 1.00 | 0.92 / 1.00 |

- Unanswerable questions (correct answer = "the model doesn't say"): 1.00 in every condition

**Say.** Strict means the cited element ids must match; lenient also credits a correct written answer whose ids were off.
Text views did not help here because both files are small enough to read whole. One question moves a score about 3
points, so treat these as a sanity check, not a benchmark.

**Do not put on a slide:** the three `*-qwen2.5-14b` eval files. Every answer in them took 0.01 s and they all score 0.15:
they came from the offline mock, not from Qwen.

*Planned human validation (protocol ready in `docs/TASK_WALKTHROUGHS.md`, not yet run):* pre/post understanding quiz
(mental-model gain), optional confidence calibration (collected on paper), NASA-TLX workload, a
Creativity Support Index subset, and three role-based task scripts with an observation sheet.

---

## Slide 7: Literature behind the design and the validation

**On the slide** (group by theme; one line each)

*SysML + LLMs*
- sysml-bench (Dunn, 2026): rendered text views raised explanation accuracy 0.56 → 0.89 → our `views_text.py`
- SysMBench (Jin et al., 2025): benchmark for LLM SysML generation → claim checking, eval design
- Wach et al. (2025): defects in LLM-generated SysML (overspecification, invented values) → validator rules
- Massoudi & Fuge (2026): cost and control in multi-agent design systems → run budgets, event log
- iDesignGPT: cheaper generator + stronger checker → model tiering

*Agentic methods*
- Anthropic (2024), *Building Effective Agents*: parallelization, evaluator–optimizer workflows
- Madaan et al. (2023), *Self-Refine*; Shinn et al. (2023), *Reflexion*: iterative refinement with feedback
- Gou et al. (2024), *CRITIC*: verification with external tools → parser arbitration
- Zheng et al. (2023), *Judging LLM-as-a-Judge*: LLM judges and their biases → cross-model validator
- Chen, Zaharia & Zou (2023), *FrugalGPT*: model cascades and tiering
- Kwon et al. (2023), vLLM / PagedAttention: prefix caching
- Greshake et al. (2023): indirect prompt injection → file wrapped as data, injection flagged

*Validation of outputs*
- Min et al. (2023), *FActScore*: atomic-claim factuality → claim-by-claim fact check
- Rahmanzadehgervi et al. (2024), *Vision Language Models Are Blind*: why we use text views instead of diagram images
- Brubaker: knowledge boundaries → "not in the model" lists

*Human-centered evaluation*
- Hoffman, Mueller, Klein & Litman (2018), *Metrics for Explainable AI*: test the user's mental model, not satisfaction
- DeHart (2024)
- Hart & Staveland (1988): NASA-TLX
- Cherry & Latulipe (2014): Creativity Support Index
- Norman (2013), *The Design of Everyday Things*; Wharton et al. (1994), cognitive walkthrough

**Check before the slide goes up:** Dunn 2026, Jin et al. 2025, Wach et al. 2025, Massoudi & Fuge 2026, iDesignGPT,
Brubaker and DeHart 2024 are cited in the README by short name only; pull full author lists, titles and venues from your
own notes or the papers. The other entries are standard references.

---

## Slide 8: Limitations

**On the slide**
- **Evaluation is small:** 2 small example files, one model, about 30 questions each, single runs, no variance estimates;
  planted-error test is n = 7
- **No user study yet:** the HCD audit and walkthroughs were done without real users
- **LLM checks check LLMs:** the validator and fact checker can be wrong in both directions; gate 1 proves an answer is
  grounded, not that it is true
- **The synthesis is not validator-checked:** the synthesizer's output (the Overview) gets only the free automatic
  check, yet it is part of the Guide's context; the budget also does not count its retry or the validator's retry
- **Parser coverage:** common SysML v2 textual constructs only; no XMI/JSON; standard libraries recognized but not loaded;
  files over about 24,000 characters are not sent whole to the agents
- **Scope of the quiz and eval:** they test model facts, not design judgment
- **Personas:** Project Manager and Systems Engineer files are still placeholders (Mechanical is filled in)
- **Usability gaps:** graph nodes not keyboard reachable; no copy/export of answers; no re-run button; no screen-reader test
- **Infrastructure:** hosted API caps replies at 8,000 tokens and is rate-limited; cluster jobs end after 4 hours
- **Agents don't cross-check each other:** inconsistencies between pillars are caught only if the validator notices

**Say.** These are deliberate trade-offs for a prototype; the next slide says what closes each one.

---

## Slide 9: What comes next

**On the slide**

| axis | next step |
|---|---|
| Accuracy | evaluate on files over 24,000 characters, where text views should matter; more models including the cluster's smaller one; repeated runs with confidence intervals; more than 30 questions |
| Reliability | a validator pass (or claim check) on the synthesizer's output; count every retry in the budget; larger planted-error set to measure the validator's precision and recall; human-labeled reference explanations; a self-consistency or two-judge validator; an explicit cross-pillar contradiction check |
| Performance / cost | one warm-up call with the shared prefix so the 4 parallel pillars hit vLLM's cache (measured hit rate 29.2%, no baseline yet); streaming to get past the 8,000-token cap; re-analyze only what changed in an edited file |
| Coverage | broader parser; import through the SysML v2 API or XMI/JSON; load standard libraries |
| Usability | run the study protocol with real engineers, PMs and SEs; keyboard-reachable graphs; export answers; a re-run button; finish the PM and SE personas |

---

## Slide 10 (optional): What a run costs

**On the slide**
- 6 LLM calls for a clean analysis; each redo adds 1, plus 1 validator re-check per round; the synthesizer and the
  validator can each add 1 retry
- 2 calls per new guide question; 0 for a repeated one (cached)
- The quiz uses no LLM calls (questions come from the parser)
- Runs on VT ARC: hosted API (no allocation) or a self-hosted model (vLLM, Qwen2.5-14B) on the `ai4mbse` allocation

---

## Demo script (about 5 minutes, milk frother)

**Before class**
- Saved results load instantly only when the models in `.env` match the saved run. The one complete real run is
  `results_sysml/cc9a257ee79fa4a3/` (pillars `gpt-oss-120b`, validator `claude-on-arc`, 4 of 4 validated). The current
  `.env` points at a cluster job (`qwen2.5-14b` on `localhost:8000`), which needs a running job and SSH tunnel. Either start a
  job and tunnel, or switch the pillar model to the hosted API (`ARC_LLM_BASE_URL=https://llm-api.arc.vt.edu/api/v1`,
  `ARC_LLM_MODEL=gpt-oss-120b`, and your personal key in `ARC_LLM_API_KEY` instead of the job key) and restart `serve`. Upload the milk frother once to confirm it loads from the saved result.
- Guide questions asked before are cached; a new question needs the live API. Ask your demo questions once the night before.
- Backup with no network: `python run_sysml.py serve --mock` (offline fake model; numbers and wording are not real, so say so).
  `MOCK_DELAY=2.5` slows it down so the progress screen is visible.
- If you start a cluster job, `scancel <jobid>` afterwards.

**Steps**

| # | do | point out |
|---|---|---|
| 1 | Landing page: drop `examples/milk_frother.sysml` | accepted types and size stated up front; file checked in the browser |
| 2 | Progress screen (or the replay) | elapsed timer, four-step checklist, live agent statuses; hover a status word for its meaning |
| 3 | Pipeline strip → **Show details** on the validation panel | the two gates per pillar, attempts, and what the validator flagged |
| 4 | **Overview** tab | system of interest, step-by-step operation, findings (rule-based vs. agent findings are tagged), glossary |
| 5 | **Structure** → internal structure; click `jug` | Inspector on the right: type, owner, relations, source line, each analyst's note |
| 6 | **Requirements** → filter **Unsatisfied**, then **Unverified** | `cleanability` is unsatisfied; `cycleTime` and `surfaceTemp` are satisfied but unverified |
| 7 | **Behavior** → state machine | triggers on transitions: `StartPressed`, `TempReached`, `CycleDone`, `OverTemp` (heating → off) |
| 8 | **Source** tab | the selected element's line highlighted: every claim traces back to the file |
| 9 | Guide: **Project Manager** + Novice → "What is at risk for the schedule?" | audience banner; **Fact check** (claims supported); amber **Not in the model, or assumed** list |
| 10 | **Quiz** tab: pick an answer, press Check answer; get one wrong on purpose | every choice is explained with the file's source line; this is how we will measure understanding in the user study |

**Closing line:** "The diagrams and trace tables come straight from the parser. Every agent analysis was checked against
the file by a second model, and every guide answer was fact-checked claim by claim. The tool shows you which is which."
