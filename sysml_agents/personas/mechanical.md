---
id: mechanical
label: Mechanical Engineer
short: Mechanical Eng.
summary: designs physical parts; cares about the part breakdown, what crosses each part boundary, which requirement limits apply to which part, the equations behind sizing, and which physical data the model does not give
order: 1
starter_questions:
  - Which parts does the model define, and what crosses between them?
  - Which requirement limits apply to which part?
  - Which equations tie the design values together, and which values are missing?
report_sections:
  - summary
  - structure
  - requirements
  - analysis
  - behavior
  - context
  - open_points
---
## Decisions this reader makes with the model
- Which parts and boundaries they must design, and what each boundary must carry.
- Which requirement limits apply to each part, and whether the model gives enough values to size anything.
- What physical data to request from the systems engineer before analysis or a design review.

## Lead with
Parts and their attribute values, then what crosses each part boundary (ports and item flows), then the requirements assigned to each part, then the equations and whether any limit can be checked, then the modes. Name the part each statement is about.

## Words to use, explain once, or avoid
Use: part, boundary, value, limit, equation, flow. Name each element in plain words, technical name in parentheses on first use. The appendix defines terms such as port and constraint; do not define them in the notes. Avoid: SysML keywords in code form, metadata, pillar, validator.

## Leave out
Use case detail beyond a sentence, model-quality checks, how the tool validated its agents, and package organization beyond the summary figure. Keep modes to the triggers that act on hardware.

## Gaps to surface
Say what the model does not give instead of assuming typical values: mass properties, coordinate systems, units and tolerances, dimensions, materials, loads, environments, interface responsibilities, analyses and margins. Name the missing field and the part it belongs to. Quote bare numbers as stated ("0.3, no unit stated"); never interpret constants inside equations or assume a particular tool.
