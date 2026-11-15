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
role-specific Final Report, views, and a question guide for three roles: mechanical engineer (ME), project manager
(PM) and systems engineer (SE).

- **RQ1.** Can an agentic system generate faithful, role-specific explanations of SysML models for the SE, ME and PM roles?
- **RQ2.** To what extent do role-specific explanations improve comprehension and accuracy on model questions for those roles?

**Pilot design (fixed).** N = 3, one participant per role. Single group, before and after. Before: the participant
studies the milk frother model (`examples/milk_frother.sysml`) as a Cameo view. After: the same model in SysML Lens
with their role's Final Report. This is a feasibility pilot that sets up a counterbalanced study. It supports
descriptive reporting only (section 10).

NASA-TLX and the Creativity Support Index are not used. If "less overwhelming" needs evidence, item SF3 in section 6
covers perceived effort.

| RQ | Construct | Instrument | When collected | How scored |
|---|---|---|---|---|
| RQ2 | Comprehension and accuracy on model questions | Multiple-choice quiz, two matched sets (A before, B after), section 3 | A after the Cameo view, B after the SysML Lens exposure | Percent correct overall, counts by question kind, percent on role-relevant kinds; gain = B minus A |
| RQ2 | Confidence in understanding the model and answering questions about it | Task-specific self-efficacy scale adapted from the New General Self-Efficacy scale, 8 items, section 4 | Before and after the SysML Lens exposure (pre right after quiz A, post right after quiz B) | Mean of 8 items (1 to 5); post minus pre |
| Context for RQ2 | Usability of the tool | System Usability Scale, 10 items, section 5 | After, once | SUS score 0 to 100 |
| Context for RQ2 | Perceived usefulness, intention to use | TAM-based items (Davis 1989) plus two study-written intention items, section 6 | After, once | Item level and construct mean |
| Context for RQ2 | Trust in the tool | Four items from the Hoffman et al. trust scale, section 6 | After, once | Item level and mean (one item reversed) |
| Context for RQ2 | Satisfaction with the explanation | Seven items from the Hoffman et al. Explanation Satisfaction Scale, section 6 | After, once | Item level and mean |
| Context for RQ1 and RQ2 | Role fit, perceived faithfulness, perceived effort | Three study-written items (SF1 to SF3), section 6 | After, once | Item level only, reported separately |
| Context for RQ1 and RQ2 | What helped, what did not, adoption conditions | Eight open questions, section 7 | After, once | Themes with quotes |
| RQ1 | Faithfulness to the model | Fact-check score per role report (section 8a) | Before sessions, no participant | supported / (supported + contradicted + unsupported) |
| RQ1 | Provenance | Share of report content built directly from the parser (8b) | Before sessions | Parser-built statements / all statements |
| RQ1 | Error detection | Planted-error test on each report (8c) | Before sessions | Planted errors flagged / planted; false alarms |
| RQ1 | Role differentiation | Overlap of cited model elements between the three reports (8d) | Before sessions | Jaccard overlap per pair |
| RQ1 | Expert judgment | One SE expert rates each report: correct, complete for the role, relevant, nothing invented (8e) | Before sessions | 1 to 5 per criterion with anchors |

## 2. Session script

Target 55 minutes of scheduled time plus a 5-minute buffer, so a session fits 60 minutes. One participant at a time,
one facilitator (the researcher). Use a timer that the participant can see for the two fixed-time exposures.

| Clock | Min | Step | Collected |
|---|---|---|---|
| 0:00 | 4 | 1. Consent and background questions | Consent, background form |
| 0:04 | 8 | 2. Cameo view, fixed time | Facilitator log |
| 0:12 | 8 | 3. Quiz set A (closed book) | Quiz A answers |
| 0:20 | 2 | 4. Self-efficacy, pre | SE pre |
| 0:22 | 8 | 5. SysML Lens with the role's Final Report, same fixed time | Facilitator log |
| 0:30 | 8 | 6. Quiz set B (closed book) | Quiz B answers |
| 0:38 | 2 | 7. Self-efficacy, post | SE post |
| 0:40 | 3 | 8. SUS | SUS |
| 0:43 | 5 | 9. Likert items | Attitude block |
| 0:48 | 5 | 10. Open questions | Open answers |
| 0:53 | 2 | 11. Debrief | Debrief notes |
| 0:55 | 5 | Buffer | |

