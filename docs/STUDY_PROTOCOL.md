# SysML Lens pilot study protocol

A researcher can run a session from this file alone. It covers the purpose, the session script, every instrument with
its wording and scoring, the participant-free checks on report quality (RQ1), the data sheet, the analysis plan, the
limits, and the pre-session checklist.

Status: draft for the researcher's review. Nothing here has been run with a participant.

Wording status. Items copied from a published instrument carry the source they were read from (section 13). An item
tagged **[verify wording against the original publication]** was read only from a secondary page, or two sources
disagreed, so check it against the original before the first session.

## 1. Purpose, research questions and measures

SysML models are hard for people who do not model to read. SysML Lens reads a SysML v2 textual model and produces a
role-specific Final Report (a short summary of paragraphs and figures), views, and a question guide for three roles: mechanical engineer (ME), project manager
(PM) and systems engineer (SE).

- **RQ1.** Can an agentic system generate faithful, role-specific explanations of SysML models for the SE, ME and PM roles?
- **RQ2.** To what extent does adding a role-specific explanation (the Final Report) to the traditional SysML diagrams improve comprehension and accuracy on model questions for those roles?

**Pilot design (fixed).** N = 3, one participant per role. Single group, before and after, one tool in both exposures.
Before (baseline): the participant studies the milk frother model (`examples/milk_frother.sysml`) in the SysML Lens
**Diagrams tab only**, which draws the nine traditional SysML diagram types in Cameo notation (the frother has eight; it has
no sequence diagram). The Overview tab and the side panel (Stakeholder guide, Inspector, Quiz) stay closed. After: the same
Diagrams tab plus the participant's role Final Report. The only difference between the two exposures is the report. This
is a feasibility pilot that sets up a counterbalanced study. It supports descriptive reporting only (section 10). The
baseline is the tool's own draw of the traditional notation, not a model made in an external MBSE tool (section 11).
What the Diagrams tab draws is in [DIAGRAMS.md](DIAGRAMS.md); Appendix A checks that it draws every fact of the file.

**The Final Report the participant sees (version 3, `docs/REPORT_SPEC.md`).** A summary for the reader's role in eight body
sections of paragraphs: an executive summary (detailed prose: the bottom line, what the model holds for that role, what each later
section covers and the largest gaps), five sections for the role's concerns, each with at least one figure, an "Open points and
next steps" section, and "Model organization" (the packages and the package figure), then a reference appendix of plain
tables. The three roles differ in section order, depth and emphasis, not in what the model holds.
Elements are named in plain words with the technical name in parentheses on first mention in a section. Detail beyond
the summary is in the appendix and in the other SysML Lens tabs. The report holds no model-written text by default: it is
a fixed, researcher-approved report per role, built from the parser with the researcher's plain-names file. This is consistent
with the Wizard of Oz decision of 2026-11-16: each role gets a researcher-curated report. RQ1 faithfulness is measured
separately, with the notes switch on, and on the Guide answers and the pillar analysis (section 8).

NASA-TLX and the Creativity Support Index are not used. If "less overwhelming" needs evidence, item SF3 in section 6
covers perceived effort.

| RQ | Construct | Instrument | When collected | How scored |
|---|---|---|---|---|
| RQ2 | Comprehension and accuracy on model questions | Multiple-choice quiz, one set of 10 per role, the same questions after each exposure, section 3 | After the diagrams-only exposure and after the diagrams-plus-report exposure | Percent correct; which questions changed from wrong to right or right to wrong; gain = after minus before |
| RQ2 | Confidence in understanding the model and answering questions about it | Task-specific self-efficacy scale adapted from the New General Self-Efficacy scale, 8 items, section 4 | Before and after the report exposure (pre right after quiz A, post right after quiz B) | Mean of 8 items (1 to 5); post minus pre |
| Context for RQ2 | Usability of the tool | System Usability Scale, 10 items, section 5 | After, once | SUS score 0 to 100 |
| Context for RQ2 | Perceived usefulness | One item from the Davis (1989) usefulness scale (PU4), section 6 | After, once | Item level |
| Context for RQ2 | Willingness to adopt | One study-written item (ITU1), section 6 | After, once | Item level |
| Context for RQ2 | Trust in the tool | One item from the Hoffman et al. trust scale (TR3), section 6 | After, once | Item level |
| Context for RQ2 | Satisfaction with the explanation | One item from the Hoffman et al. Explanation Satisfaction Scale (ES2), section 6 | After, once | Item level |
| Context for RQ1 and RQ2 | Role fit, perceived effort | Two study-written items (SF1, SF3), section 6 | After, once | Item level only, reported separately |

## 2. Session script

Target 55 minutes of scheduled time plus a 5-minute buffer, so a session fits 60 minutes. One participant at a time,
one facilitator (the researcher). Use a timer that the participant can see for the two fixed-time exposures.

| Clock | Min | Step | Collected |
|---|---|---|---|
| 0:00 | 4 | 1. Consent and background questions | Consent, background form |
| 0:04 | 8 | 2. Diagrams tab only, fixed time | Facilitator log |
| 0:12 | 8 | 3. Quiz, first time (closed book) | Quiz answers, before |
| 0:20 | 2 | 4. Self-efficacy, pre | SE pre |
| 0:22 | 8 | 5. Diagrams tab plus the role's Final Report, same fixed time | Facilitator log |
| 0:30 | 8 | 6. Quiz, second time (closed book) | Quiz answers, after |
| 0:38 | 2 | 7. Self-efficacy, post | SE post |
| 0:40 | 3 | 8. SUS | SUS |
| 0:43 | 5 | 9. Likert items | Six items; about 2 minutes, the rest is slack for reading and clarifying |
| 0:48 | 5 | 10. Open questions | Open answers |
| 0:53 | 2 | 11. Debrief | Debrief notes |
| 0:55 | 5 | Buffer | |

Cut a step's time only by shortening the quiz or open questions, never the two exposures, which must be equal.
Choose the exposure length in the dry run (8 minutes is the default) and keep it for all sessions.

### Setup before the participant arrives (not timed)

- SysML Lens running with the milk frother analysis loaded and saved. The app opens on the Overview tab after an analysis,
  so switch to the **Diagrams** tab before step 2. Use the same browser profile and window size for every participant, and
  leave the toolbar choices (such as "Hide documentation") at their defaults: they are kept per browser in `localStorage`.
- Hide the side panel (Stakeholder guide, Inspector, Quiz) with the top bar button "Hide side panel" (shortcut Ctrl+\)
  before step 2. It stays hidden through steps 2 to 10 and is restored only at step 11 (the debrief), when the Quiz may be
  opened if the participant asks. The app keeps the choice between visits, so check it on screen at the start of each
  session.
- The participant's role report is already generated (section 12) but is not opened until step 5. The Overview, Source and
  Final report tabs stay unopened in step 2.
- The survey form open on a separate screen or window from the model, so the participant can answer without the model
  visible.
- Participant code written on the log (P01, P02, P03). Never write the name on any data sheet.

### Rules for the facilitator in every step

The facilitator must not:

- give hints, point at diagrams, or say where to look or which diagram to open (the only tab instructions are the ones
  written in the step scripts below);
- explain the model, a SysML symbol, an element name or a SysML Lens control, including the side-panel button;
- say whether any quiz answer is right or wrong, or react to answers by face, voice or note-taking pace;
- say how many questions there are of each kind, or what the questions will be about;
- compare the two tools or say what the participant "should" notice in the second one;
- show the side panel, or open the Quiz tab or the Guide, in either exposure or before step 11. The facilitator uses the
  side-panel button only before step 2 and at step 11, never while the participant is working.

Standard reply to any question about the model or the tool: "I can't help with that during the exercise. That is on
purpose, so everyone gets the same experience. Do what you would do if I were not here." Logistics questions (time left,
how to move to the next page of the form) can be answered. Write down every question the participant asks.

If a participant is silent, stuck or frustrated, do nothing. If a technical fault stops the exposure, pause the timer,
fix the fault, restart the clock from where it stopped, and log it.

### Step 1. Consent and background (4 min)

Say: "Thank you for helping. I am testing a tool that explains engineering models to people in different roles. I am
testing the tool, not you. You can skip any question and stop at any time. We will look at a small model of a milk
frother twice, answer short questions each time, and then I will ask what you thought. It takes about an hour. I cannot
answer questions about the model during the exercise. That is deliberate. Your answers are stored under a code, not your
name."

Have the participant read and sign the consent form approved by the human-subjects office (section 12). Then give the
background form.

**Background form (copy into the survey tool).**

| Code | Question | Response |
|---|---|---|
| B1 | Which role do you work in most? | Mechanical engineer / Project manager / Systems engineer / Other (specify) |
| B2 | Years of experience in that role | Number |
| B3 | Have you read or worked with SysML models (any version)? | Never / Seen diagrams only / Read models regularly / Built models |
| B4 | Have you used Cameo or another MBSE modeling tool? | Never / Seen it shown / Used it occasionally / Use it regularly |
| B5 | Which version of SysML have you used, if any? | None / SysML v1 / SysML v2 / Both |
| B6 | Have you seen a milk frother model before today? | Yes / No |
| B7 | How do you usually get information out of a model you did not build? | Free text |

### Step 2. Diagrams tab only (8 min)

Say: "This is a model of a countertop milk frother, drawn as SysML diagrams. Study it for 8 minutes so that you could
answer questions about how it is built, how it behaves and what it has to meet. You can open any diagram in the Diagrams
tab. Please use only the Diagrams tab: do not use the other tabs or the panel on the right. When the time is up I will
close it and ask you questions without the model on screen."

The Overview tab and the side panel stay closed (the panel is already hidden, see the setup). If the participant opens
another tab or the panel, say the standard reply, return to the Diagrams tab, and log it. "Any diagram" includes the two
table entries the Diagrams list adds (the requirements table and the containment tree), which are part of the Diagrams
tab. Start the timer. At 7 minutes say only "One minute left." At 8 minutes say "Time. Please close the model." Log the
entries of the Diagrams list the participant opened, in order, and the questions asked. The tool keeps no log of this, so
the facilitator writes it down as it happens.

### Step 3. Quiz, first time (closed book, about 8 min)

Move the model out of view (switch the screen to the survey window). Say: "Now I will give you 10 questions about the model you just studied. Pick the one best
answer for each. Please do not look anything up. If you are not sure, give your best guess. I will not tell you which
answers are right."

Present the quiz for the participant's role from the survey form. Do not say that the questions will come back. Show no feedback after an answer. Log the start and end time. Scoring is in section 3.

### Step 4. Self-efficacy, pre (2 min)

Say: "Next, please say how much you agree with each statement about this model, as you feel right now." Present the 8
adapted items (section 4).

