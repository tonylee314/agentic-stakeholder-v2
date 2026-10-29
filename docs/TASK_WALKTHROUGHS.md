# SysML Lens: task walkthroughs and interface audit

Two uses: (A) a **cognitive walkthrough** you or I run alone, asking Norman's four questions at every step, and
(B) a **usability session** with one real mechanical engineer, project manager and systems engineer.
All three tasks use `examples/milk_frother.sysml`. Success checks come from facts the parser reads out of the file, so they
hold whichever model is running. Start each session from the landing page, with no help and no hints.

**The four questions at every step (cognitive walkthrough):**
1. Will the person try to do the right thing? (is the goal formed, is the next action plausible?)
2. Will they notice that the right control is available? (signifier)
3. Will they connect that control with the thing they want? (mapping, wording)
4. After acting, will they see that it worked and what changed? (feedback)

## Task 1: Mechanical engineer

**Scenario.** "You own the heating and whisk hardware of this milk frother. Find out what crosses the boundary between the
power base and the jug, and whether the surface-temperature requirement is covered."

| Step | Expected action | What to watch for |
|---|---|---|
| 1 | Pick **milk frother**; wait for the analysis | Do they know how long to wait? Do they read the progress checklist? |
| 2 | Read the Overview, open **Structure** → internal structure | Do they find the diagram without being told? Do they try to click parts? |
| 3 | Click `jug`; read the Inspector (relations) | Do they notice the Inspector opened on the right? |
| 4 | Open **Requirements**, find `surfaceTemp` | Do they use the table, the filter chips or the graph? |
| 5 | In the guide choose **Mechanical Eng.** + their level, ask "Which parts do I own?" or use a starter question | Do they notice the audience banner? Do they use a starter question or type their own? |

**Success (parser facts).** Names the `heating` interface from the base's coil port to the jug's heat port, the torque link from the
base to the whisk, and the milk flow from jug to whisk. States that `surfaceTemp` is satisfied by `Lid` but has no verification case.
Finishes in about 5 minutes with no help.

**Ask afterwards.** "What did you think 'validated' meant?" "Which of these answers would you check against the file yourself?"

## Task 2: Project manager

**Scenario.** "Your manager asks which requirements are at risk before Friday's design review."

| Step | Expected action | What to watch for |
|---|---|---|
| 1 | Pick the example | Do they read the status line under the agent cards? |
| 2 | Read the **Validation** line ("4 of 4 pillars validated") and decide whether to trust the result | Do they open it? Can they say what "validated" means? |
| 3 | **Requirements** tab → filter **Unsatisfied** then **Unverified** | Do they see the filter chips? Do they read the status badges correctly? |
| 4 | Guide: **Project Manager** + Novice, ask "What is at risk for the schedule?" | Is the answer in language they can repeat to a manager? |

**Success (parser facts).** Names `cleanability` as unsatisfied, and `cycleTime` and `surfaceTemp` as satisfied but unverified.
Can say whether the analysis was validated and what that did and did not check. Finishes in about 4 minutes.

**Ask afterwards.** "What would you do next?" "What would make you distrust this page?"

## Task 3: Systems engineer

**Scenario.** "Before the review, check this model for consistency: traceability, interfaces and modes."

| Step | Expected action | What to watch for |
|---|---|---|
| 1 | Pick the example; open **Validation → Show details** | Do they find the details? Do they understand the two gates? |
| 2 | Read **Findings** on the Overview | Can they tell rule-based findings from agent findings (the small source tag)? |
| 3 | **Requirements** → trace graph; **Behavior** → state machine | Do they find the triggers on the transitions (`StartPressed`, `TempReached`, `CycleDone`, `OverTemp`)? |
| 4 | Guide: **Systems Eng.** + Expert, ask "Which interfaces connect which subsystems?" | Do they check the answer against the diagram or the Source tab? |

**Success (parser facts).** Finds the unconnected `mainsIn` port, the unsatisfied `cleanability`, the two unverified requirements,
and the `heating → off` transition on `OverTemp`. Opens the Source tab at least once to confirm a claim.

**Ask afterwards.** "Did you ever want to correct the tool? Was it easy to see where a statement came from?"

## Observation sheet (one row per task)

| Measure | How |
|---|---|
| Time on task (min:sec) | stopwatch from landing page to the person saying "done" |
| Wrong clicks / dead ends | count clicks on non-interactive things, or tabs left without finding what they needed |
| Help requests | each time the person asks "can I click that?" or "is it still running?" |
| Success | yes / partly / no against the parser facts above |
| Quotes | exact words at each hesitation |

Severity for any problem: **0** cosmetic, **1** slowed them, **2** made them fail or guess, **3** made them trust something wrong.

## Study instruments

Satisfaction alone does not show that someone understood the model (Hoffman et al. 2018). These instruments measure
understanding, calibration and workload, so a session gives evidence beyond "did they like it".

### Pre/post understanding quiz (mental-model measure)

1. **Pre-test.** Open the analysis, but go straight to the **Quiz** tab before the person uses any view or the guide. They answer one set
   of 5 under **All**. Note the set number (Next set increments it by 5).
2. **Task.** Run Task 1, 2 or 3 above.
3. **Post-test.** Back on the Quiz tab, they answer a **different** set (press Next set once), so the questions are not repeated.
4. Optional: one set under **What's missing**. A correct answer here is "The model does not specify this"; it checks whether people
   notice what the file leaves out instead of trusting the tool to fill gaps.

The gain is post-test accuracy minus pre-test accuracy. Keep the sets in the same order for every participant, or counterbalance
(half get set 1 then 2, half set 2 then 1) so set difficulty does not pass for learning.