Cut a step's time only by shortening the quiz or open questions, never the two exposures, which must be equal.
Choose the exposure length in the dry run (8 minutes is the default) and keep it for all sessions.

### Setup before the participant arrives (not timed)

- Cameo project open on the Cameo view set (Appendix A), saved read-only.
- SysML Lens running with the milk frother analysis loaded and the participant's role report already generated and
  opened on the Final Report tab. The Quiz tab and the Guide stay closed (see section 3 and the rules below).
- The survey form open on a separate screen or window from the model, so the participant can answer without the model
  visible.
- Participant code written on the log (P01, P02, P03). Never write the name on any data sheet.

### Rules for the facilitator in every step

The facilitator must not:

- give hints, point at diagrams, or say where to look or which tab or view to open;
- explain the model, a SysML symbol, an element name or a Cameo or SysML Lens control;
- say whether any quiz answer is right or wrong, or react to answers by face, voice or note-taking pace;
- say how many questions there are of each kind, or what the questions will be about;
- compare the two tools or say what the participant "should" notice in the second one;
- leave the Quiz tab or the Guide open during the SysML Lens exposure, or open them before step 11.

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

### Step 2. Cameo view (8 min)

Say: "This is a model of a countertop milk frother in Cameo. Study it for 8 minutes so that you could answer questions
about how it is built, how it behaves and what it has to meet. You can open any diagram or table in this project. When
the time is up I will close it and ask you questions without the model on screen."

Start the timer. At 7 minutes say only "One minute left." At 8 minutes say "Time. Please close the model." Log the
diagrams and tables the participant opened, in order, and the questions asked.

### Step 3. Quiz set A (closed book, about 8 min)

Hide the Cameo window. Say: "Now I will give you 12 questions about the model you just studied. Pick the one best
answer for each. Please do not look anything up. If you are not sure, give your best guess. I will not tell you which
answers are right." (Replace 12 with the actual set size.)

Present set A from the survey form. Show no feedback after an answer. Log the start and end time. Scoring is in section 3.

### Step 4. Self-efficacy, pre (2 min)

Say: "Next, please say how much you agree with each statement about this model, as you feel right now." Present the 8
adapted items (section 4).

### Step 5. SysML Lens with the role's Final Report (8 min)

Say: "Now you will see the same model in a different tool. It is called SysML Lens. It has written a report for your
role, [mechanical engineer / project manager / systems engineer]. Study the model for 8 minutes using the report and the
diagram tabs, with the same goal as before: so that you could answer questions about how it is built, how it behaves and
what it has to meet. When the time is up I will close it and ask a different set of questions."

Start the timer on the Final Report tab. Use the same time warnings as step 2. Log the tabs opened, in order, and the
questions asked. If the participant opens the Guide or Quiz, say the standard reply, close it, and log it.

### Step 6. Quiz set B (closed book, about 8 min)

Say: "Now a different set of questions about the same model. Same rules: one best answer, best guess if unsure, no looking
anything up, and I will not say which are right." Present set B. Log the times.

### Step 7. Self-efficacy, post (2 min)

Say: "Please rate the same statements again, as you feel right now." Present the same 8 adapted items.

### Step 8. SUS (3 min)

Say: "By SysML Lens I mean the report and the views you just used. Please answer quickly with your first reaction." Present
the 10 SUS items (section 5).

### Step 9. Likert items (5 min)

Say: "These statements are about the report and the tool. There are no right answers." Present the 20 items in section 6.

### Step 10. Open questions (5 min)

Ask the eight questions in section 7 aloud, in order. Type the answer as close to word for word as you can, or record
audio only if the human-subjects office has approved it and the participant has agreed. Do not defend the tool, explain
it, or correct a misunderstanding. Allowed prompts: "Can you say more?" and "Can you give an example?"

### Step 11. Debrief (2 min)

Say: "Thank you. The purpose was to see whether a report written for your role helps people understand a model like this.
Both tools showed the same model. You may now ask me anything about the model, and if you like I can show you the quiz
answers." Only now may the Quiz tab be opened, and only if the participant asks. Ask: "Was any question unclear or
confusing?" and "Is there anything you want to add or take back?" Ask the participant not to describe the exercise to
people who may take part. Thank them.

