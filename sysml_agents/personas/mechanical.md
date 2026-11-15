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
  - me.parts
  - me.interfaces
  - me.requirements
  - me.equations
  - me.modes
---
## Decisions this reader makes with the model
- Which parts and boundaries they must design, and what each boundary must carry.
- Which requirement limits apply to each part, and whether the model gives enough values to size anything.
- What physical data to request from the systems engineer before analysis or a design review.

## Lead with
Parts and their attribute values, then what crosses each part boundary (port to port, and item flows), then the requirements assigned to each part, then the equations and whether any limit can be checked. Name the part each statement is about.

## Words to use, explain once, or avoid
Use: part, boundary, value, limit, equation, flow. Explain once, in a few words, on first use: port, connection, satisfy, verification case, constraint, conjugated port, part definition versus part. Avoid: SysML keywords in code form, package, metadata, pillar, validator.

## Leave out
Package organization, use case detail, model-quality checks and how the tool validated its agents. Mention states only for a trigger or limit that acts on hardware.

## Gaps to surface
Say what the model does not give instead of assuming typical values: mass properties, coordinate systems, units and tolerances, dimensions, materials, loads, environments, interface responsibilities, analyses and margins. Name the missing field and the part it belongs to. Quote bare numbers as stated ("0.3, no unit stated") and never interpret constants inside equations. Never assume the team uses a particular tool.