### Step 5. Diagrams tab plus the role's Final Report (8 min)

Say: "Now you will see the same model again, in the same tool, with one addition. The tool has written a report for your
role, [mechanical engineer / project manager / systems engineer]. It is in the Final report tab. Study the model for 8
minutes using the report and the Diagrams tab, with the same goal as before: so that you could answer questions about how
it is built, how it behaves and what it has to meet. Please do not use the other tabs or the panel on the right. When the
time is up I will close it and ask you some questions."

The side panel stays hidden, so the two exposures differ only in the report. Start the timer on the Final Report tab. Use
the same time warnings as step 2. Log the tabs opened and the entries of the Diagrams list opened, in order, and the
questions asked (again by hand). If the participant opens the Overview or Source tab, the Guide or the Quiz, say the
standard reply, close it, and log it. The "Open in Inspector" buttons in the report tables need the side panel, so they do
nothing visible while it is hidden; do not explain this.

### Step 6. Quiz, second time (closed book, about 8 min)

Say: "Now some questions about the same model. Same rules: one best answer, best guess if unsure, no looking anything up,
and I will not say which are right." Present the same questions with the question order and the option order shuffled.
Log the times. In the debrief ask: "While you used the second tool, did you look for the answers to particular questions?"
and record the answer.

### Step 7. Self-efficacy, post (2 min)

Say: "Please rate the same statements again, as you feel right now." Present the same 8 adapted items.

### Step 8. SUS (3 min)

Say: "By SysML Lens I mean the tool you used in both parts, the diagrams and the report. Please answer quickly with your first reaction." Present
the 10 SUS items (section 5).

### Step 9. Likert items (2 min, 5 min allowed)

Say: "These statements are about the report and the tool. There are no right answers." Present the six items in the table at the start of section 6.

### Step 10. Open questions (5 min)

Ask the eight questions in section 7 aloud, in order. Type the answer as close to word for word as you can, or record
audio only if the human-subjects office has approved it and the participant has agreed. Do not defend the tool, explain
it, or correct a misunderstanding. Allowed prompts: "Can you say more?" and "Can you give an example?"

### Step 11. Debrief (2 min)

Say: "Thank you. The purpose was to see whether a report written for your role helps people understand a model like this.
Both parts showed the same model in the same tool; the second one added the report. You may now ask me anything about the
model, and if you like I can show you the quiz answers." Only now may the side panel be shown again and the Quiz tab
opened, and only if the participant asks. Ask: "Which figures in the report
helped you, and which did not?" and "Was any question unclear or confusing?" and "Is there anything you want to add or
take back?" Ask the participant not to describe the exercise to
people who may take part. Thank them.

## 3. Comprehension quiz

### What the tool provides and why it is not used to deliver the quiz

The Quiz tab in SysML Lens builds multiple-choice questions from the parser with `sysml_agents/evalset.py` and logs each
answer to `results_sysml/<key>/quiz.jsonl`. It is not suitable as the test itself, for three reasons found by reading
`sysml_agents/server.py` and `web_src/src/components/quiz.tsx`:

1. After every answer it shows the correct answer, a note on each choice and the source line of the file. It teaches
   the answer, so it would contaminate the second quiz (and the first if the participant saw the tool first).
2. After a wrong answer it offers "Explain in more detail", which is a live model call.
3. It cannot be told which items to show. `GET /api/quiz/{key}` selects by count, offset and topic only, in a
   round-robin over kinds, so a fixed set of 10 questions cannot be pinned through it.

So the quiz is delivered through the survey tool from frozen forms made offline from the same item builder. The Quiz
tab stays closed to the participant for the whole session and is opened only at the debrief, if asked. Because the
participant does not use the Quiz tab, the `quiz.jsonl` log is not a data source in this pilot.

### Question kinds in `evalset.py`

Read from `sysml_agents/evalset.py` when this protocol was written. Item fields: `id` (`<kind>:<hash of the question>`),
`category`, `kind`, `question`, `gold`.

| Kind | Category | Asks | Answer type |
|---|---|---|---|
| `satisfy` | requirements | Which element satisfies requirement R (or none) | element id(s) |
| `verify` | requirements | Which verification case verifies requirement R (or none) | element id(s) |
| `req_status` | requirements | Whether requirement R is satisfied and verified, one of four fixed statuses | value |
| `req_count` | requirements | How many requirements the model states, or how many are unsatisfied, unverified, both satisfied and verified, or satisfied but not verified | value (a small integer) |
| `req_of` | requirements | Which requirement a given element satisfies (only when it satisfies exactly one and at least three others exist) | element id |
| `type_of` | structure | The definition (type) of a part usage | element id |
| `contains` | structure | Which parts a block contains directly | element ids |
| `connected` | structure | Which port a given port is connected to | element id |
| `value` | structure or requirements | The value the model gives an attribute | value |
| `trigger` | behavior | Which event triggers a transition between two states | value |
| `next_states` | behavior | Which states a state can go to next | element ids |
| `after` | behavior | Which action comes right after another in an activity | element id |
| `abstain` | unanswerable | An attribute the model never gives (for example mass); correct answer is "The model does not specify this" | abstain |
| `port_of` | structure | Which part declares a given port | element id |
| `crosses` | structure | What type crosses a connection or flow between two parts (interface, port or item type, as the file states it) | element id |
| `unconnected` | structure | Which of the listed ports is not connected to anything | element id |

`port_of`, `crosses` and `unconnected` were added on 2026-11-15, and `contains` and `connected` were widened. `req_status`,
`req_count` and `req_of` were added later that day. With all of them the milk frother gives 58 items and the delivery drone 46.
`unconnected` and `req_of` have a single item for the milk frother, so each can be asked once. Re-read
`evalset.py` before freezing the quiz and treat any kind it defines as available.

### Role-relevant kinds

| Role | Role-relevant kinds | Why |
|---|---|---|
| Mechanical engineer | `contains`, `connected`, `value`, `port_of`, `crosses`, `unconnected` | Parts, interfaces and what crosses them, attribute values, loose ports |
| Project manager | `satisfy`, `verify`, `abstain`, `req_status`, `req_count`, `req_of`, and the `value` items in the requirements category (`req_value` in the quiz scripts) | Which requirements are covered and checked, how many are at risk, what each requirement demands, which part carries which requirement, and what the model does not say |
| Systems engineer | All kinds, with `trigger` and `next_states` as the behavior kinds | The SE owns traceability, interfaces and behavior |

### How the quiz is drawn

Each role has one quiz of 10 questions, asked after the diagrams-only exposure and again after the diagrams-plus-report exposure. The questions are the
same, so the change on each question can be read directly: list the questions a participant got wrong at first and right
the second time, and the reverse. The price is that a participant who has seen the questions once can look for their
answers during the second exposure and may remember them. Section 11 states this. Quiz scores are not comparable across
roles; they are compared within a person.

1. **Draw once, in advance.** Run `make_final_quiz.py` (Appendix B) with a recorded seed before the first session. It
   reads the model file, builds the questions with `evalset.build_items` and `evalset.quiz_item`, and drops any item whose
   rendered quiz has fewer than four options (chance level above 25%).
2. **Kinds per role.** The targets in the script are: mechanical engineer: connected 2, port_of 2, contains 1, crosses 1,
   unconnected 1, value 2, abstain 1. Project manager: req_status 2, req_count 2, satisfy 1, verify 1, req_of 1, abstain
   1, requirement-limit values 2. Systems engineer: satisfy, verify, trigger, next_states, after, connected, type_of,
   contains, crosses and port_of, one each. If a target cannot be met, the script tops up with another question of one of
   the role's kinds; read the line it prints per role.
3. **No question gives away another.** Two questions conflict, and are not drawn together, when one's correct answer is an
   element the other question quotes, when both are about the same requirement, or when both ask about the same element.
   This catches a connection asked from both ends, and a question such as "what crosses the connection between A and B"
   next to "which port is B connected to".
4. **Fix the draw.** The script saves `final_quiz.json` (ids, options, answer key, seed, and the SHA-256 of the model file
   and of `evalset.py`). Options are generated from the file and the item id, so they are stable only while `evalset.py`
   and the model file are unchanged. If either changes, redraw and restart the pilot.
5. **Sanity check.** Before the first session, have someone who is not a participant answer each role's quiz with
   `milk_frother.sysml` open. Every item should be answerable from the file. Replace an item that is not, then redraw with a
   new recorded seed. Also check each item against that role's report, as recorded under "Quiz fit with the version 3
   report (executive summary)" below.
6. **Order.** The first administration uses the order in `GOOGLE_FORMS_QUIZ.md`. For the second, build a copy of the form
   with the questions and the options shuffled.
7. **Show the participant the question and options only.** Never show the kind, the id, or the key.

Known weaknesses in the current questions: options for "nothing" questions are sometimes elements that are plainly the
wrong type (for example a part offered as a verification case), and some abstain options are not masses (for example
"$120"), which lets a careful reader pick "The model does not specify this" by elimination. The mechanical engineer's quiz
has two such mass questions. Fixing option generation is a change to `evalset.py` and is outside this protocol.

### Delivery

The quiz is one survey page per role, used twice (two copies of the form, the second with shuffled order, so each time is a separate submission). One question per screen or one page. No feedback after an
answer, no score shown, no way to see the key. Closed book: the participant cannot see the diagrams, the report or the
file while answering. (An open-book quiz would measure lookup, not comprehension.) Chance level is 25% with four options.
There is no negative marking.

### Scoring

For each participant and each administration (before, after):

- **Percent correct overall** = correct items / 10 x 100.
- **By kind:** correct out of items, as a count (for example 1 of 2). Do not turn counts this small into percents.
- **Role-relevant percent** = correct items whose kind is role-relevant / role-relevant items in the set x 100.
- **Gain** = percent after minus percent before, overall and role-relevant, in percentage points.
- **Item changes:** the questions that went from wrong to right, right to wrong, wrong to wrong and right to right, listed by question.
- **Ceiling flag:** if the first administration overall or role-relevant is at or above 90%, mark the pilot result "near ceiling" (section 11).
  The 90% line is this protocol's working choice, not a published standard.
- Secondary: time to finish each time, from the log.

### Quiz fit with the version 3 report (executive summary)

The version 3 report is a summary, so not every fact the quiz asks for is in its body. Since 2026-11-19 section 1 of every role report is a detailed executive summary, and the package paragraph and package figure sit in a last body section, "Model organization" (section 8). This section records, for each of the 30 questions in `study_sets/final_quiz.json`, where the participant can find the fact in their role's report. It was re-checked on 2026-11-19 against the three regenerated samples in `docs/report_samples/` (mock backend; the samples hold no model-written text) by searching each sample for the names, values and sentences each question needs, and against the figure captions, alternative text and drawn labels in the report JSON (built offline in a temporary folder on the mock backend, the same build as `python run_sysml.py report examples/milk_frother.sysml --role all --mock`). The UI was not opened, so figures were judged from the data they draw, not from the screen. `evalset.py` and the model file still match the hashes in `final_quiz.json`. The previous check (2026-11-16, version 2 report) found the same totals; this one records the new section and figure numbers and adds the "Section 1" column.