**Saved data.** Every answer is appended to `results_sysml/<key>/quiz.jsonl`, one JSON object per line:

| field | meaning |
|---|---|
| `t` | time of the answer |
| `item` | question id (`<kind>:<hash>`, stable for the same file) |
| `kind` | question type: satisfy, verify, type_of, contains, connected, trigger, next_states, after, value, abstain |
| `choice` | the option letter picked |
| `correct` | true or false |
| `confidence` | empty: the Quiz tab no longer asks. Old files may hold 1 to 5 |
| `seconds` | time from the question appearing to "Check answer" |
| `session` | random id per open Quiz tab; write it on the observation sheet next to the participant code. A reload starts a new id |

### Confidence calibration (optional; not collected by the app)

The Quiz tab no longer asks "How sure are you?". If the study needs calibration, have participants say a 1 to 5 confidence aloud for each question and record it on the observation sheet next to the item id, then compute these from `quiz.jsonl` plus the sheet (or ask for the rating to be added back as an optional step):
- **Mean confidence when right vs when wrong.** Well calibrated: clearly higher when right.
- **Overconfidence** = mean confidence rescaled to 0–1 as (c−1)/4, minus the share answered correctly. Positive values mean the
  person felt surer than they were.
- Count **confident errors**: wrong answers rated 4 or 5. These are the cases where the tool may have produced trust it had not earned,
  so tie each one back to the screen or answer the person relied on (severity 3 above).

### NASA-TLX (workload), after each task

Six scales, 0–20 (left = low, right = high; for Performance, left = perfect, right = failure). Use the raw, unweighted mean.

| scale | question |
|---|---|
| Mental demand | How mentally demanding was the task? |
| Physical demand | How physically demanding was the task? |
| Temporal demand | How hurried or rushed was the pace of the task? |
| Performance | How successful were you in accomplishing what you were asked to do? |
| Effort | How hard did you have to work to accomplish your level of performance? |
| Frustration | How insecure, discouraged, irritated, stressed and annoyed were you? |

### Creativity Support Index (subset), once at the end

Three CSI factors (Cherry & Latulipe 2014) that fit an explanation tool, plus two added Control items. Two statements each, rated
1 (strongly disagree) to 10 (strongly agree). Report each factor as the sum of its two ratings (2–20). The full CSI's paired-factor
comparison is not used, so do not report a single weighted CSI score.

| factor | statements |
|---|---|
| Results worth effort | "I was satisfied with what I got out of the system or tool." / "What I was able to produce was worth the effort I had to exert to produce it." |
| Exploration | "It was easy for me to explore many different ideas, options, designs, or outcomes, using this system or tool." / "The system or tool was helpful in allowing me to track different ideas, outcomes, or possibilities." |
| Enjoyment | "I would be happy to use this system or tool on a regular basis." / "I enjoyed using the system or tool." |
| Control (added) | "I felt in control of what the tool told me." / "I could tell where each statement came from and how far to trust it." |

Control is **not a CSI factor**: these two items are ours and ask about the fact check and the source links. Report them separately.
Check the statement wording against the published CSI before running sessions.

### Session order

Consent → pre-test quiz → Task (with observation sheet) → NASA-TLX → post-test quiz → next task (repeat TLX after each) →
CSI subset → "Ask afterwards" questions. About 30–40 minutes for all three tasks.

## Interface audit (what changed in the React/shadcn version)

| # | Finding (Norman) | Fix | Status |
|---|---|---|---|
| 1 | Execution: accepted file types unclear; a wrong file failed only after a server round trip | Types and size limit stated on the drop zone; checked in the browser before upload with a message that says what to do | Fixed |
| 2 | Feedback: a 1 to 3 minute run showed a skeleton and a raw log, with no expectation set | Instant "Analyzing" state, elapsed timer, four-step checklist, plain-language activity log, page title shows state | Fixed |
| 3 | Conceptual model: "validated", "auto only", "redo" were unexplained jargon | Hover/focus definition on every status word; the panel explains the two gates in plain language | Fixed |
| 4 | Signifiers: requirement rows were clickable only by clicking the row; graph navigation was invisible | Requirement names are real buttons; graph has Fit and zoom buttons with labels; element chips say "Inspect …" | Fixed |
| 5 | Modes: audience and level persist but were easy to forget | Banner "Answering as … at … level" in the guide; every answer is tagged with its audience | Fixed |
| 6 | Knowledge in the head: users had to invent questions | Starter questions per audience (from `personas/*.md`) and follow-up chips on every answer | Fixed |
| 7 | Error prevention: "New file" silently reloaded the page | Confirmation dialog when there is work to lose | Fixed |
| 8 | Discoverability: a collapsed validation panel could hide a failed pillar | Opens itself when a pillar is rejected; labelled "Show details" / "Hide details"; remembers your choice | Fixed |
| 9 | Keyboard and screen reader: custom controls | Tabs, toggle groups, collapsibles and dialogs now come from shadcn/Base UI (keyboard operable, labelled); status tooltips are focusable | Fixed; not tested with a screen reader |
| 10 | Graph nodes are canvas-only, so not keyboard reachable | None yet. The Requirements table, Packages tree and Source view reach the same elements by keyboard | **Open** |
| 11 | No way to copy or export an answer | None yet | **Open** |
| 12 | Phone layout: top bar overflowed at 390 px | File name hidden and spacing tightened on small screens | Fixed |

None of this has been tested with real users yet; sessions A and B above are how to find out what the audit missed.