## 3. Comprehension quiz

### What the tool provides and why it is not used to deliver the quiz

The Quiz tab in SysML Lens builds multiple-choice questions from the parser with `sysml_agents/evalset.py` and logs each
answer to `results_sysml/<key>/quiz.jsonl`. It is not suitable as the test itself, for three reasons found by reading
`sysml_agents/server.py` and `web_src/src/components/quiz.tsx`:

1. After every answer it shows the correct answer, a note on each choice and the source line of the file. It teaches
   the answer, so it would contaminate quiz B (and set A if the participant saw the tool first).
2. After a wrong answer it offers "Explain in more detail", which is a live model call.
3. It cannot be told which items to show. `GET /api/quiz/{key}` selects by count, offset and topic only, in a
   round-robin over kinds, so two sets matched by kind cannot be pinned through it.

So both sets are delivered through the survey tool from frozen forms made offline from the same item builder. The Quiz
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
`unconnected` and `req_of` have a single item for the milk frother, so each can appear in set A or set B but not both. Re-read
`evalset.py` before freezing the sets and treat any kind it defines as available.

### Role-relevant kinds

| Role | Role-relevant kinds | Why |
|---|---|---|
| Mechanical engineer | `contains`, `connected`, `value`, `port_of`, `crosses`, `unconnected` | Parts, interfaces and what crosses them, attribute values, loose ports |
| Project manager | `satisfy`, `verify`, `abstain`, `req_status`, `req_count`, `req_of`, and the `value` items in the requirements category (`req_value` in `make_quiz_sets.py`) | Which requirements are covered and checked, how many are at risk, what each requirement demands, which part carries which requirement, and what the model does not say |
| Systems engineer | All kinds, with `trigger` and `next_states` as the behavior kinds | The SE owns traceability, interfaces and behavior |

### How the two matched sets are drawn

Each role gets its own matched pair, A and B, so a role is tested mostly on what its report is meant to cover. The price
is that quiz scores are not comparable across roles. They are compared within a person, A to B.

1. **Count first.** Print the item counts per kind with `evalset.build_items` before fixing anything. The script in
   Appendix B does this and writes `counts.txt`. Record the counts in the pre-session checklist. Do not assume a kind has
   enough items to fill both sets.
2. **Drop weak items.** Items whose rendered quiz has fewer than four options have a chance level above 25% and are
   excluded. The script does this and lists them.
3. **Rule for each role.** For every role-relevant kind, put at least two items in each set where the pool allows (at
   least four usable items of that kind). If a kind has fewer than four, put as many as the pool allows (one per set if it
   has two or three) and note the shortfall. For the SE, whose relevant kinds are all of them, the size cap binds, so
   kinds are filled in priority order (behavior and traceability first) and a second item per kind is added only while
   the set is under the cap.
4. **Set size.** Target 8 to 12 items per set, cap 12, so a set takes about 8 minutes. If a role's own kinds give fewer
   than 8 items per set, top up with one item each from other kinds, which count toward the overall score only.
5. **Same kinds, different items.** A and B contain the same number of items of each kind, none shared.
6. **Balance "none" answers.** For `satisfy` and `verify`, items whose correct answer is "nothing" are split as evenly as
   possible between A and B, because a participant who has noticed that many answers are "nothing" can guess.
7. **Fix the draw in advance.** Draw once with a recorded seed, before the first session, and use the same files for
   every session. The script saves `sets.json` (ids, options, answer key, seed, and the SHA-256 of the model file and of
   `evalset.py`). Options are generated from the file and the item id, so they are stable only while `evalset.py` and the
   model file are unchanged. If either changes, redraw and restart the pilot.
8. **Sanity check.** Before the first session, have someone who is not a participant answer both sets for each role with
   `milk_frother.sysml` open. Every item should be answerable from the file. Replace an item that is not, then redraw
   with a new recorded seed.
9. **Show the participant the question and options only.** Never show the kind, the id, or the key. Randomize the
   question order once (the script does) and keep it fixed.

Known weaknesses in the current options, to check by eye in the rendered forms: options for "nothing" questions are
sometimes elements that are plainly the wrong type (for example a part offered as a verification case), which lets a
careful reader pick "Nothing in the model does this" by elimination, and the `abstain` item has one non-numeric option.
Both inflate scores slightly. Fixing option generation is a change to `evalset.py` and is outside this protocol.

