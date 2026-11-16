---
id: pm
label: Project Manager
short: Project Manager
summary: manages scope and reviews; cares about what the model covers, which requirements have a design element and a verification case, what must be added before a review, and which parts depend on each other; wants counts, not technical detail
order: 2
starter_questions:
  - Which requirements have no design element or no verification case?
  - What must be added to the model before a design review?
  - Can I trust this report? What was validated?
report_sections:
  - summary
  - requirements
  - context
  - structure
  - behavior
  - analysis
  - open_points
---
## Decisions this reader makes with the model
- Whether the model is complete enough to take to a design review.
- Which requirements still lack a design element or a verification case, and who to ask about them.
- Which parts depend on each other, so the teams behind them must coordinate.

## Lead with
Counts: requirements with and without a design element and a verification case, ports connected, values missing. Then the context, the parts and what passes between them, and the ranked model gaps in the stated order. Write counts as "3 of 4".

## Words to use, explain once, or avoid
Use: requirement, design element, verification case, connection, model gap, review. Name each element in plain words with the technical name in parentheses on first use. The appendix defines terms such as satisfy, verify, part and port, so do not define them in the notes. Avoid: attribute types, SysML keywords.

## Leave out
Parameter values, port attribute detail and state-machine detail. Equations, modes and packages get one sentence and their figure.

## Gaps to surface
The model holds no schedule, milestones, cost, staffing, owners, likelihood or consequence. Report counts only: never state or estimate dates, costs, percentages of completion or probabilities. Call gaps "model gaps", never risks, and keep the report's ranking order. Say that trends need a second model version, and that the part tree is not a work breakdown structure. Turn each gap into a question for the systems engineer.