Questions are named by their number in `study_sets/GOOGLE_FORMS_QUIZ.md` and a short description. This section does not repeat the answer key.

Fit categories:

- **Body**: the paragraphs of the report body state the fact (some need a count or a second sentence). Figures and appendix tables usually repeat it.
- **Figure**: only a figure shows it.
- **Appendix**: only a reference appendix table (or the appendix plus a figure) shows it.
- **Not**: the report does not state it as asked; the fact is in the other SysML Lens tabs.

Section 1 column: whether the executive summary states the fact in words (a name, a value, a count or a sentence), so that a participant who reads only section 1 can answer. This is informational. The study does not aim for it, and the sections that follow still state every fact marked Body.

Names. In every report the first mention of an element in a section reads "plain name (Technical)", so the usage, port, attribute, requirement, mode, trigger and activity names in the questions can be found in brackets. A name that equals its plain label apart from capital letters (jug, whisk, lid, controller, serve) has no bracket. Definition names are printed in the body when they differ from the part's name: "power base (base, defined as PowerBase)" and "whisk (defined as MagneticWhisk)" on the first mention in a section (new in version 3), and the system reads "milk frother (MilkFrother)". The definitions `Jug`, `Lid` and `Controller` are never printed in the body, because the plain label equals the name; they are in the appendix tables (the "Defined as" column and the names table). The words of the plain label still match those options, so the link is easy but the body does not state it.

#### Mechanical engineer

Report sections: 1 executive summary, 2 structure, 3 requirements, 4 analysis, 5 behavior, 6 context, 7 open points, 8 model organization. Figures: 1 parts, 2 connections, 3 requirements, 4 equations, 5 modes, 6 context, 7 package. Appendix tables A to I.

| Q | Asks about | Fit | Where | Section 1 | Names |
|---|---|---|---|---|---|
| 1 | Mass of the system as a whole | Body | Section 7, the paragraph on physical data (mass properties); appendix table G; section 2 (how many design values are filled in) | No: it says only that 1 of 11 design values is filled in | The system appears as "milk frother (MilkFrother)". Section 4 names "mass of milk heated (mass)" as an equation input, which a careless reader could take for a value. |
| 2 | Mass of the controller | Body | Section 7 and appendix table G, as for question 1; appendix table A lists the controller's one attribute | No: it names the controller but not its mass | "controller" has no bracket (plain label equals the name). |
| 3 | Which listed port is not connected | Body | Sections 1, 2, 6 and 7; Figure 2 and Figure 6 alt text; appendix table B | Yes: it names the mains power inlet (mainsIn) as not connected | Options are written definition.port. The body gives each port as "plain name (port name)" on "plain part name (usage name)". The definition names are in appendix table A (and in the body for PowerBase). |
| 4 | Value of a calculation's result | Body | Section 4 (the equation paragraph prints the expression as written); Figure 4 alt text; appendix table D | No: it names the formula, its inputs and its result, but prints no expression | "FoamRatio.ratio" matches "foam ratio formula (FoamRatio)" and "calculated foam ratio (ratio)". |
| 5 | Parts directly inside the system | Body | Sections 1 and 2; Figure 1; appendix table A | Yes: "four main parts" | Options use usage names; the body gives each as "plain name (usage name)". The controller is inside the power base, not the system. |
| 6 | Port connected to a given port | Body | Sections 1 and 2; Figure 2; appendix table B | Yes | "base.driveOut" matches "drive outlet (driveOut)" on "power base (base)". |
| 7 | Part that declares a given port | Body | Sections 1 and 2; appendix table A | Yes: "heat inlet (heatIn) of the jug" | Options are definition names. "MagneticWhisk" is now printed in the body ("whisk (defined as MagneticWhisk)"); "Jug", "Lid" and "Controller" match the plain labels. |
| 8 | Part that declares a given port | Body | Sections 1 and 2; appendix table A | Yes: "heat outlet (coilOut) of the power base" | As question 7: "PowerBase" is now printed in the body ("power base (base, defined as PowerBase)"). |
| 9 | Value of a design attribute | Body | Sections 1 and 2 (the design values paragraph); appendix table A | Yes: jug capacity 0.3, no unit | "Jug.capacity" matches "jug capacity (capacity)". |
| 10 | Type that crosses a named interface | Body | Section 2, the connections paragraph: the sentence that names the interface also names the port type that crosses it ("which carries a heat port (HeatPort)"); Figure 2 alt text. The drawn connection is labelled with the interface name only, so the figure alone does not show the type. | No: it says the interface carries heat flow (heatFlow), an attribute, not the port definition | The type is a port definition, written "plain name (Technical)" on its first mention in section 2. |

Result: 10 Body, 0 Figure, 0 Appendix, 0 Not. Section 1 states 6 of the 10 (questions 3, 5, 6, 7, 8 and 9).

#### Project manager

Report sections: 1 executive summary, 2 requirements, 3 context, 4 structure, 5 behavior, 6 analysis, 7 open points, 8 model organization. Figures: 1 requirements, 2 context, 3 flows (what passes between the parts), 4 steps, 5 equations, 6 package. Appendix tables A to E. The project manager report quotes each requirement's sentence, states the limit the model sets for it, and lists it in the Limit column of appendix table A. Section 1 repeats this for every requirement.

| Q | Asks about | Fit | Where | Section 1 | Names |
|---|---|---|---|---|---|
| 1 | Limit value of the cycle time requirement | Body | Sections 1 and 2 ("It sets the maximum cycle time (maxCycleTime) at 120.0"; "Its limit, the ..."); appendix table A, column Limit | Yes | "CycleTimeReq.maxCycleTime" matches "maximum cycle time (maxCycleTime)". The options carry no units; the quoted sentence gives "120 s". |
| 2 | How many requirements have no verification case | Body | Sections 1 and 2 ("1 of 4" with a verification case, so the count needs one subtraction; the per-requirement sentences also name the three without one); Figure 1; appendix table A | Yes | The question says "verification case", as the report does. |
| 3 | Which verification case checks a named requirement | Body | Sections 1 and 2; Figure 1; appendix table A | Yes | "cleanability" matches "ease of cleaning requirement (cleanability)". |
| 4 | Status of the cycle time requirement | Body | Sections 1 and 2; Figure 1; appendix table A | Yes | "cycleTime" matches "cycle time requirement (cycleTime)". The report says "linked by a satisfy link" or "assigned to"; the question says "satisfy". |
| 5 | Limit value of the surface temperature requirement | Body | As question 1. | Yes | "SurfaceTempReq.maxSurfaceTemp" matches "maximum surface temperature (maxSurfaceTemp)". |
| 6 | Mass of the controller | Body | Sections 1 and 7 (the sentence on planning data names mass properties); appendix table C | Yes: "no stated mass properties or margins" | "Controller" is never named in this report; the answer rests on the general sentence about mass properties. Appendix table C says mass is "partly" present as an equation input, which can make a reader hesitate. |
| 7 | Status of the froth quality requirement | Body | Sections 1 and 2; Figure 1; appendix table A | Yes | "frothQuality" matches "froth quality requirement (frothQuality)". |
| 8 | Limit value of the froth quality requirement | Body | As question 1. | Yes | "FrothQualityReq.minVolumeRatio" matches "minimum volume ratio (minVolumeRatio)". The quoted sentence gives the limit in words; the report also prints 2.0. |
| 9 | Which requirement a given part satisfies | Body | Sections 1 and 2 ("linked by a satisfy link to the lid"; "assigns it to the lid"); Figure 1; appendix table A | Yes | "Lid" matches "lid". |
| 10 | How many requirements are both satisfied and verified | Body | Sections 1 and 2 (counts and the froth quality sentences); Figure 1; appendix table A | Yes | Derived from the two counts and the per-requirement sentences. |

Result: 10 Body, 0 Figure, 0 Appendix, 0 Not. Section 1 states all 10.

#### Systems engineer

Report sections: 1 executive summary, 2 context, 3 requirements, 4 structure, 5 behavior, 6 analysis, 7 open points, 8 model organization. Figures: 1 context, 2 requirements, 3 parts, 4 connections, 5 steps, 6 modes, 7 equations, 8 package. Appendix tables A to J.

| Q | Asks about | Fit | Where | Section 1 | Names |
|---|---|---|---|---|---|
| 1 | Part that declares a given port | Body | Sections 1 and 4 (the paragraph on ports and connections); Figure 4; appendix table B | Yes | Options are definition names. "PowerBase" and "MagneticWhisk" are now printed in the body ("defined as"); "Lid" and "Controller" match the plain labels and are in appendix table C. |
| 2 | Parts directly inside the system | Body | Sections 1 and 4; Figure 3; appendix table C | Yes | The usage names in the options match "plain name (usage name)" in the body. |
| 3 | Type that crosses a connection | Body | Sections 1 and 4 (the connection sentence names the port definition in brackets: "using the torque port (TorquePort)"); Figure 4 alt text; appendix table B | Yes | Every option name is printed in brackets in the report. |
| 4 | Event that triggers a given transition | Body | Sections 1 and 5; Figure 6; appendix table E | Yes: section 1 lists all five transitions | Each option is a trigger event printed as "plain name (Technical)" in section 5; 'heating' and 'off' are quoted as in the question; "FrotherStates" matches "frother mode (FrotherStates)". |
| 5 | Part that declares a given port | Body | Sections 1 and 4; appendix table B | Yes | As question 1. |
| 6 | Action that follows a given action | Body | Sections 1 and 5 (the steps in order); Figure 5 | Yes | "heatAndSpin" matches "heat and spin (heatAndSpin)"; "Froth" matches "frothing procedure (Froth)". |
| 7 | Definition (type) of a named part | Appendix | Appendix table C, column "Defined as", and the names table (table I); Figure 3 draws the controller's definition with a composition link from the power base. Sections 1 and 4 say the power base contains the controller but never name the controller's definition. | No | A part and its definition often share a plain label (jug and the jug definition, controller and the controller definition), so the report cannot tell them apart in words; only the technical names differ, and they are printed only in the appendix. |
| 8 | States a given state can go to next | Body | Sections 1 and 5; Figure 6; appendix table E | Yes | Mode names are quoted as in the question. |
| 9 | Port connected to a given port | Body | Sections 1 and 4; Figure 4; appendix table B | Yes | "jug.heatIn" matches "heat inlet (heatIn)" on "the jug". |
| 10 | Element that satisfies a given requirement | Body | Sections 1 and 3; Figure 2; appendix table A | Yes | "cycleTime" matches "cycle time requirement (cycleTime)". The same name is also an attribute of the system ("frother cycle time"); the names table separates them with "(in Requirements)" and "(in MilkFrother)". |