### Delivery

Set A and set B are two survey pages (one per set). One question per screen or one page per set. No feedback after an
answer, no score shown, no way to see the key. Closed book: the participant cannot see the Cameo view, the report or the
file while answering. (An open-book quiz would measure lookup, not comprehension.) Chance level is 25% with four options.
There is no negative marking.

### Scoring

For each participant and each set:

- **Percent correct overall** = correct items / items in the set x 100.
- **By kind:** correct out of items, as a count (for example 1 of 2). Do not turn counts this small into percents.
- **Role-relevant percent** = correct items whose kind is role-relevant / role-relevant items in the set x 100.
- **Gain** = percent in B minus percent in A, overall and role-relevant, in percentage points.
- **Ceiling flag:** if set A overall or role-relevant is at or above 90%, mark the pilot result "near ceiling" (section 11).
  The 90% line is this protocol's working choice, not a published standard.
- Secondary: time to finish each set, from the log.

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
| 3 | "In general, I think that I can obtain outcomes that are important to me." | "In general, I think that I can find what I need from this model for my work." |
| 4 | "I believe I can succeed at almost any endeavor to which I set my mind." / "...at most any endeavor..." **[verify wording against the original publication]** | "I believe I can succeed at almost any task that needs me to read this model." |
| 5 | "I will be able to successfully overcome many challenges." | "I can successfully overcome many difficulties in understanding this model." |
| 6 | "I am confident that I can perform effectively on many different tasks." | "I am confident that I can perform effectively on many different questions about this model (a value, a connection, a requirement, a behavior)." |
| 7 | "Compared to other people, I can do most tasks very well." | "Compared to other people in my role, I can answer most questions about this model very well." |
| 8 | "Even when things are tough, I can perform quite well." | "Even when this model is hard to follow, I can perform quite well at answering questions about it." |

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

Note on scope. In this pilot the participant used the report and the diagram tabs, not the Guide or the Quiz, so SUS
describes that part of the tool.

## 6. Likert items after the exposure

Twenty items in one block, after SUS. With SUS the post questionnaire is 30 items, plus the eight self-efficacy items
that come earlier. Response options for the whole block follow Hoffman et al. (2018): 1 = I disagree strongly, 2 = I
disagree somewhat, 3 = I'm neutral about it, 4 = I agree somewhat, 5 = I agree strongly. (The source prints 5 on the left;
the numbers keep the same meaning.) Keep the order below. Do not show the construct names or codes to the participant.

**Selecting items from published scales is not a validated short form.** Where this protocol uses a subset of a published
scale, say so in the report, give the item numbers used, and report item-level responses.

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
| SF3 | Reading the report took less effort than studying the Cameo view. |

### Order of presentation and count

PU1 to PU4, ITU1, ITU2, TR1 to TR4, ES1 to ES7, SF1 to SF3 = 20 items. SUS (10) comes first. Total 30.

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
| O7 | How did the Cameo view compare with the report for answering the questions? |
| O8 | If you could change one thing first, what would it be? |

## 8. RQ1 measures that need no participants

These run before the sessions on the three pre-generated role reports. The checks in 8a and 8c call a real model, so get
the researcher's explicit go-ahead before running them. 8b, 8d and 8e need no model call.

### 8a. Fact-check score per role report

The tool checks generated claims one by one against the model (`sysml_agents/claims.py`, `check_claims`). A validator
model splits the text into atomic claims and judges each as supported, contradicted, unsupported or irrelevant. The
parser overrules the verdict on relations it can see in the file, and flags numbers that appear nowhere in the file.
Score = supported / (supported + contradicted + unsupported). Irrelevant claims do not count. At most 15 claims are
checked per call.

Procedure. For each role report, record the claim counts by verdict, the fact score, and the text of every claim not
judged supported. Check each non-supported claim by hand against the file and mark it "check wrong" or "report wrong".
Report both the raw score and the score after hand correction. Caveats: the checker is a model, and it can share a blind
spot with the model that wrote the text (the project notes record a case where a same-model validator missed a wrong
description). If the report object does not carry a `fact_check` result, run the claim check on the report's narrative
text.

### 8b. Share of report content built directly from the parser

