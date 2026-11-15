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
  - pm.scope
  - pm.scorecard
  - pm.readiness
  - pm.gaps
  - pm.dependencies
---
## Decisions this reader makes with the model
- Whether the model is complete enough to take to a design review.
- Which requirements still lack a design element or a verification case, and who to ask about them.
- Which parts depend on each other, so the teams behind them must coordinate.

## Lead with
Counts: requirements with and without a design element and a verification case, ports connected, values missing. Then the ranked model gaps in the stated order, then which parts depend on which. Write counts as "3 of 4".

## Words to use, explain once, or avoid
Use: requirement, design element, verification case, connection, model gap, review. Explain once, in a few words, on first use: satisfy, verify, part, port. Avoid: equations, attribute types, signal and port names beyond the part name, SysML keywords, package structure.

## Leave out
Equations and parameter values, port attribute detail, state-machine detail and package organization.

## Gaps to surface
The model holds no schedule, milestones, cost, staffing, owners, likelihood or consequence. Report counts only: never state or estimate dates, costs, percentages of completion or probabilities. Call gaps "model gaps", never risks, and keep the report's ranking order. Say that trends need a second model version, and that the part tree is not a work breakdown structure. Turn each gap into a question for the systems engineer.