Result: 9 Body, 0 Figure, 1 Appendix (question 7, also Figure 3), 0 Not. Section 1 states 9 of the 10 (all but question 7).

#### Conclusion

| Role | Body | Figure | Appendix | Not | Stated in section 1 |
|---|---|---|---|---|---|
| Mechanical engineer | 10 | 0 | 0 | 0 | 6 of 10 |
| Project manager | 10 | 0 | 0 | 0 | 10 of 10 |
| Systems engineer | 9 | 0 | 1 (question 7) | 0 | 9 of 10 |

Twenty-nine of 30 questions are answerable from the report body, as in the version 2 check. No question got worse and none changed category. One depends on the appendix or a figure (systems engineer 7), so a participant who skips that part cannot answer it. Plain names with the technical name in brackets work for usage, port, attribute, requirement, mode and trigger names. Definition names offered as options are now partly in the body (`PowerBase`, `MagneticWhisk`, `MilkFrother`); `Jug`, `Lid` and `Controller` are still only in the appendix.

Section 1 alone states 25 of the 30 answers. The five it does not state are mechanical engineer 1, 2, 4 and 10 (mass of the system, mass of the controller, the expression of a calculation, the port type of an interface) and systems engineer 7. A participant who reads only the executive summary can therefore answer most of the quiz, so a gain after the report exposure may come from reading one section. Limitation 7 in section 11 covers this.

The check says nothing about whether the participant reads the figures or the appendix in 8 minutes. The facilitator may not point to them (section 2).

#### Recommendations for questions that are not fully answerable

| Question | Recommendation |
|---|---|
| Project manager 1, 5, 8 (requirement-limit values) | Answerable from the report body since 2026-11-16 (the report states each limit), and now also in section 1. The researcher decides whether to keep them; the options carry no units. If any is replaced, the candidates are `req_count:35d152ab`, `req_count:e2461d98`, `req_count:be9398ce`, `abstain:47889e03` and `abstain:62b62e90`, checked against the no-giveaway rule. |
| Systems engineer 7 (definition of a part) | Answerable, but only from appendix table C, the names table or Figure 3. Keep, and note in the data which participants opened the appendix. The other `type_of` items conflict with question 2, and the one that does not conflict (the analysis part) is not typed anywhere in the report. |

Decision for the researcher: the quiz files are unchanged. Record the decision here and, if a question is replaced, redraw with a new recorded seed (section 3, "How the quiz is drawn", step 4).

## 4. Self-efficacy (before and after)

### Source and what the adaptation does

The New General Self-Efficacy scale (NGSE) has eight items rated 1 (strongly disagree) to 5 (strongly agree) and is scored
as the mean of the items. Source: Chen, G., Gully, S. M., and Eden, D. (2001). Validation of a new general self-efficacy
scale. *Organizational Research Methods*, 4(1), 62-83. https://doi.org/10.1177/109442810141004. The item wording below
was read from two secondary pages that reproduce the scale (section 13). The original article was not opened.