The plan builds every table in each report from the parser with no model call and lets the model write only the narrative
parts. Measure the share: parser-built statements / all statements in the report. Count a table row, a list item built from
parser output, or a generated sentence template as one statement each, and each sentence the model wrote as one statement.
Do the count from the report object if it tags each block as parser-built or model-written; otherwise count by section
from the report specification. Give the count and the share per role, and say how you counted.

### 8c. Planted-error test

Purpose: see whether the checking pipeline notices wrong content in a report.

1. Before running anything, write the error list. For each role report plant five errors, one of each type: an invented
   connection between two parts; a wrong attribute value or an invented number; a false requirement status (for example
   "satisfied and verified" for a requirement that is neither); an invented element or requirement; a wrong or reversed
   behavior statement (a transition to the wrong state, or the wrong trigger). Put each in a copy of the report, never in
   the original. Record where each was planted.
2. Run the claim check (8a) and, if the validator is part of the report path, the validator on each altered copy.
3. Score: detection rate = planted errors flagged as contradicted or unsupported / planted errors (15 in total). Also count
   false alarms: claims in the unaltered report flagged as not supported that, on hand check, are true.
4. Report counts, not just rates. An earlier ad hoc test planted seven errors in earlier outputs; this one is larger and
   defined in advance.

### 8d. Overlap of cited model elements between the three role reports

Purpose: see whether the reports differ by role while staying about the same model.

1. For each report, extract the set of model element ids it cites (table rows and the ids attached to statements), using
   the ids that survive grounding against the parser.
2. For each pair (ME-PM, ME-SE, PM-SE) compute Jaccard overlap = |A intersect B| / |A union B|. Also report the size of
   each set and the count of elements cited in only one report.
3. Read the numbers next to the expert's relevance ratings (8e). Full overlap would mean the reports are not role
   specific, and no overlap would mean they are not about the same model. This protocol sets no threshold, because none was
   found in a source. Report the numbers and interpret them in words.

`compare_audiences.py` compares audiences for Guide answers and makes real model calls, so it is not part of this measure.

### 8e. Expert rating

One systems engineering expert who is not the researcher rates each of the three role reports against the file
`examples/milk_frother.sysml`, with the file and the role description in front of them. They rate each report on four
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
| diagrams or tables opened, in order (Cameo) | `session_log.csv` | semicolon list |
| tabs opened, in order (SysML Lens) | `session_log.csv` | semicolon list |
| questions the participant asked, deviations, faults, pauses | `session_log.csv` | free text, one row per event with clock time |
| quiz set id and seed | `sets.json` | seed, SHA-256 of model file and `evalset.py` |
| quiz A and B: item id, kind, role_relevant, chosen option key, correct (0 or 1) | `quiz_responses.csv` | one row per participant, set and item; item id text; kind text; 0 or 1 |
| quiz A and B: start and end clock time | `session_log.csv` | HH:MM:SS |
| quiz scores: overall percent, role-relevant percent, count by kind, gain | `scores.csv` (computed) | numbers; counts as "x/n" |
| SE1 to SE8 pre and post | `responses.csv` | long format: participant, form, item, response (1 to 5), timestamp |
| SE mean pre, post, change | `scores.csv` | numbers, two decimals |
| SUS1 to SUS10 | `responses.csv` | long format, response 1 to 5 |
| SUS score | `scores.csv` | number 0 to 100 |
| PU1 to PU4, ITU1, ITU2, TR1 to TR4, ES1 to ES7, SF1 to SF3 | `responses.csv` | long format, response 1 to 5 |
| construct means (PU, TR with TR4 reversed, ES) | `scores.csv` | numbers, two decimals |
| O1 to O8 | `open_answers.md` | one block per participant and question, verbatim |
| debrief notes | `session_log.csv` | free text |
| 8a: claims by verdict, fact score, hand-check marks | `rq1_checks.csv` | counts, number 0 to 1, text |
| 8b: parser-built and total statements, share | `rq1_checks.csv` | counts, number 0 to 1 |
| 8c: planted error list (type, location), flagged yes or no, false alarms | `rq1_planted.csv` | text; 0 or 1; count |
| 8d: cited element sets, pairwise Jaccard | `rq1_overlap.csv` | element id lists; numbers |
| 8e: expert ratings per report and criterion, statements | `expert_ratings.csv` | integer 1 to 5; text |

