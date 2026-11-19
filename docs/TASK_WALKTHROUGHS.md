# SysML Lens: task walkthroughs and interface audit

Two uses: (A) a **cognitive walkthrough** you or I run alone, asking Norman's four questions at every step, and
(B) a **usability session** with one real mechanical engineer, project manager and systems engineer.
All three tasks use `examples/milk_frother.sysml`. Success checks come from facts the parser reads out of the file, so they
hold whichever model is running. Start each session from the landing page, with no help and no hints. After the analysis the app opens on the **Overview** tab, and the **Final report** for the audience in the top bar is the last tab.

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
| 2 | Set **I am a** to Mechanical Engineer if it is not set; open the **Final report** tab (start with its "System structure and interfaces" section), then open **Diagrams** → Internal block diagram → `MilkFrother` | Do they read the report or leave it at once? Do they find the diagram without being told? Do they try to click parts? |
| 3 | Click `jug`; read the Inspector (relations) | Do they notice the Inspector opened on the right? |
| 4 | In **Diagrams**, open the Requirement diagram or the **Requirements table** under it, find `surfaceTemp` | Do they use the diagram, the table or its filter chips? |
| 5 | In the guide ask "Which parts do I own?" or use a starter question | Do they notice the audience menu in the top bar? Do they use a starter question or type their own? |

**Success (parser facts).** Names the `heating` interface from the base's coil port to the jug's heat port, the torque link from the
base to the whisk, and the milk flow from jug to whisk. States that `surfaceTemp` is satisfied by `Lid` but has no verification case.
Finishes in about 5 minutes with no help.

**Ask afterwards.** "What did you think 'validated' meant?" "Which of these answers would you check against the file yourself?"

## Task 2: Project manager

**Scenario.** "Your manager asks which requirements are at risk before Friday's design review."

| Step | Expected action | What to watch for |
|---|---|---|
| 1 | Pick the example; the app opens on **Overview**, and the **Final report** tab holds the report for the audience in the top bar | Do they read the status line under the top bar? |
| 2 | Read the **Validation** line ("4 of 4 pillars validated") and decide whether to trust the result | Do they open it? Can they say what "validated" means? |
| 3 | **Diagrams** → **Requirements table** (under the Requirement diagram) → filter **Unsatisfied** then **Unverified** | Do they see the filter chips? Do they read the status badges correctly? |
| 4 | Top bar: **Project Manager**; read the report's "Requirements and traceability" and "Open points and next steps" sections, then in the guide ask "What is at risk for the schedule?" | Is the answer in language they can repeat to a manager? |

**Success (parser facts).** Names `cleanability` as unsatisfied, and `cycleTime` and `surfaceTemp` as satisfied but unverified.
Can say whether the analysis was validated and what that did and did not check. Finishes in about 4 minutes.

**Ask afterwards.** "What would you do next?" "What would make you distrust this page?"

## Task 3: Systems engineer

**Scenario.** "Before the review, check this model for consistency: traceability, interfaces and modes."

| Step | Expected action | What to watch for |
|---|---|---|
| 1 | Pick the example; open the status line's **Details**, then **Validation → Show details** | Do they find the details? Do they understand the two gates? |
| 2 | Read **Findings** on the Overview | Can they tell rule-based findings from agent findings (the small source tag)? |
| 3 | **Diagrams** → Requirement diagram, then State machine diagram → `FrotherStates` | Do they find the triggers on the transitions (`StartPressed`, `TempReached`, `CycleDone`, `OverTemp`)? |
| 4 | Top bar: **Systems Engineer**; read the report's "Requirements and traceability" and "Open points and next steps" sections, then in the guide ask "Which interfaces connect which subsystems?" | Do they check the answer against the diagram or the Source tab? |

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

The study instruments and the session plan are in [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md).

## Interface audit (what changed in the React/shadcn version)

| # | Finding (Norman) | Fix | Status |
|---|---|---|---|
| 1 | Execution: accepted file types unclear; a wrong file failed only after a server round trip | Types and size limit stated on the drop zone; checked in the browser before upload with a message that says what to do | Fixed |
| 2 | Feedback: a 1 to 3 minute run showed a skeleton and a raw log, with no expectation set | Instant "Analyzing" state, elapsed timer, four-step checklist, plain-language activity log, page title shows state | Fixed |
| 3 | Conceptual model: "validated", "auto only", "redo" were unexplained jargon | Hover/focus definition on every status word; the panel explains the two gates in plain language | Fixed |
| 4 | Signifiers: requirement rows were clickable only by clicking the row; graph navigation was invisible | Requirement names are real buttons; diagrams have Fit and zoom buttons with labels; element chips say "Inspect …" | Fixed |
| 5 | Modes: the audience persists but was easy to forget | The menu stays in the top bar; every answer carries a badge for the audience it was written for (the experience level was later removed) | Fixed |
| 6 | Knowledge in the head: users had to invent questions | Starter questions per audience (from `personas/*.md`) and follow-up chips on every answer | Fixed |
| 7 | Error prevention: "New file" silently reloaded the page | Confirmation dialog when there is work to lose | Fixed |
| 8 | Discoverability: a collapsed validation panel could hide a failed pillar | The one-line summary changes color and names any rejected or unchecked pillar; labelled "Show details" / "Hide details"; remembers your choice | Fixed |
| 9 | Keyboard and screen reader: custom controls | Tabs, toggle groups, collapsibles and dialogs now come from shadcn/Base UI (keyboard operable, labelled); status tooltips are focusable | Fixed; not tested with a screen reader |
| 10 | Graph nodes are canvas-only, so not keyboard reachable | Diagram elements are SVG groups with `role="button"`: Tab moves between them, Enter or Space selects. The Requirements table, Containment tree and Source view also reach the same elements. Final report figures are images with alternative text | Fixed in code; not tested with a screen reader |
| 11 | No way to copy or export an answer | The Final report can be downloaded as Markdown and printed to PDF; a Guide answer still cannot be copied or exported | **Open** for answers |
| 12 | Phone layout: top bar overflowed at 390 px | File name hidden and spacing tightened on small screens | Fixed |

Sessions A and B above are how to find out what the audit missed.