**State this plainly in every report.** Changing the stem and the items so that they ask about this SysML model turns the
measure into a task-specific self-efficacy scale made for this study. It is not the validated general scale, and its
reliability and validity are unknown. Bandura's guide says self-efficacy scales must be tailored to the domain of
functioning under study and recommends "can do" wording (capability) over "will do" wording (intention), with the guide
cited as: Bandura, A. (2006). Guide for constructing self-efficacy scales. In F. Pajares and T. Urdan (Eds.),
*Self-Efficacy Beliefs of Adolescents* (pp. 307-337). Information Age Publishing. I confirmed these two points and the
citation, with pages 307 to 308 and 312, from a university page that summarizes the guide
(https://www.imperial.ac.uk/education-research/evaluation/what-can-i-evaluate/self-efficacy/). I did not open the chapter,
so I did not confirm its recommended response format. This protocol keeps the NGSE five-point agreement format so pre and
post use the same simple scale, and it does not follow Bandura's recommended format. The adapted items use "can" wording
where the original used "will".

### Original and adapted items, side by side

Original response scale: 1 = strongly disagree, 2 = disagree, 3 = neither agree nor disagree, 4 = agree, 5 = strongly agree.
Items 1 and 4 differ by one word between the two secondary pages, so both variants are shown and both are tagged.

| # | Original NGSE item (Chen, Gully and Eden 2001) | Adapted item for this study |
|---|---|---|
| 1 | "I will be able to achieve most of the goals that I have set for myself." / "...that I set for myself." **[verify wording against the original publication]** | "I can answer most questions about this model correctly." |
| 2 | "When facing difficult tasks, I am certain that I will accomplish them." | "When a question about this model is difficult, I am certain that I can still work out the answer." |
| 3 | "In general, I think that I can obtain outcomes that are important to me." | "I can get the information I need from this model for my work." |
| 4 | "I believe I can succeed at almost any endeavor to which I set my mind." / "...at most any endeavor..." **[verify wording against the original publication]** | "I believe I can understand almost any part of this model that I need to understand." |
| 5 | "I will be able to successfully overcome many challenges." | "I can successfully overcome many difficulties in understanding this model." |
| 6 | "I am confident that I can perform effectively on many different tasks." | "I am confident that I can perform effectively on many different questions about this model (a value, a connection, a requirement, a behavior)." |
| 7 | "Compared to other people, I can do most tasks very well." | "Compared to other people in my role, I can answer most questions about this model very well." |
| 8 | "Even when things are tough, I can perform quite well." | "Even when this model is hard to follow, I can perform quite well at answering questions about it." |

The one-word differences in original items 1 and 4 do not affect the adapted items, because both are rewritten for this model.
Only the left column carries the uncertainty. The adapted set covers both parts of the construct: understanding the model
(items 3, 4, 5) and answering questions about it with confidence (items 1, 2, 6, 7, 8). Every item says "my work" or "my
role" rather than naming a task, so the same eight items fit the mechanical engineer, project manager and systems engineer.

**Stem shown above the adapted items (copy into the survey tool):**
"Think about the milk frother model you have been studying. Please say how much you agree with each statement about
yourself and this model, as you feel right now." Response options: 1 = Strongly disagree, 2 = Disagree, 3 = Neither agree
nor disagree, 4 = Agree, 5 = Strongly agree.

Use the same eight items, in the same order, before and after. Label them "SE1 to SE8" in the data.

### Scoring

- Self-efficacy score = mean of SE1 to SE8 (1 to 5), for pre and for post.
- Change = post mean minus pre mean, per participant. Also show the eight item-level changes in a table.
- No reverse-scored items.
- Report with the sentence in bold above. Do not compare the values with published NGSE norms, because the items differ.

Permission. The pages read state no license or permission terms for the scale. One of them lists the first author as the
contact for the instrument (https://edinstruments.org/instruments/new-general-self-efficacy-scale-ngse). If the adapted
items are published, ask the authors or the publisher about use and adaptation.

## 5. System Usability Scale

Source: Brooke, J. (1996). SUS: a "quick and dirty" usability scale (the chapter text was read from
https://hell.meiert.org/core/pdf/sus.pdf). The opened copy does not print the volume details. The usual citation is in
P. W. Jordan, B. Thomas, B. A. Weerdmeester and A. L. McClelland (Eds.), *Usability Evaluation in Industry*, Taylor and
Francis, pp. 189-194. These publication details are from memory and were not in the opened copy, so check them
**[verify wording against the original publication]**. The item wording and scoring below are from the opened chapter text.

Permission. The chapter says SUS is freely available and "the only prerequisite for its use is that any published report
should acknowledge the source of the measure." The copy carries the line "Digital Equipment Corporation, 1986." Cite
Brooke (1996) in any report.

Administration. The chapter says to use SUS after the person has used the system and before any debriefing or discussion,
to ask for an immediate response, to require every item to be answered, and to mark the centre point if an item cannot be
answered.

**Items (copy into the survey tool).** "System" is replaced by the tool name, SysML Lens, and the facilitator has told the
participant that this means the report and the views they used. Response for every item: 1 = Strongly disagree, 2, 3, 4,
5 = Strongly agree.

1. I think that I would like to use SysML Lens frequently.
2. I found SysML Lens unnecessarily complex.
3. I thought SysML Lens was easy to use.
4. I think that I would need the support of a technical person to be able to use SysML Lens.
5. I found the various functions in SysML Lens were well integrated.
6. I thought there was too much inconsistency in SysML Lens.
7. I would imagine that most people would learn to use SysML Lens very quickly.
8. I found SysML Lens very cumbersome to use.
9. I felt very confident using SysML Lens.
10. I needed to learn a lot of things before I could get going with SysML Lens.

**Scoring (Brooke 1996).** For items 1, 3, 5, 7 and 9, the contribution is the response minus 1. For items 2, 4, 6, 8 and
10, the contribution is 5 minus the response. Each contribution runs from 0 to 4. SUS score = (sum of the ten
contributions) x 2.5, from 0 to 100. The chapter says individual item scores are not meaningful on their own, so report
the single score and show item responses only as raw data. (The worked example in the chapter prints the multiplier as
22.5, which is a typo. The text states 2.5.)

**Benchmark.** MeasuringU reports "The average SUS score from all 500 studies is a 68" (Sauro, https://measuringu.com/sus/;
the page describes data from over 5000 users across 500 evaluations). Use 68 only as context. Those studies cover
commercial products, not a research prototype, and with N = 3 no comparison to the average is a test. A SUS score is not a
percentage.

Note on scope. In this pilot the participant used the Diagrams tab and the report, not the Guide, the Quiz or the side panel.
SUS is asked once, after both exposures, so it describes the Diagrams tab and the report together and cannot separate them.

## 6. Likert items after the exposure

**Use these six items, in this order, one per construct.** The tables in A to E below are the item pool they were picked
from; the other items are not asked. With SUS the post questionnaire is 16 items, plus the eight self-efficacy items that
come earlier.

| Order | Code | Construct | Item |
|---|---|---|---|
| 1 | PU4 | Usefulness | I would find SysML Lens useful in my job. |
| 2 | ITU1 | Willingness to adopt | If SysML Lens were available to me, I would use its reports when I work with models I did not build. |
| 3 | TR3 | Trust | I feel safe that when I rely on SysML Lens I will get the right answers. |
| 4 | ES2 | Explanation satisfaction | This explanation of how the milk frother works is satisfying. |
| 5 | SF1 | Role fit (RQ1) | The report covered what my role needs to know about this model. |
| 6 | SF3 | Effort ("less overwhelming") | Reading the report took less effort than studying the diagrams alone. |

Why these six: each is the most direct single statement of its construct. Effectiveness is not asked here because the quiz
and the self-efficacy items measure it directly. Perceived understanding (ES1) is left out because it repeats the
self-efficacy items. The reverse-scored trust item (TR4) is left out so that no item needs recoding. Items left out of the
set can be added back if a reviewer asks (traceability, SF2, and calibrated trust, ES7, are the two most useful).

**One item per construct is not a scale.** The six items are single-item measures. Do not compute construct means or
reliabilities. Report each item's response per participant. Where an item comes from a published scale, say so, give the
item number used, and state that a single item is not a validated short form.

Response options for the whole block follow Hoffman et al. (2018): 1 = I disagree strongly, 2 = I disagree somewhat,
3 = I'm neutral about it, 4 = I agree somewhat, 5 = I agree strongly. (The source prints 5 on the left; the numbers keep
the same meaning.) Do not show the construct names or codes to the participant.

### A. Perceived usefulness (Davis 1989), 4 items

Source: Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology.
*MIS Quarterly*, 13(3), 319-340. https://doi.org/10.2307/249008. The paper has two six-item scales, usefulness and ease of
use (confirmed on https://docs.edtechhub.org/lib/W4SUF2B4, abstract only). The item text below was read from
https://measuringu.com/usefulness/, which lists them with "[this product]" and states a 7-point agreement scale. The
original paper was not opened, so every item here is tagged **[verify wording against the original publication]**.
This protocol uses four of the six usefulness items and the five-point format above. Ease-of-use items are not used,
because SUS covers usability.

Original usefulness items (numbered as on the source page): 1 "Using [this product] in my job would enable me to
accomplish tasks more quickly." 2 "Using [this product] would improve my job performance." 3 "Using [this product] in my job
would increase my productivity." 4 "Using [this product] would enhance my effectiveness on the job." 5 "Using [this
product] would make it easier to do my job." 6 "I would find [this product] useful in my job."

| Code | Adapted item | Original item |
|---|---|---|
| PU1 | Using SysML Lens in my job would enable me to accomplish tasks more quickly. | 1 |
| PU2 | Using SysML Lens would improve my job performance. | 2 |
| PU3 | Using SysML Lens would make it easier to do my job. | 5 |
| PU4 | I would find SysML Lens useful in my job. | 6 |

### B. Intention to use (written for this study, TAM-style), 2 items

These two are written for this study. They are not published wording. Report them separately from the TAM items.

| Code | Item |
|---|---|
| ITU1 | If SysML Lens were available to me, I would use its reports when I work with models I did not build. |
| ITU2 | I would use a SysML Lens report in place of asking the systems engineer to explain a model to me. |

### C. Trust: one scale chosen

**Chosen scale: the Hoffman et al. trust scale (Appendix E of Hoffman, Mueller, Klein and Litman 2018), not Jian, Bisantz
and Drury (2000).** Reasons:

- I could open the Hoffman wording (the arXiv preprint, Appendix E). I could not open the Jian et al. items. A scale
  database entry for it (https://hriscaledatabase.psychology.gmu.edu/trust/2025/02/20/TIA.html) says it has 12 items and
  that the items are not listed publicly there, so I could not verify their wording from a source I opened.
- It was written for explainable AI tools and uses the same five-point agreement format as the Explanation Satisfaction
  Scale in the same block, so participants meet one response format.
- Its items overlap with the Jian et al. items, according to the Hoffman authors, who adapted most items from the
  Cahour-Fourzy scale (spelled that way in the preprint) and one from Jian et al.

Cost to note. The authors say the scale assumes "considerable experience using the XAI system" and is meant for after a
period of use. An 8 minute exposure is not that, so read trust scores as first-impression trust.

Source note. The wording is from the arXiv preprint, version 2 (1 February 2019): Hoffman, R. R., Mueller, S. T., Klein,
G., and Litman, J. (2018). Metrics for explainable AI: challenges and prospects. arXiv:1812.04608. A later journal
version exists (Hoffman, Mueller, Klein and Litman 2023, *Frontiers in Computer Science*, 5,
https://doi.org/10.3389/fcomp.2023.1096257). Only its abstract could be opened here, so compare the item wording with the
journal version before the first session.

Permission. No condition on use of the items was found in the preprint. The arXiv page links arXiv's non-exclusive
distribution license, which covers distribution of the preprint, not the instrument.

The full recommended scale has eight items. This protocol uses four. Dropped items: 2 (predictable outputs), 5
(works very quickly, which does not apply to a pre-generated report), 7 (better than a novice user), 8 (decision making).

| Code | Adapted item | Hoffman item |
|---|---|---|
| TR1 | I am confident in SysML Lens. I feel that it works well. | 1 "I am confident in the [tool]. I feel that it works well." |
| TR2 | SysML Lens is very reliable. I can count on it to be correct all the time. | 3 "The tool is very reliable. I can count on it to be correct all the time." |
| TR3 | I feel safe that when I rely on SysML Lens I will get the right answers. | 4 "I feel safe that when I rely on the [tool] I will get the right answers." |
| TR4 | I am wary of SysML Lens. (reverse scored) | 6 "I am wary of the [tool]." |

The preprint gives no scoring rule. Reverse-scoring TR4 (6 minus the response) is this protocol's choice. Trust score =
mean of TR1, TR2, TR3 and (6 minus TR4).

### D. Explanation satisfaction (Hoffman et al. 2018), 7 items

Source: Appendix C of the same preprint, the Explanation Satisfaction Scale (eight items). The original items ask about
"this explanation of how the [software, algorithm, tool] works". In this study the thing explained is the milk frother
model, not the tool, so items 1 to 4 and 6 name the milk frother model, and items 7 and 8, which are about the explanation
showing how far to trust the tool, name the report. This change of object is a study adaptation, and the scale was not
validated for it. Item 5 ("tells me how to use it") is dropped because it is about operating the tool.

| Code | Adapted item | Hoffman item |
|---|---|---|
| ES1 | From the report, I understand how the milk frother works. | 1 "From the explanation, I understand how the [software, algorithm, tool] works." |
| ES2 | This explanation of how the milk frother works is satisfying. | 2 "This explanation of how the [software, algorithm, tool] works is satisfying." |
| ES3 | This explanation of how the milk frother works has sufficient detail. | 3 "...has sufficient detail." |
| ES4 | This explanation of how the milk frother works seems complete. | 4 "...seems complete." |
| ES5 | This explanation of how the milk frother works is useful to my goals. | 6 "...is useful to my goals." |
| ES6 | This report shows me how accurate SysML Lens is. | 7 "This explanation of the [software, algorithm, tool] shows me how accurate the [software, algorithm, tool] is." |
| ES7 | This report lets me judge when I should trust and not trust SysML Lens. | 8 "This explanation lets me judge when I should trust and not trust the [software, algorithm, tool]" |

Explanation satisfaction score = mean of ES1 to ES7. The paper reports the scale as valid (content validity and
discriminant validity analyses) for explanations of AI systems. It gives no norms to compare with.

### E. Study-specific items, 3 items (report separately, never merged with A to D)

These are written for this study. No published source exists for them. They cover role fit, perceived faithfulness and
perceived effort.

| Code | Item |
|---|---|
| SF1 | The report covered what my role needs to know about this model. |
| SF2 | I could tell where each statement in the report came from. |
| SF3 | Reading the report took less effort than studying the diagrams alone. |

### Order of presentation and count

Asked: PU4, ITU1, TR3, ES2, SF1, SF3 = 6 items, in that order, after SUS (10). Total 16. The rest of this section is the pool.

## 7. Open questions

Ask in this order and record the answer word for word. Do not prompt beyond "Can you say more?" or "Can you give an example?"

| Code | Question |
|---|---|
| O1 | What helped you most to understand the model with the report? |
| O2 | What did not help, or got in the way? |
| O3 | What was missing from the report for your role? Was anything in it that you did not need? (This tests the report's "leave out" choices, which are design judgment: see `REPORT_SPEC.md` section 1.) |
| O4 | Was there any statement in the report that you doubted? What made you doubt it? |
| O5 | What would you still check with the systems engineer before relying on it? (If you are the systems engineer: what would you still check in the model itself?) |
| O6 | Under what conditions would you use a report like this at work? Under what conditions would you not? |
| O7 | How did studying the diagrams alone compare with studying them together with the report, for answering the questions? |
| O8 | If you could change one thing first, what would it be? |

## 8. RQ1 measures that need no participants

These run before the sessions on the three pre-generated role reports, and read the version 2 report JSON (`trust`,
`labels`, each section's `ids` and `blocks`). The participant report holds no model-written text, so 8a and 8c need a report built
with the notes switch on (`SYSML_REPORT_NOTES=1` or `run_sysml.py report --notes`), which makes two real model calls per role (the
short notes and the claim check). Get the researcher's explicit go-ahead before running them. 8b, 8d, 8e and 8f need no model call.

### 8a. Fact check of the model-written notes

A version 3 report is template text filled with parser facts. With the notes switch on, the only model-written text is a short set of
notes (a lead, at most one sentence per section and two or three questions), marked "written by the model". Participants
do not see these notes by default; this check measures the faithfulness of notes the model would write. The tool checks those notes
claim by claim against the model (`sysml_agents/claims.py`, `check_claims`). A validator model splits the text into atomic
claims and judges each as supported, contradicted, unsupported or irrelevant. The parser overrules the verdict on
relations it can see in the file, and flags numbers that appear nowhere in the file. Score = supported / (supported +
contradicted + unsupported). Irrelevant claims do not count. At most 15 claims are checked per call, and
`trust.fact_check.claims_capped` says when the cap cut any.

Procedure. The report JSON carries the result in `trust.fact_check` (`supported`, `total`, `counts`, `fact_score`). For each
role report, record the claim counts by verdict, the fact score, and the text of every claim not judged supported. Check each
non-supported claim by hand against the file and mark it "check wrong" or "report wrong". Report both the raw score and the
score after hand correction. Caveats: the checker is a model, and it can share a blind spot with the model that wrote the
text (the project notes record a case where a same-model validator missed a wrong description). If a report has no notes
(switch off, or `checks.notes_error` is set), say so; do not run the check on the template text.

### 8b. Share of report statements built from the parser

In version 2 every sentence of the body is template text filled with parser facts, every figure is drawn from the parser,
and every appendix table row is built from the parser. With notes off the share is 1.0 and no model writes anything; with notes on a model writes only the notes. A statement is one sentence of a text
block, one list item, one table row or one figure. The report JSON counts them in `trust.statements` (`template`, `static`,
`figure`, `table`, `model`, `synthesis`, `parser_share`). Parser share = (template + figure + table statements) / (all
statements except static ones). Take the counts from the report JSON and give the counts and the share per role. The share
is high by design, so also say what the rest is (the model notes) and that 8a checks every one of them.

### 8c. Planted-error test

Purpose: see whether the checking pipeline notices wrong content in a report.

1. Before running anything, write the error list. For each role report plant five errors, one of each type: an invented
   connection between two parts; a wrong attribute value or an invented number; a false requirement status (for example
   "satisfied and verified" for a requirement that is neither); an invented element or requirement; a wrong or reversed
   behavior statement (a transition to the wrong state, or the wrong trigger). Put each in a copy of the report, never in
   the original. Record where each was planted.
2. Run the claim check (8a) and, if the validator is part of the report path, the validator on each altered copy. In
   version 2 the claim check reads only the model-written notes, so plant the five errors in the notes of the copy. An
   error planted in template text has no checker to test; if you plant any there, report those separately and say so.
3. Score: detection rate = planted errors flagged as contradicted or unsupported / planted errors (15 in total). Also count
   false alarms: claims in the unaltered report flagged as not supported that, on hand check, are true.
4. Report counts, not just rates. An earlier ad hoc test planted seven errors in earlier outputs; this one is larger and
   defined in advance.

### 8d. Role specificity: section order, depth and overlap of element ids per section

Purpose: see whether the reports differ by role while staying about the same model.

1. **Order.** List each report's section ids in order (`sections[].id`) and compare the three orders in one table
   (`REPORT_SPEC.md` section 11 gives the intended orders).
2. **Depth.** For each section, count the words of its text blocks, its paragraphs and its figures from `sections[].blocks`,
   and note whether the role gets the full or the short form of that section.
3. **Overlap.** For each section id that two reports share, and for each pair (ME-PM, ME-SE, PM-SE), compute Jaccard overlap =
   |A intersect B| / |A union B| of the element ids in `sections[].ids` (real model element ids, as named in that section).
   Do the same for the whole body (every section except the appendix). Report the size of each set and the count of ids
   named in only one report. The study analysis computes this; the report code does not.
4. Read the numbers next to the expert's relevance ratings (8e). Full overlap would mean the reports are not role specific,
   and no overlap would mean they are not about the same model. This protocol sets no threshold, because none was found in a
   source. Report the numbers and interpret them in words.

`compare_audiences.py` compares audiences for Guide answers and makes real model calls, so it is not part of this measure.

### 8e. Expert rating

One systems engineering expert who is not the researcher rates each of the three role reports against the file
`examples/milk_frother.sysml`, with the file and the role description in front of them. The expert reads the whole report,
the appendix included, and is told that the body is a summary and that detail lives in the appendix and the other tabs. They rate each report on four
criteria, 1 to 5, and list every statement behind a score below 4.

Rating form (copy into a sheet; one row per report and criterion):

| Report (role) | Criterion | Rating 1 to 5 | Statements behind any score below 4 | Comment |
|---|---|---|---|---|
| | Correct | | | |
| | Complete for the role | | | |
| | Relevant to the role | | | |
| | Nothing invented | | | |

Anchors:

| Criterion | 5 | 4 | 3 | 2 | 1 |
|---|---|---|---|---|---|
| Correct: statements match the model | Every statement checked matches the file | One minor wording slip, no effect on meaning | One clear factual error, or several slips | Several clear errors | Many errors, or errors that would mislead a decision |
| Complete for the role: has what this role needs to act | Everything this role needs to decide and act is present | One minor item missing | One important item missing | Several important items missing | Most of what the role needs is missing |
| Relevant to the role: nothing the role does not need | Every section serves this role | One section of marginal use | Noticeable material this role does not need | Much generic or off-role material | Mostly generic, would read the same for any role |
| Nothing invented: no fact that is not in the model | No statement goes beyond the file | One trivial embellishment (a generic word, no new fact) | One invented fact presented as the model's | Several invented facts | Many invented facts |

The expert should be told what "invented" means: a statement presented as a fact about this model that the file does not
support. Statements that are clearly labeled as gaps or assumptions ("not in the model") are not invented. One rater
gives no estimate of agreement. Say that in the report. If a second rater is available, have them rate independently and
report both sets of ratings side by side.

### 8f. Plain labels by source

Every element is named with a plain label (for example "ease of cleaning" for `cleanability`). A label comes from one of
three sources: the researcher (the override file `sysml_agents/report_templates/names/milk_frother.json`), a model proposal
(one shared call, made only for elements the file does not cover), or the name rule (the technical name split into
words). Labels are interpretation, not facts from the file. The report JSON counts the labels named in each report by source
in `trust.labels` (`override` for the researcher, `model`, `rule`) and lists them in `labels` and in the appendix table
"Terms and plain names used in this report".

Record per role: the count of labels by source, the share written by a model, and how many labels the researcher corrected
(a label changed in the override file after the researcher saw a model proposal or a name-rule label; list the old and new
label). Also record `checks.labels_rejected` and `checks.names_file_violations`. With a frozen override file that covers every
element, all labels are the researcher's and the model call does not run.

## 9. Data sheet

Participant codes only (P01, P02, P03). No names anywhere in the data. The consent form carries the name and is stored
apart from the data. Do not link the code to the name in any file the analysis uses.

| Variable | Form or file | Format |
|---|---|---|
| participant | all files | P01, P02, P03 |
| role | `background.csv` | mechanical / pm / se |
| session_date | `session_log.csv` | YYYY-MM-DD |
| B1 to B7 background answers | `background.csv` | B2 number; B3 to B6 coded choice; B7 text |
| exposure length (min), start and end clock times for steps 2 and 5 | `session_log.csv` | numbers and HH:MM:SS |
| entries of the Diagrams list opened, in order, steps 2 and 5 (logged by hand; the tool keeps no log) | `session_log.csv` | semicolon list, one per step |
| tabs opened, in order (step 5; step 2 should show only Diagrams) | `session_log.csv` | semicolon list |
| questions the participant asked, deviations, faults, pauses | `session_log.csv` | free text, one row per event with clock time |
| quiz seed | `final_quiz.json` | seed, SHA-256 of model file and `evalset.py` |
| quiz before and after: item id, kind, role_relevant, chosen option key, correct (0 or 1) | `quiz_responses.csv` | one row per participant, set and item; item id text; kind text; 0 or 1 |
| quiz before and after: start and end clock time | `session_log.csv` | HH:MM:SS |
| quiz scores: overall percent, role-relevant percent, count by kind, gain | `scores.csv` (computed) | numbers; counts as "x/n" |
| SE1 to SE8 pre and post | `responses.csv` | long format: participant, form, item, response (1 to 5), timestamp |
| SE mean pre, post, change | `scores.csv` | numbers, two decimals |
| SUS1 to SUS10 | `responses.csv` | long format, response 1 to 5 |
| SUS score | `scores.csv` | number 0 to 100 |
| PU4, ITU1, TR3, ES2, SF1, SF3 | `responses.csv` | long format, response 1 to 5 |
| O1 to O8 | `open_answers.md` | one block per participant and question, verbatim |
| debrief notes | `session_log.csv` | free text |
| 8a: notes claims by verdict, fact score, hand-check marks | `rq1_checks.csv` | counts, number 0 to 1, text |
| 8b: statements by provenance (`trust.statements`), parser share | `rq1_checks.csv` | counts, number 0 to 1 |
| 8c: planted error list (type, location), flagged yes or no, false alarms | `rq1_planted.csv` | text; 0 or 1; count |
| 8d: section order, words per section, element id sets per section, pairwise Jaccard (whole body and per section) | `rq1_overlap.csv` | text; numbers; element id lists |
| 8e: expert ratings per report and criterion, statements | `expert_ratings.csv` | integer 1 to 5; text |
| 8f: labels by source (researcher, model, name rule), labels the researcher corrected | `rq1_labels.csv` | counts; text |

Store the raw files unchanged and compute scores into separate files. Keep `final_quiz.json` and the answer key file off any
shared folder that participants can see.

## 10. Analysis plan for N = 3

Descriptive only. No inferential statistics, no p-values, no confidence intervals, and no pooling across roles to claim
an effect. Each participant is a case.

- **Quiz.** A table per participant: percent before, percent after, gain in percentage points, role-relevant percent for both,
  and the by-kind counts (x of n) for both. Add the list of questions answered wrong after and, for each, whether the report
  body, a figure, the appendix, or only the other tabs held the fact (use the table under "Quiz fit with the version 3
  report (executive summary)"). Add the questions that flipped (wrong to right, right to wrong). Flag a near-ceiling first quiz.
- **Self-efficacy.** Per participant: pre mean, post mean, change, and the eight item-level changes.
- **SUS.** Per participant: the score. State the 68 average as context only, with its source.
- **Likert items.** The six single items (PU4, ITU1, TR3, ES2, SF1, SF3), in a table with participants as columns. No
  construct means. SF1, SF3 and ITU1 are study-written and shown on their own.
- **Open answers.** One pass of coding by the researcher. List the themes, count the participants (of 3) who raised each,
  and give one verbatim quote per theme with the participant code. Keep an "other" list.
- **RQ1 checks.** Per report: fact score of the model-written notes, parser share, plain labels by source and the number the
  researcher corrected, section order and depth, the three pairwise overlaps of element ids (whole body and per section),
  planted-error detection counts, and the four expert ratings with the statements behind low scores.
- **Feasibility questions the pilot answers** (working criteria set by this protocol, not from a source): did every session
  fit 60 minutes; was a quiz item reported unclear in the debrief; was the first quiz near ceiling; did any participant need a step
  the script does not cover. Use them to decide what to change before a larger study.

Do not describe a difference between before and after as an effect of the report. The design cannot separate the report
from practice, order and the second look at the same model (section 11).

## 11. Limitations

State these in every report of the pilot.

1. **Same model in both conditions.** The participant sees the milk frother twice, so practice and order effects count
   toward the "after" score. A gain cannot be attributed to the report alone.
2. **No control group.** There is nothing to compare the after score with except the same person's before score.
3. **N = 3, one per role.** Nothing generalizes. Roles and people are confounded: any difference could be the person.
4. **The adapted self-efficacy scale is not validated.** It is a task-specific adaptation of the NGSE (section 4), made
   for this study, with unknown reliability. Pre and post use identical items, so the change is interpretable only as a
   change on these items.
5. **A simple model may put the "before" quiz near ceiling.** If the first quiz is near ceiling there is no room to show a gain.
   The baseline diagrams draw every fact of the file (Appendix A), so every quiz answer is on screen in the first exposure.
6. **The same questions are asked twice.** The second score includes practice, memory of the questions and any targeted search
   for their answers during the SysML Lens exposure, as well as understanding the tool gave. The debrief question in step 6
   records whether the participant looked for answers. With 10 questions one item moves the score by 10 points.
7. **Quiz content overlaps report content.** The quiz questions, the report text and the report figures are all built from the
   same parser facts, so a report that states a fact will help with the question about it. The executive summary alone states
   25 of the 30 answers ("Quiz fit with the version 3 report (executive summary)", section 3). This tests whether the participant took in
   what the report says, not whether they can reason about the model beyond it.
8. **The tool is only partly used.** The Guide, Quiz and Inspector (the side panel) and the Overview tab are closed in both
   exposures, so SUS and the attitude items describe the Diagrams tab and the report only, and cannot separate the two.
9. **Short exposure.** Eight minutes is a short time, and trust is read as first-impression trust.
10. **Demand characteristics.** The researcher built the tool and runs the session, so participants may rate it kindly.
    Say the aim is to find problems, keep the script neutral, and read the SUS and trust results with that in mind.
11. **Quiz option quality.** Some distractors can be eliminated by type (section 3).
12. **RQ1 checks use models.** The fact check and planted-error test depend on a validator model. The expert is one person.
13. **The plain labels are interpretation.** The report names elements in plain words, each written by the researcher or
    proposed by a model (or split from the technical name by a rule). A label is not a fact from the file, and a
    participant may answer from the meaning of a label instead of from the model. The technical name is in parentheses.
14. **The report is a summary.** Some quiz facts are in a figure, in the reference appendix, or only in the other SysML Lens
    tabs (see "Quiz fit with the version 3 report (executive summary)" in section 3). A wrong answer after the exposure may mean the
    participant did not open that part, not that the report failed to explain it.
15. **No independent baseline tool.** Both exposures use the same renderer. The baseline is the tool's own draw of the
    traditional SysML notation, by design, not a model made in an external MBSE tool such as Cameo or CATIA Magic. The pilot
    cannot say how the report compares with a professional modeling tool, and a gain cannot be credited to the report
    over a tool the participant may know. A hand-built reference model for the advisor, and a possible external baseline
    for a follow-up study, are described in a private build guide kept outside the repo; that model is not part of this
    pilot.
16. **The report shares the baseline's drawing code.** The report figures are diagram specs drawn by the same renderer as
    the Diagrams tab ([REPORT_SPEC.md](REPORT_SPEC.md) section 6). What the report adds is the paragraphs, plain names, the
    role's order and emphasis, and the appendix tables; some figures repeat what the participant can already open in the
    baseline.

**What the follow-up study should change:** add an external MBSE tool as the baseline (the model in
a CATIA Magic model of the same file, or an advisor-approved equivalent) so the comparison is not tool against itself; use two models, counterbalanced, so that each participant sees one model in
each condition and the model order is balanced across participants; use a larger N with enough people per role to look at
within-role patterns; add a comparison condition (for example the same tool with a generic, non-role report) so that the
role-specific part can be isolated; use two calibrated, counterbalanced quiz sets (`make_quiz_sets.py` draws matched pairs); add questions that need
reasoning beyond the report (what-if and change-impact questions); use a larger model so the before score is not near
ceiling; and replace the adapted self-efficacy items with a scale built and tested for this task.

## 12. Pre-session checklist

Tick each before the first participant.

**Approvals and recruiting**

- [ ] Confirm with the university's human-subjects office whether this pilot is human-subjects research and what review it
      needs (exempt determination, expedited, or none), before recruiting anyone. Record the decision and its date.
- [ ] Consent form approved, including what is stored, that names are not stored with data, whether audio is recorded,
      and the right to stop.
- [ ] One participant recruited for each role (ME, PM, SE), none who have seen the milk frother model. Recruit the SE
      expert for 8e separately; that person is not a participant.

**Baseline diagrams**

- [ ] The Diagrams tab shows every fact of `examples/milk_frother.sysml`. Fill in the "Checked" column of Appendix A by
      looking at the screen and tick every row. `test_every_file_fact_is_drawn` automates part of this; a person must still look.
- [ ] The Diagrams tab shows nothing the file does not contain (no mass, cost or other attributes).
- [ ] The diagram set is fixed and the same for every participant: the nine type slots of the Diagrams list, eight filled for the
      frother (no sequence diagram), two Behavior and Structure BDDs, two IBDs, plus the requirements table and the
      containment tree entries. Re-list it with `list_diagrams` before the first session and note any change.
- [ ] The Overview tab and the side panel (Stakeholder guide, Inspector, Quiz) are closed in the baseline: the side panel is
      hidden with the "Hide side panel" button (Ctrl+\), the app is on the Diagrams tab, and the facilitator knows the
      script tells the participant not to use other tabs or the panel.

**SysML Lens and reports**

- [ ] SysML Lens is running and the milk frother analysis is loaded and saved.
- [ ] The Final Report is pre-generated for each of the three roles and checked, so no participant waits on a model call.
      Open each role report once and confirm it renders (paragraphs, figures, appendix), exports, and matches the role.
- [ ] No model call can happen during a session: do not use the Guide, the Quiz "Explain in more detail" button, or any
      action that triggers a new analysis. If the server runs on hosted models, confirm the analysis is cached.
- [ ] The side panel is hidden before step 2, the Quiz tab and the Guide are closed throughout, and the side panel is shown
      again only at the debrief.
- [ ] The facilitator log has a column for the Diagrams list entries opened in each exposure (the tool does not record them).

**Quiz sets and forms**

- [ ] Re-read `sysml_agents/evalset.py` and note which kinds exist (including `port_of`, `crosses`, `unconnected` if
      added).
- [ ] Print the counts of items per kind with `evalset.build_items` (`make_quiz_sets.py` writes `counts.txt`) and record them here:
      ______. Note any role-relevant kind with fewer than four usable items.
- [ ] Draw the quiz with a recorded seed (Appendix B). Save `final_quiz.json` and the forms. Record the seed and the hashes.
- [ ] Sanity check done: a non-participant answered every role's quiz with the file open and found every item answerable.
- [ ] The "Quiz fit with the version 3 report (executive summary)" tables in section 3 are reviewed, and each question marked Not, or weak, is
      replaced or accepted, with the decision recorded.
- [ ] Each role has one quiz of 10 questions, with no question giving away another. Two copies of the form exist, the second with shuffled question and option order.
- [ ] Forms built in the survey tool, no feedback after answers, key kept off the participant's screen.

**Equipment and rehearsal**

- [ ] Visible timer, a stopwatch, and the facilitator log ready.
- [ ] One dry run of the full session with a colleague who is not a participant, to fix the exposure length so the session
      fits 60 minutes. Dry-run data are discarded.
- [ ] Survey tool exports to CSV and the long-format layout in section 9.

## 13. Sources and wording status

| Instrument | Where the wording came from | Status |
|---|---|---|
| NGSE items (section 4) | https://emerge.ucsd.edu/r_tqfrmhyfndfa88x/ and https://sparqtools.org/mobility-measure/new-general-self-efficacy-scale/ (two secondary pages; original article not opened because the publisher page returned 403) | Items 2, 3, 5, 6, 7, 8 identical in both pages. Items 1 and 4 differ by one word, both tagged [verify wording against the original publication]. Response scale "1 = strongly disagree" to "5 = strongly agree", mean of items |
| Bandura 2006 guidance (section 4) | https://www.imperial.ac.uk/education-research/evaluation/what-can-i-evaluate/self-efficacy/ (secondary summary giving pp. 307-8 and 312) | Domain tailoring and can-do wording confirmed through the summary. Chapter not opened. Recommended response format not confirmed |
| SUS items and scoring (section 5) | Brooke 1996 chapter text, https://hell.meiert.org/core/pdf/sus.pdf (opened) | Items, scoring and permission statement verified from the chapter text. Volume and page details not in the opened copy, tagged |
| SUS benchmark of 68 | https://measuringu.com/sus/ (opened) | Quoted as stated there. Describes 500 studies |
| Davis 1989 usefulness items (section 6A) | https://measuringu.com/usefulness/ (secondary); paper metadata on https://docs.edtechhub.org/lib/W4SUF2B4 | All four items tagged [verify wording against the original publication]. Original paper not opened |
| Hoffman et al. 2018 trust scale and Explanation Satisfaction Scale (section 6C, 6D) | arXiv:1812.04608 v2 PDF, Appendices C and E (opened, text extracted) | Wording verified from the preprint. Compare with the 2023 journal version, which could not be opened beyond its abstract |
| Jian, Bisantz and Drury 2000 (not used) | Scale database entry only | Item wording not obtained. Cited here only as the alternative not chosen. Journal: *International Journal of Cognitive Ergonomics*, 4(1), 53-71 (citation as reported by the database summary, not checked against the journal) |
| Study-written items (ITU1, ITU2, SF1 to SF3, B1 to B7, O1 to O8) | Written for this study | No published source |

Licenses and permissions found: SUS is freely available with acknowledgement of the source in published reports (Brooke
1996). For the NGSE, the Davis items and the Hoffman et al. scales, no license or permission statement was found in the
sources opened. That is not the same as permission. Check the publisher's or authors' terms before publishing the adapted
items.

## Appendix A. Equivalence check: the diagrams against the file

The baseline is the SysML Lens Diagrams tab, so this appendix checks that **the diagrams show everything the file says and
nothing it does not**. One row per element class. "In the file" is from `examples/milk_frother.sysml` and was re-read
against it on 2026-11-18. "Drawn in" names the diagram (the Diagrams list id, see [DIAGRAMS.md](DIAGRAMS.md)) and the
compartment or shape; it was taken from that file and from listing the specs with `sysml_agents.diagrams.list_diagrams` and
`build_diagram` on the frother on 2026-11-18 (the ids below are the ones that run printed). The researcher fills in
"Checked (Y/N)" by looking at the screen, for both light and dark theme if both are used in the sessions.

`test_every_file_fact_is_drawn` (in `test_sysml_agents.py`) automates part of this: it fails when a parser element, a documentation
text, a typed attribute, a value, a port direction, a requirement constraint, an expression or a relation appears in no spec.
It reads names and strings from the specs, so it cannot say that a drawing is readable, that a label is not hidden under a
shape, or that it fits on the screen the participant uses. A human must look at every row. Short ids: REQ `req:MilkFrotherModel::Requirements`,
UC `uc:MilkFrotherModel::Behavior`, ACT `act:MilkFrotherModel::Behavior::Froth`, STM `stm:MilkFrotherModel::Behavior::FrotherStates`,
BDD-S `bdd:MilkFrotherModel::Structure`, BDD-B `bdd:MilkFrotherModel::Behavior`, IBD-M `ibd:MilkFrotherModel::Structure::MilkFrother`,
IBD-P `ibd:MilkFrotherModel::Structure::PowerBase`, PAR `par:MilkFrotherModel::Parametrics::frotherAnalysis`, PKG `pkg:model`.

| Element class | In the file | Drawn in | Checked (Y/N) |
|---|---|---|---|
| Packages | MilkFrotherModel with Requirements, Structure, Parametrics, Behavior, Traceability | PKG: folder-tab packages nested by containment | |
| Part definitions | PowerBase, Controller, Jug, MagneticWhisk, Lid, MilkFrother (package Structure); User (package Behavior) | BDD-S: six blocks, stereotype part def. BDD-B: User. PKG: `part def (6)` in Structure, `part def (1)` in Behavior | |
| Part usages | MilkFrother: base, jug, whisk, lid. PowerBase: controller. Parametrics: frotherAnalysis (typed by MilkFrother) | BDD-S: `parts` compartment of MilkFrother (`base : PowerBase` and so on) and of PowerBase (`controller : Controller`), plus composition arrows labelled with the part name. IBD-M: parts base, jug, whisk, lid. IBD-P: part controller. PAR: frame `frotherAnalysis : MilkFrother`. PKG: `part (1)` in Parametrics | |
| Port definitions | PowerPort (in voltage), TorquePort (out torque), HeatPort (out heatFlow) | BDD-S: blocks with stereotype port def; `values` compartment `in voltage : Real`, `out torque : Real`, `out heatFlow : Real`. PKG: `port def (3)` | |
| Ports on parts, with type and direction | PowerBase: mainsIn (PowerPort), coilOut (HeatPort), driveOut (TorquePort). Jug: heatIn (conjugate of HeatPort, `~HeatPort`). MagneticWhisk: driveIn (conjugate of TorquePort). No port has a written direction; each takes it from its port definition (conjugation flips it) | BDD-S: `ports` compartment `in mainsIn : PowerPort`, `out coilOut : HeatPort`, `out driveOut : TorquePort`; Jug `in heatIn : ~HeatPort`; MagneticWhisk `in driveIn : ~TorquePort`. IBD-M: port squares on base, jug and whisk, hollow with an arrow for jug.heatIn and whisk.driveIn (conjugated), and the same `ports` compartments. IBD-P: ports on the frame labelled `mainsIn : PowerPort`, `coilOut : HeatPort`, `driveOut : TorquePort` | |
| Item definition | Milk (volume : Real, temperature : Real) | BDD-S: block, stereotype item def, `values` compartment `volume : Real`, `temperature : Real`. PKG: `item def (1)` | |
| Connections | Interface `heating`: base.coilOut to jug.heatIn. Connection: base.driveOut to whisk.driveIn | IBD-M: two connectors between port squares, the first labelled `heating`, the second unlabelled | |
| Flow | `flow of Milk from jug to whisk` | IBD-M: item flow arrow from jug to whisk labelled `Milk` | |
| Unconnected port | mainsIn (PowerBase) is connected to nothing | IBD-M: base.mainsIn has no connector. IBD-P: mainsIn on the frame has no connector | |
| Attributes with values | Jug.capacity = 0.3 (typed Real) | BDD-S: Jug `values` compartment `capacity : Real = 0.3`. IBD-M: jug `values` compartment, same text | |
| Attributes without values | Controller.targetTemp; MagneticWhisk.rpm; MilkFrother.foamRatio, cycleTime, surfaceTemp (all Real) | BDD-S: `values` compartments (`targetTemp : Real`, `rpm : Real`, and `foamRatio : Real`, `cycleTime : Real`, `surfaceTemp : Real` on MilkFrother). IBD-P: controller `targetTemp : Real`. IBD-M: whisk `rpm : Real`. PAR: value property `foamRatio` | |
| Requirement definitions, values and subject | FrothQualityReq (minVolumeRatio : Real = 2.0), CycleTimeReq (maxCycleTime : Real = 120.0), SurfaceTempReq (maxSurfaceTemp : Real = 45.0), CleanabilityReq (no attribute). Each has `subject frother : MilkFrother` | REQ: the definition is shown through its usage box, `name : Definition` in the header (for example `frothQuality : FrothQualityReq`), with `attributes` compartment (`minVolumeRatio : Real = 2.0` and so on) and `subject` compartment `frother : MilkFrother`. PKG: `requirement def (4)` lists the four names | |
| Requirement constraint | `require constraint { frother.foamRatio >= minVolumeRatio }` on FrothQualityReq | REQ: frothQuality box, `constraints` compartment `frother.foamRatio >= minVolumeRatio` | |
| Requirement usages | frothQuality, cycleTime, surfaceTemp, cleanability | REQ: four requirement boxes. PKG: `requirement (4)` | |
| Documentation text | `doc` on: the model MilkFrotherModel; packages Requirements, Structure, Parametrics, Behavior; requirement definitions FrothQualityReq, CycleTimeReq, SurfaceTempReq, CleanabilityReq; part definitions PowerBase, Controller, Jug, MagneticWhisk, Lid, MilkFrother; use case MakeFrothedMilk; verification FrothTest. No `doc` on Traceability, User, CleanFrother, HeatingEnergy, FoamRatio, Froth, FrotherStates, the port definitions or Milk | PKG: `documentation` compartment on MilkFrotherModel and the four packages with a doc. BDD-S: `documentation` compartment on PowerBase, Controller, Jug, MagneticWhisk, Lid, MilkFrother. REQ: the requirement definitions' doc is the statement text in each requirement box; Lid, MilkFrother and FrothTest boxes carry `documentation`. UC: MakeFrothedMilk ellipse. Check that no doc appears where the file has none | |
| Requirement statements | The `doc` of each requirement definition (for example "Milk shall be frothed to at least double its volume.") | REQ: the text under each requirement box header | |
| Satisfy relations | frothQuality by MilkFrother; cycleTime by MilkFrother; surfaceTemp by Lid; cleanability: none | REQ: dashed satisfy arrows MilkFrother to frothQuality, MilkFrother to cycleTime, Lid to surfaceTemp; no arrow into cleanability. PKG: `relations` compartment of Traceability: `satisfy frothQuality by MilkFrother`, `satisfy cycleTime by MilkFrother`, `satisfy surfaceTemp by Lid` | |
| Verification | FrothTest (verification def) verifies frothQuality through its objective; no verification for cycleTime, surfaceTemp, cleanability | REQ: FrothTest box (stereotype verification def, `documentation`, `objective` compartment `verify frothQuality`) and a dashed verify arrow to frothQuality; no verify arrow into the other three. PKG: `verification def (1)` and the relation `verify frothQuality by FrothTest` | |
| States | off, heating, frothing, cooldown (entry goes to off) | STM: four rounded states, filled initial node into off. PKG: `state def (1)` | |
| Transitions and triggers | off to heating on StartPressed; heating to frothing on TempReached; frothing to cooldown on CycleDone; cooldown to off (no trigger); heating to off on OverTemp | STM: six arrows (initial to off, plus the five transitions), labelled with the trigger where there is one; cooldown to off has no label | |
| Event attribute definitions | StartPressed, TempReached, CycleDone, OverTemp (attribute def, no features) | BDD-B: four blocks, stereotype attribute def. PKG: `attribute def (4)`. STM: their names are the transition labels | |
| Use cases | MakeFrothedMilk, CleanFrother; subject `frother : MilkFrother`; actor `user : User` | UC: subject boundary `frother : MilkFrother` holding two ellipses, stick figure `user : User`, two association lines. PKG: `use case def (2)` | |
| Activity | Froth: fillJug, then selectMode, then heatAndSpin, then serve | ACT: four rounded actions and three succession arrows, top to bottom (no start or done node, because the file has none). PKG: `action def (1)` | |
| Constraint definition | HeatingEnergy (in power, time, mass, deltaT : Real; `power * time == mass * 3900 * deltaT`) | PAR: constraint block heatBalance with the expression and four input parameters `power : Real`, `time : Real`, `mass : Real`, `deltaT : Real`. PKG: `constraint def (1)` | |
| Calc definition | FoamRatio (in rpm, time : Real; return ratio : Real = 1 + 0.0004 * rpm * time / 60) | PAR: calc block foam with `ratio = 1 + 0.0004 * rpm * time / 60`, inputs `rpm : Real`, `time : Real`, output `ratio : Real`. PKG: `calc def (1)` | |
| Constraint and calc usages, binding | In frotherAnalysis: `constraint heatBalance : HeatingEnergy`, `calc foam : FoamRatio`, `bind foam.ratio = foamRatio` | PAR: blocks heatBalance and foam, value property foamRatio, binding line from ratio to foamRatio. heatBalance is bound to nothing, as in the file | |
| Imports | `private import ScalarValues::*;` and `private import ISQ::*;` in MilkFrotherModel | PKG: two external packages ScalarValues and ISQ (drawn by name only) with dashed import arrows from MilkFrotherModel. The type `Real` appears only in typed labels | |
| Absent on purpose | No mass, cost, service life or operating-voltage attribute on any part, and no sequence diagram content. `mass` exists only as a parameter of HeatingEnergy; `voltage` only as a feature of PowerPort, with no value | Every diagram: nothing of these appears as a part attribute or a value. The Sequence entry of the Diagrams list is greyed with "not in this model" | |
| Diagram list entries | 8 of 9 types filled (no SD); BDD has two diagrams, IBD two; the app adds a requirements table and a containment tree | Diagrams list: REQ, UC, ACT, SD (greyed), STM, BDD x2, IBD x2, PAR, PKG, plus the two table entries | |

A quiz question is built from the file by the parser, never from a model of it. If a fact a question asks about is not on screen in the baseline, the
"before" score would measure a gap in the drawing, not the baseline. Tick every row before the first session, and if a row fails, fix the
drawing (a code change, outside this protocol) or drop the question that depends on it and redraw the quiz (section 3).

## Appendix B. Script to draw and freeze the quiz (no model call)

Run it from the inner project folder. It writes to a folder you keep out of any place a participant can see, because the
output holds the answer key. It reads the model file, calls `evalset.build_items` and `evalset.quiz_item`, draws 10
questions per role with the no-giveaway rule of section 3, and writes `final_quiz.json` and `GOOGLE_FORMS_QUIZ.md`
(questions, options, the correct option marked).

```
python make_final_quiz.py --model examples/milk_frother.sysml --seed <number> --out study_sets
```

The script is `make_final_quiz.py` in the project root. The older `make_quiz_sets.py` draws matched pairs A and B and is
kept for a follow-up study with counterbalanced sets. After running, read the line printed per role: `complete: True`
means every target was met or topped up to 10 questions. The forms hold the question and the options only; the key is for
the facilitator and the scoring.