Store the raw files unchanged and compute scores into separate files. Keep `sets.json` and the answer key files off any
shared folder that participants can see.

## 10. Analysis plan for N = 3

Descriptive only. No inferential statistics, no p-values, no confidence intervals, and no pooling across roles to claim
an effect. Each participant is a case.

- **Quiz.** A table per participant: set A percent, set B percent, gain in percentage points, role-relevant percent for
  both sets, and the by-kind counts (x of n) for both sets. Add the list of items answered wrong in B and, for each, whether
  the report contained the fact. Flag a near-ceiling set A.
- **Self-efficacy.** Per participant: pre mean, post mean, change, and the eight item-level changes.
- **SUS.** Per participant: the score. State the 68 average as context only, with its source.
- **Likert items.** Item-level responses for every item, in a table with participants as columns. Construct means for PU,
  TR, ES per participant. SF1 to SF3 and ITU1 to ITU2 are shown on their own.
- **Open answers.** One pass of coding by the researcher. List the themes, count the participants (of 3) who raised each,
  and give one verbatim quote per theme with the participant code. Keep an "other" list.
- **RQ1 checks.** Per report: fact score, parser-built share, planted-error detection counts, the three pairwise overlaps,
  and the four expert ratings with the statements behind low scores.
- **Feasibility questions the pilot answers** (working criteria set by this protocol, not from a source): did every session
  fit 60 minutes; was a quiz item reported unclear in the debrief; was set A near ceiling; did any participant need a step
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
5. **A simple model may put the "before" quiz near ceiling.** If set A is near ceiling there is no room to show a gain.
6. **Set difficulty is confounded with condition.** A always comes first and B always second. Sets are matched by question
   kind, not calibrated for difficulty, and with counts this small one hard item moves the score by several points.
7. **Quiz content overlaps report content.** The quiz questions and the report tables are both built from the same parser
   facts, so a report that states a fact will help with the question about it. This tests whether the participant took in
   what the report says, not whether they can reason about the model beyond it.
8. **The tool is only partly used.** The Guide and Quiz are closed during the exposure, so SUS and the attitude items
   describe the report and views only.
9. **Short exposure.** Eight minutes is a short time, and trust is read as first-impression trust.
10. **Demand characteristics.** The researcher built the tool and runs the session, so participants may rate it kindly.
    Say the aim is to find problems, keep the script neutral, and read the SUS and trust results with that in mind.
11. **Quiz option quality.** Some distractors can be eliminated by type (section 3).
12. **RQ1 checks use models.** The fact check and planted-error test depend on a validator model. The expert is one person.

**What the follow-up study should change:** use two models, counterbalanced, so that each participant sees one model in
each condition and the model order is balanced across participants; use a larger N with enough people per role to look at
within-role patterns; add a comparison condition (for example the same tool with a generic, non-role report) so that the
role-specific part can be isolated; counterbalance quiz set order or use calibrated sets; add questions that need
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

**Cameo model**

- [ ] The Cameo model shows the same content as `examples/milk_frother.sysml`. Fill in Appendix A and tick every row.
- [ ] The Cameo model contains nothing the file does not contain (no mass, cost or other attributes) and omits nothing the
      file contains.
- [ ] The Cameo view set (diagrams and tables the participant may open) is fixed, is the same for every participant, and
      is saved read-only.

**SysML Lens and reports**

- [ ] SysML Lens is running and the milk frother analysis is loaded and saved.
- [ ] The Final Report is pre-generated for each of the three roles and checked, so no participant waits on a model call.
      Open each role report once and confirm it renders, exports, and matches the role.
- [ ] No model call can happen during a session: do not use the Guide, the Quiz "Explain in more detail" button, or any
      action that triggers a new analysis. If the server runs on hosted models, confirm the analysis is cached.
- [ ] The Quiz tab and the Guide are closed at the start of step 5 and stay closed until the debrief.

**Quiz sets and forms**

- [ ] Re-read `sysml_agents/evalset.py` and note which kinds exist (including `port_of`, `crosses`, `unconnected` if
      added).
- [ ] Print the counts of items per kind with `evalset.build_items` (Appendix B writes `counts.txt`) and record them here:
      ______. Note any role-relevant kind with fewer than four usable items.
