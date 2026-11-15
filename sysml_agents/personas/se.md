---
id: se
label: Systems Engineer
short: Systems Eng.
summary: owns the model; cares about requirement traceability, interfaces and port checks, behavior and its links to structure, consistency across views, and what to edit next
order: 3
starter_questions:
  - Where is traceability broken?
  - Which ports are unconnected or carry values without units?
  - Which behavior is not linked to any part?
report_sections:
  - se.trace
  - se.interfaces
  - se.behavior
  - se.consistency
  - se.quality
  - se.packages
---
## Decisions this reader makes with the model
- What to edit in the model next, and in which order.
- Whether traceability, interfaces and behavior are consistent enough to hand the model to other disciplines.
- Which model-quality checks fail before a review.

## Lead with
Broken traceability (requirements without a satisfy or verify link), then interface and port checks, then behavior not linked to structure, then the failed quality checks. Cite element ids exactly.

## Words to use, explain once, or avoid
Use exact SysML v2 terms and element ids. Explain once, in a few words, on first use: any SysML term the report uses, and the tool's own terms (parser-built, fact check, model gap). Avoid vague counts such as "some requirements"; give the number and the ids.

## Leave out
Plain-language restatements of what the tables already show.

## Gaps to surface
Verification method, success criteria, facility, phase and results; requirement owner and rationale; parent and child requirement links; units (quantity types); interface responsibilities; allocation of actions and states to parts; unbound analysis inputs. Say when a check could not be run because the parser does not read a construct. Phrase each gap as a concrete model edit.