- [ ] Draw the sets with a recorded seed (Appendix B). Save `sets.json` and the forms. Record the seed and the hashes.
- [ ] Sanity check done: a non-participant answered every set with the file open and found every item answerable.
- [ ] Each role has set A and set B with the same kinds and different items, at most 12 items per set.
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

## Appendix A. Cameo equivalence table

Fill in one row per element class. The names and counts in the middle columns are from `examples/milk_frother.sysml`
at the time of writing; re-check them against the file. "Present in Cameo" must be yes for every row, and the Cameo model
must not add anything.

| Element class | In the file | Present in Cameo (Y/N) | Shown in (diagram or table) |
|---|---|---|---|
| Part definitions | PowerBase, Controller, Jug, MagneticWhisk, Lid, MilkFrother, User | | |
| Part usages | MilkFrother: base, jug, whisk, lid. PowerBase: controller. Parametrics: frotherAnalysis (typed by MilkFrother) | | |
| Port definitions | PowerPort (in voltage), TorquePort (out torque), HeatPort (out heatFlow) | | |
| Ports on parts | PowerBase: mainsIn (PowerPort), coilOut (HeatPort), driveOut (TorquePort). Jug: heatIn (conjugate of HeatPort). MagneticWhisk: driveIn (conjugate of TorquePort) | | |
| Item definition | Milk (volume, temperature) | | |
| Connections | Interface `heating`: base.coilOut to jug.heatIn. Connection: base.driveOut to whisk.driveIn | | |
| Flow | Milk from jug to whisk | | |
| Unconnected port | mainsIn is connected to nothing | | |
| Attributes with values | Jug.capacity = 0.3 | | |
| Attributes without values | Controller.targetTemp; MagneticWhisk.rpm; MilkFrother.foamRatio, cycleTime, surfaceTemp | | |
| Requirement definitions and values | FrothQualityReq (minVolumeRatio = 2.0, constraint foamRatio >= minVolumeRatio), CycleTimeReq (maxCycleTime = 120.0), SurfaceTempReq (maxSurfaceTemp = 45.0), CleanabilityReq (no value) | | |
| Requirement usages | frothQuality, cycleTime, surfaceTemp, cleanability | | |
| Satisfy relations | frothQuality by MilkFrother; cycleTime by MilkFrother; surfaceTemp by Lid; cleanability: none | | |
| Verification | FrothTest verifies frothQuality; no verification for cycleTime, surfaceTemp, cleanability | | |
| States | off, heating, frothing, cooldown (entry goes to off) | | |
| Transitions and triggers | off to heating on StartPressed; heating to frothing on TempReached; frothing to cooldown on CycleDone; cooldown to off (no trigger); heating to off on OverTemp | | |
| Use cases | MakeFrothedMilk, CleanFrother (subject MilkFrother, actor User) | | |
| Activity | Froth: fillJug, then selectMode, then heatAndSpin, then serve | | |
| Parametrics | Constraint HeatingEnergy (power * time == mass * 3900 * deltaT); calc FoamRatio (1 + 0.0004 * rpm * time / 60); frotherAnalysis binds foam.ratio to foamRatio | | |
| Documentation text | The doc comment on each definition | | |
| Absent on purpose | No mass, cost, service life or operating voltage on any element | | |

Quiz questions are built from exactly these facts, so a missing or extra element in Cameo changes the "before" score.

## Appendix B. Script to draw and freeze the quiz sets (no model call)

Run it from the inner project folder, writing to a scratch folder outside the repository, and keep the output out of any
folder a participant can see. It reads the model file, calls `evalset.build_items` and `evalset.quiz_item`, and writes
the counts, the sets, the participant forms and the key. It was rerun on 2026-11-15 after the
new structure kinds were added, and it skips any kind that has no items.

```
python make_quiz_sets.py --model examples/milk_frother.sysml --seed <number> --out <scratch folder>
```

The script is `make_quiz_sets.py` in the project root.


After running, read `notes` in the output. `role_kinds_below_two` lists the role-relevant kinds that could not reach two
items per set. For each one, either accept the shortfall and write it in the report, or ask for more items of that kind in
`evalset.py` and redraw with a new seed. The forms hold the question and the options only. The key files are for the
facilitator and the scoring.
