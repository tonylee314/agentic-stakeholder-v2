# Final Report specification

Status: approved by the researcher with all nine recommendations of section 10. The backend is built (2026-11-15): `sysml_agents/report.py`, `POST /api/report`, `python run_sysml.py report`. This file is the contract for the backend and the GUI.
Evidence references point to [ARTIFACT_EVIDENCE.md](ARTIFACT_EVIDENCE.md): `S01` to `S29` are its source IDs, `E4.2` means its section 4.2.

## 1. What a Final Report is

One document per role (mechanical engineer `mechanical`, project manager `pm`, systems engineer `se`) per analyzed model.
It has a fixed skeleton shared by all roles and a fixed list of role sections. Export is Markdown and browser print.

| Rule | Detail |
|---|---|
| Reader baseline | One baseline for all roles: competent in their own discipline, basic modeling literacy. Each SysML term is explained once on first use. No experience levels. |
| Faithfulness | Every table, count and check is built from the parser (`ModelIndex`) with no model call. The model writes only short narrative fields. |
| Cost | One narrative call per role, then one claim-check call (`claims.check_claims`) on that text. The first report for a model adds one more claim check, on the system-brief synthesis paragraph; the second and third role find it in the LLM cache. So 3 calls for the first report and 2 for each other role (7 for all three). Nothing else calls a model. |
| Input | Only validated pillars are used (as in `synthesizer.explain`) and the synthesis only when it validated (`explain` does not check that flag; the report does). |
| Role views | The role sections are this project's own viewpoints. SysML v2 defines no role viewpoints (S10, E2). Each is documented in section 3 in ISO/IEC/IEEE 42010 terms (S12 clause 6, abstract only). |
| "Leave out" choices | No source says what a role can skip (E0 finding 8, E3.3, E4.3, E5.3). Every "leave out" choice in this spec is **design judgment, to be tested in the pilot**. |

## 2. Shared skeleton (identical for every role)

Section ids are stable; the GUI, the export and the study logs use them.

| # | id | Title | Built by | Content | Evidence |
|---|---|---|---|---|---|
| 0 | `header` | (no title) | parser and pipeline metadata | Model file name, source SHA-256 (first 12 hex), analysis key, analysis date (`final["created"]`), report date, audience label, reader-baseline line, trust block (2.1) | S12 clause 6 (stakeholder named); S16 App A (trust items) |
| 1 | `bottom_line` | Bottom line | model | At most 3 sentences, 60 words: what the system is, the state of the model for this role, the first thing to act on | S15 1.2 p.6 (explanations are selected). Sentence count is design judgment (E8) |
| 2 | `system_brief` | The system in brief | parser plus synthesis | Fact strip (parser) and one synthesis paragraph, the same text for every role (2.2) | S12 Introduction; design judgment |
| 3 | role sections | (per role, section 4) | parser, plus one optional model sentence each | Tables and counts | per section |
| 4 | `not_in_model` | Not in the model | parser | Role checklist of information the role's documents need, each item marked found, partial or not found (2.3) | E0 findings 2, 3, 5; E10 bullet 2 |
| 5 | `next` | Next actions and questions | parser (actions) plus model (questions) | Up to 5 next actions from the ranked gap list (templates, 2.4) and 2 to 4 questions. Title for ME and PM: "Next actions and questions for the systems engineer". Title for SE: "Next actions and questions for the model author" | S15 1.2 (explanation is social); S09 (PM and SE communication) |
| 6 | `glossary` | Terms used in this report | static dictionary | Only the SysML terms that appear in this report, from the fixed dictionary in 2.5 | S23 abstract (notation and domain readings interfere) |
| 7 | `provenance` | About this report | parser | Appendix: every model-written and synthesis block with its element ids and fact-check verdicts | section 6 |

### 2.1 Header trust block

| Field | Source |
|---|---|
| Pillars validated, e.g. "4 of 4 (requirements, structure, behavior, packages)" | `final["pillars"][p]["validated"]` |
| Synthesis validated (yes or no) | `final["synthesis"]["validated"]` |
| Fact check of the model-written text: "N of M claims supported (score S)", or "fact check unavailable" | `check_claims(...)["counts"]`, `["fact_score"]`, `["error"]` |
| Fact check of the system-brief synthesis paragraph, once per model (same format; "unavailable" when the check fails) | `check_claims` on the paragraph, recorded as `trust.synthesis_check` |
| Parser warnings: count, with "constructs the parser could not read are listed in the validation details" | `len(index.warnings)` |
| Statements built from the model file: "P of T" | computed (6.2) |
| Fixed line: "Tables and counts come straight from the model file. Text marked *written by the model* was checked claim by claim." | static |

This block replaces the plan's PM-only section "How far to trust this report" and is shown to every role.

### 2.2 System in brief

| Part | Content | Source | Empty state |
|---|---|---|---|
| System of interest | Name and description | `views.guess_soi`, then `Element.name`, `Element.doc` | "The parser could not identify a system of interest." |
| Top-level parts | Names of the direct part usages of the system of interest | `Element.children` of the system of interest, kind `part` | "No parts under the system of interest." |
| Operating steps | The action chain of the action definition with the most successions, in order | `index.relations` kind `succession` (as in `views_text.behavior_view`) | Fall back to `synthesis.operational_story` (tagged `synthesis`); if absent, "The model defines no operating sequence." |
| Uses | Use case names and their actors | elements kind `use case def`, `use case`; children kind `actor` | "No use cases in this model." |
| Overview paragraph | `synthesis.soi.purpose` and `synthesis.overview` | `final["synthesis"]["output"]`, tagged `synthesis` | Omitted when the synthesis did not validate; the header says so |

### 2.3 Not in the model (role checklist)

One table per report: Item, Found in the model, Matched elements, Why this role needs it (static text), Evidence.
Detection is mechanical and looks only at **design attributes** (attributes owned by part, port and item definitions) and **analysis
parameters** (attributes owned by constraints and calculations). Requirement limits are excluded; they appear in the requirement tables.

- **found**: a design attribute whose name or type matches the item's keywords has a value. A name matches when one of its camel-case segments (case-insensitive) equals a keyword or starts with it, so `temp` finds `temperature` and `targetTemp`. Only the owner and rationale row also searches requirement attributes;
- **partial**: matches exist but have no value, or exist only as analysis parameters;
- **not found**: no match. The report says "not found", never "absent", because keyword matching can miss differently named data.
- "never in a model" items are always shown as "not in the model". Matched element ids are always shown so the reader can check.

| Item | Keywords or rule | ME | PM | SE | Evidence |
|---|---|---|---|---|---|
| Mass properties | `mass`, `weight`, `inertia`; or type ending `MassValue` | yes | yes | | S01 App L 3.2.1; S06 Table 10 |
| Coordinate systems | `coordinate`, `frame`, `origin`, `axis` | yes | | | S01 App L 3.1.3 |
| Units | count of attributes typed by a quantity type (ISQ, SI, or a type ending `Value`) against all attributes | yes | | yes | S01 App L 3.1.4; S06 Table 29 |
| Tolerances | `tolerance`, `tol` | yes | | | S01 App L 3.1.4 |
| Dimensions | `length`, `width`, `height`, `diameter`, `radius`, `thickness` | yes | | | S02 Table G-6 entrance 6 (preliminary drawing tree) |
| Materials | `material`; description text is not searched | yes | | | S02 Table G-7 criterion 13 |
| Structural and mechanical loads | `load`, `force`, `torque`, `stress`, `stiffness`, `pressure` | yes | | | S01 App L 3.2; S05 PDR, CDR |
| Thermal and environments | `temp`, `heat`, `thermal`, `environment`, `humidity`, `vibration` | yes | | | S01 App L 3.2; S05 |
| Electrical power | `voltage`, `current`, `power` | yes | | | S01 App L 3.2 |
| Interface responsibilities | never in a model | yes | | yes | S01 App L 3.1.2 |
| Analyses expected at review (stress, thermal, margins) | never in a model; the row lists the model's constraints and calculations as "what the model has" | yes | | | S05; S02 Table G-7 criterion 13 |
| Margins and allowances | `margin`, `allowance`, `contingency` | yes | yes | | S01 App J 7.4; S04 p.169 |
| Verification method | see `se.trace` (4.3) | | | yes | S01 Table D-1 |
| Verification success criteria, facility, phase, performing organization, results | never in a model | yes (results only) | | yes | S01 Table D-1 |
| Requirement owner, rationale, verification lead and level | `owner`, `rationale` attributes | | | yes | S01 Table 4.2-2 |
| Schedule, milestones, dates | never in a model | | yes | | S03 App H 2.3 to 2.5 |
| Cost, budget, staffing | never in a model | | yes | | S03 App H 2.3 to 2.5 |
| Risk likelihood, consequence, owner, closure date, mitigation | never in a model | | yes | | S08 2.3.4 |
| Work breakdown structure | never in a model; the part tree is not the WBS | | yes | | S03 App H 2.2; S06 p.17 |
| Trends (requirement, interface, verification) | always "needs a second model version" | | yes | | S03 App H; S04 p.169 |
| ICD approval status, TBD and TBR burn-down | never in a model; design attributes without values are shown as a proxy count | | yes | yes | S04 p.169; S02 Table G-6 criterion 13 |
| Allocation history | needs model versions | | | yes | S07 p.111 |

### 2.4 Gap list, ranking rule and next-action templates

All roles share one parser-built gap list (`G1`, `G2`, ...). The PM sees it as a table (`pm.gaps`); every role's `next` section shows the
top five after the role filter. Gaps are **model gaps, not risks**: they carry no likelihood, consequence, owner or date (S08 2.3.4, E5.2).

**Ranking rule (printed in the report under the gap table):** by gap type in the order below, then by source line. The order is design
judgment: a requirement with no design element has nothing accountable for it; one with no verification case has no planned evidence; an
open port blocks integration; unbound analysis inputs block sizing; missing values are the most numerous and least specific.

| Rank | Gap type | Detection | Next-action template (ME and PM add the prefix "Ask the systems engineer to") | ME | PM | SE |
|---|---|---|---|---|---|---|
| 1 | Requirement not satisfied | `requirement_table` row with empty `satisfied_by` | "add a satisfy link from a part to {req}, or record why none applies" | yes | yes | yes |
| 2 | Requirement not verified | `satisfied_by` not empty and `verified_by` empty (a requirement with neither is listed once, as rank 1) | "add a verification case for {req} and name its method" | yes | yes | yes |
| 3 | Port never connected | `rule_checks` item "is never connected" | "connect {part}.{port} or state what it connects to outside the system" | yes | yes | yes |
| 4 | Analysis input not bound | constraint or calc usage whose definition's `in` parameters have no `bind` relation | "bind {params} of {usage} to design attributes" | yes | yes | yes |
| 5 | Behavior not linked to structure | no relation of kind `performs`, `exhibits` or `allocate` in the model | "assign actions or states to the parts that carry them" | | yes | yes |
| 6 | Design attributes without values (one aggregated gap) | design attributes with `value` None | "give values with units to {first five names}" | yes | yes | yes |
| 7 | No units (one aggregated gap) | all attributes (design, analysis and requirement limits) not typed by a quantity type | "type attributes with quantity types so units are stated" | yes | | yes |

The "why this kind of gap matters" column of `pm.gaps` uses the clause for that type from the ranking-rule paragraph (static text). Types 5 and 7 have no clause in the paragraph above, so the report uses: "Behavior that no part carries has no accountable owner." and "Without quantity types the units of a value are not stated."

### 2.5 Glossary dictionary (static)

An entry is included only if its term appears in the rendered report. Definitions are fixed and identical for all roles.

| Term | Definition |
|---|---|
| part definition, part | A part definition is a reusable kind of component; a part is one use of it inside something else (the jug is a part defined by Jug). |
| attribute | A named property of a part or port, optionally with a value. |
| port | A named point on a part's boundary where something crosses. |
| port definition | The kind of a port: what it carries and in which direction. |
| conjugated port | A port that mirrors its definition, so what flows out of the definition flows in here. |
| connection, interface | A link between two ports; an interface is a connection with a name. |
| flow | Something (an item) that moves from one part to another. |
| item | A thing that moves or is stored, such as milk. |
| requirement | A statement the system shall meet, optionally with limit values. |
| satisfy | A link saying which design element is meant to meet a requirement. |
| verification case | A planned check that a requirement is met. |
| verify | A link from a verification case to the requirement it checks. |
| constraint | An equation or condition that values must obey. |
| calculation | A formula that computes a value from inputs. |
| bind | A link that makes two values equal, such as a formula output and a part attribute. |
| state, transition, trigger | A state is an operating mode; a transition moves between modes when its trigger event occurs. |
| action | A step of behavior; actions in sequence form an activity. |
| use case | A goal a user reaches with the system. |
| package | A folder that groups model elements. |

## 3. Role viewpoints in ISO 42010 terms

These are this project's own viewpoints, not standard ones (S10 defines none). Recorded as stakeholder, concerns and what the view shows.

| Role | Stakeholder | Concerns (decisions made with the model) | View shows | Model kinds used |
|---|---|---|---|---|
| ME | Mechanical engineer designing parts of the system | Which parts and boundaries to design; what crosses each boundary; which limits apply to which part; which equations size what; what physical data is missing (E4.1) | Product breakdown, interface matrix, requirements by part, equations and limit checks, short mode table | structure, requirements, parametrics, state machine |
| PM | Project manager responsible for scope and reviews | Is the model's scope covered by design elements and verification; what must be added before a review; which parts depend on each other; what to ask the SE (E5.1) | Counts, requirement scorecard, review readiness checks, ranked model gaps, part dependencies | requirements, structure (top level only) |
| SE | Systems engineer who owns the model | Where traceability, interfaces and behavior are incomplete or inconsistent; which quality checks fail; what to edit next (E3.1) | Traceability matrix, interface inventory, behavior, consistency findings, quality checklist, package organization | all |

## 4. Role sections

"Source" names the parser field or function. "New helper" means a pure parser function the implementer adds to `report.py` (list in 7.1).
Each role section may also carry one model-written sentence (`section_notes`, section 5); the tables never depend on it.
The persona files list each role's section ids in order under `report_sections`.

### 4.1 Mechanical engineer

Sections: `me.parts`, `me.interfaces`, `me.requirements`, `me.equations`, `me.modes`.
Leave out (design judgment): package organization, use case detail, model-quality checklist, validation mechanics.

| id | Title | Purpose | Evidence |
|---|---|---|---|
| `me.parts` | Parts and their properties | Show the product breakdown and every value the model gives for each part | S01 4.2, App G Fig G.3-1; S06 Tables 20, 21 (E4.2 rows 1, 2) |
| `me.interfaces` | What crosses each boundary | Show every part-to-part interface and every open port | S01 App L 3.1.1, 3.2; S06 Tables 28, 29; S10 interconnection and grid views; matrix, not N2 (E0 finding 10) |
| `me.requirements` | Requirements on each part | Show which limits apply to which part and whether each is verified | S01 Table D-1 (E4.2 row 6) |
| `me.equations` | Equations and limit checks | Show the equations, what they are bound to, and whether any limit can be checked | S01 App J 7.4; S06 Tables 8 to 10 (E4.2 rows 7, 8); E7 "margin check only when the model states a limit" |
| `me.modes` | Operating modes | Short list of modes and triggers that can act on hardware | S02 Table G-7 entrance 6.e, weak (E7: "keep, but short") |

**`me.parts`**

| Column | Source | Notes |
|---|---|---|
| Part (path from the system of interest, e.g. `base.controller`) | new helper `part_tree(index, soi)`: same walk as `views.ibd` `expand` | First row is the system of interest itself |
| Defined by | `typed_by` relation (`views._type_def`) | |
| Contains | children kind `part` | |
| Attributes | children kind `attribute` of the part definition: `name = value`, or `name (no value)`; type shown when not `Real` or `Integer` | Never add a unit the model does not state |
| Ports | children kind `port` | |
| Description | `Element.doc` of the part definition | |
| Count line | "N parts; A part attributes, V with a value; U typed with units" | parser |
| Outside the system tree | part usages and part definitions not under the system of interest, one line each with their role (actor, analysis context) | parser |

Empty state: "The model defines no parts under the system of interest."

**`me.interfaces`**

1. Interface matrix: rows and columns are the top-level parts; a cell lists what crosses from row to column: the connection name, the port pair and the port definition name (for example "heating: coilOut to heatIn (HeatPort)"), or the item name and "(flow)". Empty cells
   stay blank. Source: new helper `interfaces(index, soi)` from relations kind `connect` and `flow`, mapping `src_part` and `dst_part` (or
   `src` and `dst` for part-to-part flows) up to the top-level part.
2. Interface list:

| Column | Source |
|---|---|
| From (part.port) | `Relation.src_part`, `Relation.src` |
| To (part.port, "conjugated" when `Element.conjugated`) | `Relation.dst_part`, `Relation.dst` |
| Name | `Relation.label` for `connect`; "(unnamed)" otherwise |
| Kind (connection or flow) | `Relation.kind` |
| What crosses | port definition attributes with direction and value (`Element.direction`, `Element.value`), or the flow item and its attributes |
| Port definition | `Element.type` of the port |

3. Open ports: part.port, port definition, what it would carry. Source: `views.rule_checks` items "is never connected".

No interface-type labels (mechanical, fluid, power, signal) are inferred from names; the port definition name is shown instead.
Empty states: "No connections or flows between parts are modeled." and "Every port is connected."

**`me.requirements`**: grouped by satisfying element; a group "No part assigned" holds unsatisfied requirements.

| Column | Source |
|---|---|
| Assigned to | `requirement_table` `satisfied_by` (shown by part path when the satisfier is the definition of a part in the tree) |
| Requirement | `name` |
| Statement | `doc` |
| Limit | `limits` |
| Verified by | `verified_by` names, or "not verified" |
| Verification method | same rule as `se.trace`; "not stated" when the model names none |

Do not show the `status` field: in `requirement_table` "satisfied" means satisfied **and** verified, which a reader will misread.
A line under the table names tree parts that have no requirement. Empty state: "The model has no requirements."

**`me.equations`**

| Column | Source |
|---|---|
| Name | `views.parametrics` row `name` |
| Kind (constraint or calculation) | row `kind` |
| Equation | the expression line from row `body` (`views.snippet`), verbatim; a calculation's `return` line is shown as `name = expression` |
| Inputs, output | row `params` with `dir` |
| Used in | usages typed by the definition (`typed_by`) |
| Bound to design attributes | `parametrics()["binds"]`; each unbound input listed as "not bound" |

Limit checks (new helper `limit_checks(index)`), one row per requirement limit:

| Column | Rule |
|---|---|
| Requirement, limit | `requirement_table` `limits` |
| Constrained attribute | read the requirement's constraint text (`views.snippet` of its child of kind `constraint`) for `<subject>.<attr> <op> <limit>`; resolve `<attr>` on the subject's definition; else "no constraint names a design attribute" |
| Design value | the attribute's `value`, or "none" |
| Check | "meets" or "does not meet" only when both sides are plain numbers and the operator is `<`, `<=`, `>`, `>=` or `==`; otherwise "not computable" with the reason |

Constants inside equations are shown verbatim and never interpreted (for example `3900` is not called a specific heat).
Empty states: "The model has no constraints or calculations." and "No requirement states a limit value."

**`me.modes`**: one table From, Trigger, To from relations kind `initial` and `transition` (`views_text.behavior_view` logic).
Line under it: "No state or action is assigned to a part" when there is no `performs`, `exhibits` or `allocate` relation.
Empty state: "The model defines no operating modes."

### 4.2 Project manager

Sections: `pm.scope`, `pm.scorecard`, `pm.readiness`, `pm.gaps`, `pm.dependencies`.
Leave out (design judgment): equations and values, port attribute detail, state-machine detail, package organization.
**Counts only.** No dates, costs, percentages of completion, probabilities, likelihood, consequence or status colors anywhere in a PM report.
Colors need project thresholds the model lacks (S01 6.7.1.2, E5.2); trends need two versions (E0 finding 4). Counts are written "3 of 4".

| id | Title | Purpose | Evidence |
|---|---|---|---|
| `pm.scope` | Scope at a glance | Counts of what the model contains, with the note "This is the model's structure, not a work breakdown structure." | S03 App H 1.3, 2.2; S06 p.17 (E5.2 row 1) |
| `pm.scorecard` | Requirements scorecard | Which requirements have a design element and a verification case; snapshot only | S01 6.7.1.2; S03 App H; S04 p.169 (E5.2 rows 3 to 6) |
| `pm.readiness` | Review readiness checks | Allocated-baseline tests a review asks about, as counts | S07 3.4 pp.67-71 (E5.2 row 11); S02 Table G-6 |
| `pm.gaps` | Model gaps, ranked | The shared gap list with its stated ranking rule; not risks | S08 2.3.4 (E5.2 rows 9, 10; E7 "rename model gaps") |
| `pm.dependencies` | Which parts depend on which | Top-level parts and what each receives from and gives to the others | S03 App H interface trends, weak (E7: "keep as a derived view") |

| Section | Content and source | Empty state |
|---|---|---|
| `pm.scope` | Table Item, Count, Names (names only when 6 or fewer): top-level parts; all parts in the tree (`part_tree`); requirements (`requirement_table` rows); interfaces (relations `connect` plus `flow`); verification cases (kinds `verification def`, `verification`); use cases; operating modes (states). Line: "Counts as of this model file. Trends need a second model version." | "The model contains no parts or requirements." |
| `pm.scorecard` | Table Requirement, Statement, Design element assigned (yes, with names), Verification case (yes, with names). Totals row: both, design element only, verification only, neither. Source: `requirement_table` `satisfied_by`, `verified_by`. | "The model has no requirements." |
| `pm.readiness` | Table Check, Count, Complete (yes or no). Rows: requirements with a design element; requirements with a verification case; ports connected (ports on part definitions, as in `rule_checks`); ports typed by a port definition; design attributes with a value (TBD proxy, S02 Table G-6 criterion 13); behavior linked to parts. Source: new helper `quality_checks(index)`, shared with `se.quality`. | Rows with a zero denominator show "not applicable". |
| `pm.gaps` | Table Rank, Gap, Elements (names), Gap type, Why this kind of gap matters (static, 2.4). Ranking rule printed under the table. "Why it matters here" is not a column: a table holds parser content only, so each model `gap_notes` entry (top 3 only) is a separate model-written line under the table, labeled with its G number. Source: new helper `gap_list(index)` filtered to PM types. | "The parser found no model gaps of the listed kinds." |
| `pm.dependencies` | Table Part, Receives from, Gives to (part names, and what crosses in plain words: the item name or port definition name). Source: `interfaces(index, soi)` rolled up to top-level parts. | "No connections or flows between parts are modeled." |

### 4.3 Systems engineer

Sections: `se.trace`, `se.interfaces`, `se.behavior`, `se.consistency`, `se.quality`, `se.packages`.
Leave out (design judgment): plain-language restatement of what the tables show. The SE owns the model, so little else is left out (E3.3).

| id | Title | Purpose | Evidence |
|---|---|---|---|
| `se.trace` | Traceability matrix | Every requirement with its links, orphan flags and a verification method column | S01 Table D-1; S07 p.111; S10 grid view (E3.2 rows 1 to 4; E7 "add verification method column") |
| `se.interfaces` | Interface inventory and port checks | Every port with type, payload, connection and checks | S06 Table 29; S01 App L (E3.2 rows 5 to 7) |
| `se.behavior` | Behavior | States, transitions, triggers, reachability, activities, use cases and their links | S10 state transition and action flow views (E3.2 row 12) |
| `se.consistency` | Cross-view consistency findings | Disagreements between requirements, structure, behavior and parametrics | S12 clause 6.9; S06 Tables 19, 22; S02 Table G-6 criteria 2, 3 (E3.2 rows 8, 9, 14) |
| `se.quality` | Model-quality checklist | Pass or fail against model-completeness questions | S06 Tables 19, 22, 29; S02 Table G-6 criterion 13; S28 as precedent only (E0 finding 6; E7) |
| `se.packages` | Package organization | Short tree with member counts and imports | S10 browser view (E7 "keep short") |

| Section | Content and source | Empty state |
|---|---|---|
| `se.trace` | Columns: Requirement (id), Defined by, Statement, Limits, Subject, Satisfied by, Verified by, Verification method, Orphan flags ("no design element", "no verification"). Source: `requirement_table`. **Verification method** is filled only when the verifying element's source text (`views.snippet`) carries the SysML v2 verification-method metadata with one of `inspect`, `analyze`, `demo`, `test`; otherwise "not stated". The method is the library enum `VerificationMethodKind` (package `VerificationCases`), written `@VerificationMethod { kind = VerificationMethodKind::test; }`; the name was taken from the OMG issue tracker (SYSML2-483, SYSML2-554), not from the library file. The parser drops metadata, so the report reads the snippet with comments removed, and the word "test" in a doc comment is not a method. Note under the table: the parser records requirement containment only (no `derive` or `refine` kind yet). | "The model has no requirements." |
| `se.interfaces` | Columns: Port (owner.port), Port definition (`~` when conjugated), Carries (attributes, direction, value), Connected to, Checks (connected, typed, units). Plus one row per part-to-part flow without ports. Source: elements kind `port`; relations `connect`, `flow`, `typed_by`; `rule_checks`. | "The model has no ports." |
| `se.behavior` | Three tables. State machines: State, Incoming (from, trigger), Outgoing (to, trigger), Reachable, Terminal (relations `initial`, `transition`; `rule_checks` state items). Activities: action chain per action definition (relations `succession`). Use cases: Use case, Subject, Actors, Linked behavior (relations `includes`, `performs`). Line: counts of `performs`, `exhibits`, `allocate` relations. | "The model has no behavior." |
| `se.consistency` | Table Finding, Elements, Rule. Parser rules: requirement with no design element; requirement text names a part (whole-word match on part usage names) that does not satisfy it; behavior not linked to structure; use case linked to no action or state; constraint or calc inputs not bound; requirement limit named in no constraint. Then synthesis `cross_checks`, tagged `synthesis`, dropped when their ids duplicate a parser finding. | "No cross-view inconsistencies found by the parser rules." |
| `se.quality` | Table #, Question, Model count, Result (pass, fail, info), Source. Rows as in the worked SE outline (8.3). Source: `quality_checks(index)`, `index.warnings`. | Never empty. |
| `se.packages` | Table Package, Members, Kinds of members; then imports, marked "(library)" when unresolved. Source: `views.package_tree`, `views_text.overview`. | "The model has no packages." |

## 5. The one model call per role

### 5.1 Rule

- Input: `prompting.messages(index, task)` (shared prefix, so the server's prefix cache is reused). The task holds the persona body, the
  reader baseline, this role's rendered parser sections as compact text with element ids, the gap list with `G` numbers, the validated
  context as `synthesizer.explain` passes it (validated pillar summaries and findings, and the synthesis overview, story and
  `cross_checks` when the synthesis validated), and the schema below. First task line: `TASK: report`. Element ids are shown without
  the single root package that holds the model.
- The narrative may only refer to facts present in those rendered sections, and may not state numbers that are not in them.
- The output goes through, in order: `extract_json`; length enforcement (cut at the last whole sentence inside the limit; log in
  `checks.truncated_fields`); `validate.ground_ids`; a **table-scope check** (every cited id must appear in this report's rendered sections;
  others go to `checks.out_of_scope_ids` and are removed from `ids`); the PM rule filter (5.3); then `claims.check_claims` on all model text
  concatenated (one validator call). The synthesis paragraph is checked once per model with the same function (one more validator call,
  cached for the other roles).
- A failed or malformed reply never breaks the report: the tables are returned, the error is recorded as `checks.narrative_error`, and
  the empty-state texts below are shown. A text longer than its limit with no whole sentence inside it is cut at the last word and
  ends with an ellipsis.
- Mock (`mock.py`): a canned reply for `TASK: report` that fills every field with valid ids.
- Cache: the LLM cache keys on the full request, so a persona or spec change costs fresh calls.

### 5.2 Output schema

```json
{
  "type": "object",
  "required": ["bottom_line", "section_notes", "gap_notes", "questions"],
  "properties": {
    "bottom_line": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 420, "description": "at most 3 sentences, 60 words"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 6}}},
    "section_notes": {"type": "array", "maxItems": 6, "items": {"type": "object", "required": ["section", "text", "ids"],
      "properties": {"section": {"type": "string", "description": "a role section id from report_sections"},
                     "text": {"type": "string", "maxLength": 200, "description": "1 sentence, 30 words: what this section means for the reader"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "gap_notes": {"type": "array", "maxItems": 3, "items": {"type": "object", "required": ["ref", "text", "ids"],
      "properties": {"ref": {"type": "string", "pattern": "^G[0-9]+$"},
                     "text": {"type": "string", "maxLength": 200, "description": "1 sentence, 30 words: why this gap matters to this reader"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "questions": {"type": "array", "minItems": 2, "maxItems": 4, "items": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 170, "description": "one question, 25 words"},
                     "ref": {"type": "string", "description": "G number or empty"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}}
  }
}
```

The keys `section` and `ref` are not in `validate.ID_KEYS`, so `ground_ids` touches only `ids`. The whole reply stays near 300 words, which
keeps the claim count inside `claims.MAX_CLAIMS` (15). If the checker returns 15 claims, the header adds "first 15 claims checked".

| Report field filled | From |
|---|---|
| `bottom_line` section | `bottom_line` |
| One sentence under each role section | `section_notes` (a missing note shows nothing) |
| `pm.gaps`: a labeled line under the table per note; for ME and SE, a sentence under the matching next action | `gap_notes` |
| Questions in `next` | `questions` |

Empty states: a missing or rejected `bottom_line` shows "Summary unavailable; the tables below are complete." Fewer than two questions
after filtering show "No questions generated." The tables never wait for or depend on the model call.

### 5.3 PM rule filter

A PM model field is removed (not edited, and not flagged in place) when it contains: a year or date (`\b(19|20)\d{2}\b` unless that number occurs in the model
file, month names, `Q[1-4]`), a currency symbol or code (`$`, `€`, `£`, `USD`, `EUR`), a percentage (`%`, `percent`), or a probability word
(`likely`, `likelihood`, `probability`, `chance`, `risk of`). Nothing is shown in its place (the empty-state texts of 5.2 apply when the bottom line or the questions go) and
`checks.pm_rule_removed` keeps the text, the field and the reason. For every role, numbers in the narrative also go through `validator.numeric_hints`; flags are
shown next to the claim in the appendix.

## 6. Provenance

### 6.1 Tags

| Tag | Meaning | Counts toward |
|---|---|---|
| `parser` | Table row, count or check built from `ModelIndex` with no model call | parser share |
| `model` | Written by this report's narrative call; carries `ids`; fact-checked | parser-share denominator and fact score |
| `synthesis` | Taken from the validated synthesis (system-brief paragraph, `cross_checks`); carries `ids`; the paragraph is claim-checked once per model, the `cross_checks` are not | parser-share denominator |
| `static` | Fixed text from this spec: headings, empty states, glossary, "why this kind of gap matters", caveat lines | nothing |

### 6.2 Statements and metrics

- A statement is one table row, one count line, or one sentence of `model` or `synthesis` text.
- Parser share = `parser` statements / (`parser` + `model` + `synthesis` statements). Shown in the header and logged for RQ1.
- Each fact-check claim is mapped to the `model` block whose `ids` include all of the claim's ids; a claim with no ids, or with ids no block holds, goes to the block whose words overlap it by at least 60 percent. Claims that match no block are listed in
  `checks.unmapped_claims`. No change to `claims.py` is needed.
- Role-specificity (RQ1): Jaccard overlap of the sets of element ids cited anywhere in two reports on the same model.

### 6.3 Display

- GUI and Markdown: model text is set in italics with the label *written by the model*; synthesis text with *from the model summary*.
- Element ids are not shown in the body. The `provenance` appendix lists each model and synthesis block: section, text, ids, claim verdicts.

## 7. Report object and export

### 7.1 Helpers the implementer adds (pure parser functions in `report.py`)

| Helper | Returns | Built from |
|---|---|---|
| `part_tree(index, soi)` | nested parts with path, definition, attributes, ports, doc | `views.ibd` walk, `typed_by` |
| `interfaces(index, soi)` | connect and flow list with ends, payload and top-level part pair | relations `connect`, `flow`; port definition attributes |
| `limit_checks(index)` | rows of the 4.1 limit checks | `requirement_table`, `views.snippet` |
| `quality_checks(index)` | `{"rows": se.quality rows, "readiness": pm.readiness rows, "counts": raw counts}` | parser counts |
| `gap_list(index)` | ranked `G` list with type, ids, template | 2.4 |
| `not_in_model(index, role)` | checklist rows of 2.3 | element names and types |
| `glossary(rendered_text)` | dictionary entries whose term occurs | 2.5 |

### 7.2 `POST /api/report`

Request: `{"key": "<analysis key>", "role": "mechanical|pm|se"}`. Errors: 404 when the analysis is missing, 400 for an unknown role. A failed model call is not an error: the tables are returned and `checks.narrative_error` or `trust.fact_check.error` says what failed. The response is the JSON below plus one extra field, `markdown`: the string `to_markdown(report)` returns (7.3), so the GUI and `run_sysml.py report` share one renderer. Response:

```json
{
  "type": "object",
  "required": ["spec_version", "role", "header", "sections", "glossary", "provenance", "checks", "usage"],
  "properties": {
    "spec_version": {"const": "1"},
    "role": {"enum": ["mechanical", "pm", "se"]},
    "header": {"type": "object", "required": ["model_name", "source_sha256", "analysis_key", "analysis_date", "report_date",
                                              "audience", "reader_baseline", "trust"],
      "properties": {
        "model_name": {"type": "string"}, "source_sha256": {"type": "string"}, "analysis_key": {"type": "string"},
        "analysis_date": {"type": "string"}, "report_date": {"type": "string"},
        "audience": {"type": "string"}, "reader_baseline": {"type": "string"},
        "trust": {"type": "object", "properties": {
          "pillars_validated": {"type": "array", "items": {"type": "string"}},
          "pillars_failed": {"type": "array", "items": {"type": "string"}},
          "synthesis_validated": {"type": "boolean"},
          "synthesis_check": {"type": "object", "description": "fact check of the system-brief paragraph: counts, fact_score, error, checked"},
          "fact_check": {"type": "object", "properties": {"counts": {"type": "object"}, "fact_score": {"type": ["number", "null"]},
                                                          "error": {"type": "string"}, "claims_capped": {"type": "boolean"}}},
          "parser_warnings": {"type": "integer"},
          "statements": {"type": "object", "properties": {"parser": {"type": "integer"}, "model": {"type": "integer"},
                                                          "synthesis": {"type": "integer"}, "parser_share": {"type": "number"}}}}}}},
    "sections": {"type": "array", "items": {"type": "object", "required": ["id", "title", "blocks"],
      "properties": {"id": {"type": "string"}, "title": {"type": "string"}, "purpose": {"type": "string"},
                     "blocks": {"type": "array", "items": {"$ref": "#/$defs/block"}}}}},
    "glossary": {"type": "array", "items": {"type": "object", "properties": {"term": {"type": "string"}, "definition": {"type": "string"}}}},
    "provenance": {"type": "array", "items": {"type": "object", "properties": {
      "section": {"type": "string"}, "prov": {"enum": ["model", "synthesis"]}, "text": {"type": "string"},
      "ids": {"type": "array", "items": {"type": "string"}},
      "claims": {"type": "array", "items": {"type": "object"}}}}},
    "checks": {"type": "object", "properties": {
      "ungrounded_ids": {"type": "array"}, "out_of_scope_ids": {"type": "array"}, "pm_rule_removed": {"type": "array"},
      "numeric_flags": {"type": "array"}, "truncated_fields": {"type": "array"}, "unmapped_claims": {"type": "array"},
      "narrative_error": {"type": "string", "description": "present only when the narrative call failed"},
      "unknown_sections": {"type": "array", "description": "persona section ids the report has no builder for"}}},
    "usage": {"type": "object", "properties": {"model_calls": {"type": "integer", "description": "fresh model calls this report made"}, "cached": {"type": "boolean", "description": "true when every call came from the cache"}}},
    "markdown": {"type": "string", "description": "added by the endpoint, not by build_report"}
  },
  "$defs": {"block": {"oneOf": [
    {"type": "object", "required": ["type", "text", "prov"], "properties": {"type": {"const": "text"}, "text": {"type": "string"},
      "prov": {"enum": ["parser", "model", "synthesis", "static"]}, "ids": {"type": "array"}, "source": {"type": "string"}}},
    {"type": "object", "required": ["type", "columns", "rows", "prov"], "properties": {"type": {"const": "table"},
      "caption": {"type": "string"}, "columns": {"type": "array", "items": {"type": "string"}},
      "rows": {"type": "array", "items": {"type": "object", "properties": {"cells": {"type": "array", "items": {"type": "string"}},
                                                                          "ids": {"type": "array"}}}},
      "prov": {"const": "parser"}, "source": {"type": "string", "description": "helper or views function name"}}},
    {"type": "object", "required": ["type", "text", "prov"], "properties": {"type": {"const": "empty"}, "text": {"type": "string"},
      "prov": {"const": "static"}}}]}}
}
```

`checks.pm_rule_removed` entries are `{field, reason, text}`. `sections` holds, in order: `bottom_line`, `system_brief`, the role sections in `report_sections` order, `not_in_model`, `next`.
`header` and `glossary` are separate fields because their layout is fixed.

### 7.3 Markdown export layout

```
# Final Report: <model_name> for the <audience>
<model_name> · source <sha12> · analysis <analysis_key> of <analysis_date> · report <report_date>
Reader: <reader_baseline>
Trust: <n> of 4 pillars validated (<names>) · synthesis validated <yes|no> · fact check <N> of <M> claims supported · parser warnings <W> · <P> of <T> statements built from the model file
Tables and counts come straight from the model file. Text marked *written by the model* was checked claim by claim.

## Bottom line
*<text>* (written by the model)

## The system in brief
<fact strip as a two-column table>
*<synthesis paragraph>* (from the model summary)

## <role section title>            one per role section, in report_sections order
<table or tables>
*<section note>* (written by the model)

## Not in the model
<checklist table>

## Next actions and questions for <the systems engineer | the model author>
1. <action>
   *<gap note, if any>* (written by the model)
- *<question>* (written by the model)

## Terms used in this report
**<term>**: <definition>

## About this report
| Section | Text | Elements | Fact check |
```

Print uses the same order with a print stylesheet (WP5); table rows do not split across pages.

## 8. Worked example: `examples/milk_frother.sysml`

Facts below come from `parse_sysml` and `views.build_views`, run offline on 2026-11-15 with no model call. Source SHA-256 begins
`a4758a452d98`. Parser: 91 elements, 73 relations, 0 warnings, 0 unresolved references. The analysis key, dates and fact-check numbers
depend on the run and are shown as `<...>`. Model-written text is marked **SAMPLE**; it is invented for illustration, not real output.

### 8.1 Mechanical engineer report (full)

> **Final Report: milk_frother.sysml for the Mechanical Engineer**
> milk_frother.sysml · source a4758a452d98 · analysis `<key>` · report `<date>`
> Reader: competent in their own discipline, basic modeling literacy; SysML terms are explained once.
> Trust: 4 of 4 pillars validated · synthesis validated yes · fact check `<N>` of `<M>` claims supported · parser warnings 0 · `<P>` of `<T>` statements built from the model file

**Bottom line**
*SAMPLE: The model describes a countertop frother made of a base, a jug, a whisk and a lid, with heat and torque passing from the base and
milk passing from the jug to the whisk. The only physical value it gives your parts is a jug capacity of 0.3, with no unit. Start with the
lid: it is the only part assigned the 45 surface-temperature limit, and nothing verifies it.* (written by the model)
ids: `Structure::MilkFrother`, `Structure::Jug::capacity`, `Structure::Lid`, `Requirements::surfaceTemp`

**The system in brief**

| Item | From the model |
|---|---|
| System of interest | MilkFrother: "The system of interest." |
| Top-level parts | base, jug, whisk, lid |
| Operating steps (Froth) | fillJug, then selectMode, then heatAndSpin, then serve |
| Uses | MakeFrothedMilk (actor: user), CleanFrother (actor: user) |

`<synthesis.soi.purpose and synthesis.overview>` (from the model summary)

**Parts and their properties** (`me.parts`)

| Part | Defined by | Contains | Attributes | Ports | Description |
|---|---|---|---|---|---|
| MilkFrother (system) | MilkFrother | base, jug, whisk, lid | foamRatio (no value), cycleTime (no value), surfaceTemp (no value) | none | The system of interest. |
| base | PowerBase | controller | none | mainsIn, coilOut, driveOut | Mains-connected base with the controller and induction coil. |
| base.controller | Controller | none | targetTemp (no value) | none | Microcontroller that runs the frothing modes and the thermal cut-off. |
| jug | Jug | none | capacity = 0.3 | heatIn | Removable stainless steel jug that holds the milk. |
| whisk | MagneticWhisk | none | rpm (no value) | driveIn | Whisk driven through the jug wall by a magnetic coupling. |
| lid | Lid | none | none | none | Insulated lid that limits spills and heat loss. |

6 parts; 6 part attributes, 1 with a value; 0 typed with units (all `Real`).
Outside the system tree: User (actor in both use cases); frotherAnalysis (analysis context defined by MilkFrother, in Parametrics).

*SAMPLE: Only the jug has a stated value, so none of your parts can be sized from this model yet.* (written by the model)

**What crosses each boundary** (`me.interfaces`)

Interface matrix (row gives to column):

| from \ to | base | jug | whisk | lid |
|---|---|---|---|---|
| base | | heating: coilOut to heatIn (HeatPort) | driveOut to driveIn (TorquePort) | |
| jug | | | Milk (flow) | |
| whisk | | | | |
| lid | | | | |

| From | To | Name | Kind | What crosses | Port definition |
|---|---|---|---|---|---|
| base.coilOut | jug.heatIn (conjugated) | heating | connection | heatFlow, out of base, no value | HeatPort |
| base.driveOut | whisk.driveIn (conjugated) | (unnamed) | connection | torque, out of base, no value | TorquePort |
| jug | whisk | (unnamed) | flow | Milk: volume, temperature, no values | none (part to part) |

Open ports:

| Port | Port definition | Would carry |
|---|---|---|
| base.mainsIn | PowerPort | voltage, into base, no value |

**Requirements on each part** (`me.requirements`)

| Assigned to | Requirement | Statement | Limit | Verified by | Verification method |
|---|---|---|---|---|---|
| MilkFrother (whole system) | frothQuality | Milk shall be frothed to at least double its volume. | minVolumeRatio = 2.0 | FrothTest | not stated |
| MilkFrother (whole system) | cycleTime | A full frothing cycle shall complete within 120 s. | maxCycleTime = 120.0 | not verified | not stated |
| lid | surfaceTemp | Outer surface temperature shall stay below 45 C for safe handling. | maxSurfaceTemp = 45.0 | not verified | not stated |
| No part assigned | cleanability | The jug and whisk shall be removable for washing. | none | not verified | not stated |

No requirement is assigned directly to base, base.controller, jug or whisk.

**Equations and limit checks** (`me.equations`)

| Name | Kind | Equation | Inputs | Output | Used in | Bound to design attributes |
|---|---|---|---|---|---|---|
| HeatingEnergy | constraint | `power * time == mass * 3900 * deltaT` | power, time, mass, deltaT | none | frotherAnalysis.heatBalance | no input is bound |
| FoamRatio | calculation | `ratio = 1 + 0.0004 * rpm * time / 60` | rpm, time | ratio | frotherAnalysis.foam | ratio to MilkFrother.foamRatio; rpm and time not bound |

| Requirement | Limit | Constrained attribute | Design value | Check |
|---|---|---|---|---|
| frothQuality | minVolumeRatio = 2.0 | MilkFrother.foamRatio (from `frother.foamRatio >= minVolumeRatio`) | none | not computable: foamRatio has no value |
| cycleTime | maxCycleTime = 120.0 | no constraint names a design attribute | none | not computable |
| surfaceTemp | maxSurfaceTemp = 45.0 | no constraint names a design attribute | none | not computable |

**Operating modes** (`me.modes`)

| From | Trigger | To |
|---|---|---|
| (start) | none | off |
| off | StartPressed | heating |
| heating | TempReached | frothing |
| heating | OverTemp | off |
| frothing | CycleDone | cooldown |
| cooldown | none | off |

No state or action is assigned to a part.

**Not in the model** (ME checklist; the "why" and evidence columns from 2.3 are omitted here for width)

| Item | Found in the model | Matched elements |
|---|---|---|
| Mass properties | partial: `mass` is an input of HeatingEnergy only; no part has a mass attribute | HeatingEnergy::mass |
| Coordinate systems | not found | |
| Units | not found: 0 of 21 attributes are typed by a quantity type | |
| Tolerances | not found | |
| Dimensions | not found | |
| Materials | not found as an attribute | |
| Structural and mechanical loads | partial: torque on TorquePort, no value | TorquePort::torque |
| Thermal and environments | partial: no values; no environment defined | HeatPort::heatFlow, Controller::targetTemp, Milk::temperature, MilkFrother::surfaceTemp |
| Electrical power | partial: voltage on PowerPort (base.mainsIn, never connected), no value; `power` input of HeatingEnergy | PowerPort::voltage, HeatingEnergy::power |
| Interface responsibilities | not in the model | |
| Analyses expected at review | not in the model; the model has HeatingEnergy and FoamRatio | |
| Margins and allowances | not found | |
| Verification results | not in the model | |

**Next actions and questions for the systems engineer** (`next`)

1. Ask the systems engineer to add a satisfy link from a part to cleanability, or record why none applies. (G1)
2. Ask the systems engineer to add a verification case for cycleTime and name its method. (G2)
3. Ask the systems engineer to add a verification case for surfaceTemp and name its method. (G3)
   *SAMPLE: surfaceTemp is the only limit assigned to the lid, so without a check nothing shows the lid meets it.* (written by the model)
4. Ask the systems engineer to connect base.mainsIn or state what it connects to outside the system. (G4)
5. Ask the systems engineer to bind power, time, mass, deltaT of heatBalance to design attributes. (G5)

- *SAMPLE: Which parts should satisfy cleanability, given that its statement names the jug and the whisk?* (written by the model)
- *SAMPLE: What unit and reference condition does the jug capacity of 0.3 use?* (written by the model)
- *SAMPLE: Besides the lid, which parts must keep the outer surface below the 45 limit, and how will that be tested?* (written by the model)

**Terms used in this report**: part definition and part; attribute; port; port definition; conjugated port; connection and interface;
flow; item; requirement; satisfy; verification case; constraint; calculation; bind; state, transition and trigger; action; use case.
Definitions from 2.5.

**About this report**: one row per SAMPLE block above with its section, ids and claim verdicts.

### 8.2 Project manager report (outline)

Same header, bottom line, system brief and glossary pattern as 8.1. One filled table per section.

`pm.scope` Scope at a glance. "This is the model's structure, not a work breakdown structure."

| Item | Count | Names |
|---|---|---|
| Top-level parts | 4 | base, jug, whisk, lid |
| All parts in the system tree | 6 | adds MilkFrother and base.controller |
| Requirements | 4 | frothQuality, cycleTime, surfaceTemp, cleanability |
| Interfaces | 3 | 2 connections, 1 flow |
| Verification cases | 1 | FrothTest |
| Use cases | 2 | MakeFrothedMilk, CleanFrother |
| Operating modes | 4 | off, heating, frothing, cooldown |

Counts as of this model file. Trends need a second model version.

`pm.scorecard` Requirements scorecard.

| Requirement | Design element assigned | Verification case |
|---|---|---|
| frothQuality | yes (MilkFrother) | yes (FrothTest) |
| cycleTime | yes (MilkFrother) | no |
| surfaceTemp | yes (Lid) | no |
| cleanability | no | no |
| **Totals** | both 1 · design element only 2 · verification only 0 · neither 1 | |

`pm.readiness` Review readiness checks.

| Check | Count | Complete |
|---|---|---|
| Requirements with a design element | 3 of 4 | no |
| Requirements with a verification case | 1 of 4 | no |
| Ports connected | 4 of 5 | no |
| Ports typed by a port definition | 5 of 5 | yes |
| Design attributes with a value | 1 of 11 | no |
| Behavior linked to parts | 0 links | no |

`pm.gaps` Model gaps, ranked (ranking rule printed under the table, 2.4). G9 (no units) is a type-7 gap and is not shown to the PM.

| Rank | Gap | Elements | Gap type |
|---|---|---|---|
| G1 | cleanability has no design element | cleanability | requirement not satisfied |
| G2 | cycleTime has no verification case | cycleTime | requirement not verified |
| G3 | surfaceTemp has no verification case | surfaceTemp | requirement not verified |
| G4 | base.mainsIn is never connected | base.mainsIn | port never connected |
| G5 | inputs power, time, mass, deltaT of heatBalance are not bound to design attributes | heatBalance | analysis input not bound |
| G6 | inputs rpm, time of foam are not bound to design attributes | foam | analysis input not bound |
| G7 | no action or state is assigned to a part | Froth, FrotherStates | behavior not linked to structure |
| G8 | 10 of 11 design attributes have no value | PowerPort.voltage, TorquePort.torque, HeatPort.heatFlow, Milk.volume, Milk.temperature (and 5 more) | attributes without values |

`pm.dependencies` Which parts depend on which.

| Part | Receives from | Gives to |
|---|---|---|
| base | nothing in the model (mainsIn is open) | jug (HeatPort), whisk (TorquePort) |
| jug | base (HeatPort) | whisk (Milk) |
| whisk | base (TorquePort), jug (Milk) | nothing in the model |
| lid | nothing in the model | nothing in the model |

`not_in_model` (PM checklist): schedule and milestones, cost and staffing, risk likelihood and consequence, owners, work breakdown
structure, ICD approval status: "not in the model". Trends: "needs a second model version". Mass: partial (only an analysis input).
Margins: not found. TBD proxy: 10 of 11 design attributes have no value.

### 8.3 Systems engineer report (outline)

`se.trace` Traceability matrix.

| Requirement | Defined by | Limits | Subject | Satisfied by | Verified by | Verification method | Orphan flags |
|---|---|---|---|---|---|---|---|
| Requirements::frothQuality | FrothQualityReq | minVolumeRatio = 2.0 | MilkFrother | Structure::MilkFrother | Traceability::FrothTest | not stated | none |
| Requirements::cycleTime | CycleTimeReq | maxCycleTime = 120.0 | MilkFrother | Structure::MilkFrother | none | not stated | no verification |
| Requirements::surfaceTemp | SurfaceTempReq | maxSurfaceTemp = 45.0 | MilkFrother | Structure::Lid | none | not stated | no verification |
| Requirements::cleanability | CleanabilityReq | none | MilkFrother | none | none | not stated | no design element, no verification |

Note: parent and child requirement links are not parsed (containment only); none found.

`se.interfaces` Interface inventory and port checks.

| Port | Port definition | Carries | Connected to | Checks |
|---|---|---|---|---|
| PowerBase::mainsIn | PowerPort | voltage (in) | none | not connected; typed; no units |
| PowerBase::coilOut | HeatPort | heatFlow (out) | Jug::heatIn via heating | connected; typed; no units |
| PowerBase::driveOut | TorquePort | torque (out) | MagneticWhisk::driveIn | connected; typed; no units |
| Jug::heatIn | ~HeatPort | heatFlow (conjugated) | PowerBase::coilOut | connected; typed; no units |
| MagneticWhisk::driveIn | ~TorquePort | torque (conjugated) | PowerBase::driveOut | connected; typed; no units |
| flow jug to whisk | item Milk | volume, temperature | not via ports | typed by item; no units |

`se.behavior` Behavior (state machine table shown; the activity and use case tables follow the same pattern).

| State | Incoming | Outgoing | Reachable | Terminal |
|---|---|---|---|---|
| off | initial; heating on OverTemp; cooldown (no trigger) | heating on StartPressed | yes | no |
| heating | off on StartPressed | frothing on TempReached; off on OverTemp | yes | no |
| frothing | heating on TempReached | cooldown on CycleDone | yes | no |
| cooldown | frothing on CycleDone | off (no trigger) | yes | no |

Links between behavior and structure: 0 perform, 0 exhibit, 0 allocate. Use cases MakeFrothedMilk and CleanFrother link to no action or state.

`se.consistency` Cross-view consistency findings.

| Finding | Elements | Rule |
|---|---|---|
| Requirement has no design element | cleanability | requirement not satisfied |
| Requirement text names parts that do not satisfy it ("jug", "whisk") | cleanability, MilkFrother::jug, MilkFrother::whisk | text mention |
| Behavior is not linked to structure | Froth, FrotherStates | no perform, exhibit or allocate |
| Use cases link to no action or state | MakeFrothedMilk, CleanFrother | no include or perform |
| Constraint inputs not bound | frotherAnalysis::heatBalance (power, time, mass, deltaT) | analysis input not bound |
| Calculation inputs not bound | frotherAnalysis::foam (rpm, time) | analysis input not bound |
| Requirement limits named in no constraint | maxCycleTime, maxSurfaceTemp | limit not constrained |

`se.quality` Model-quality checklist.

| # | Question | Model count | Result | Source |
|---|---|---|---|---|
| Q1 | Does each requirement have a parent or child requirement? | 0 of 4 (containment only is parsed) | fail | S06 Table 19 |
| Q2 | Is each requirement allocated to structure (satisfied)? | 3 of 4 | fail | S06 Table 19; S02 Table G-6 criterion 2 |
| Q3 | Is each requirement verified? | 1 of 4 | fail | S01 Table D-1 |
| Q4 | Does each part perform a function (action or state)? | 0 of 6 | fail | S06 Table 22 |
| Q5 | Are all ports connected? | 4 of 5 | fail | S06 Table 29 |
| Q6 | Are all ports and flows typed? | 5 of 5 ports, 1 of 1 flow | pass | S06 Table 29 |
| Q7 | Do interface quantities have units? | 0 of 3 port attributes | fail | S06 Table 29; S01 App L 3.1.4 |
| Q8 | Design attributes without a value (TBD proxy) | 10 of 11 | info | S02 Table G-6 criterion 13 |
| Q9 | Are all states reachable, with no dead ends? | 4 of 4 reachable, 0 terminal | pass | parser rule |
| Q10 | Are key elements documented? | 17 of 60 | info | design judgment |
| Q11 | Did the parser read every construct? | 0 warnings | pass | parser |

`se.packages` Package organization.

| Package | Members | Kinds |
|---|---|---|
| MilkFrotherModel | 5 | 5 packages |
| Requirements | 8 | 4 requirement definitions, 4 requirements |
| Structure | 10 | 3 port definitions, 1 item definition, 6 part definitions |
| Parametrics | 3 | 1 constraint definition, 1 calculation definition, 1 part |
| Behavior | 9 | 1 part definition, 2 use case definitions, 1 action definition, 1 state definition, 4 attribute definitions |
| Traceability | 1 | 1 verification definition |

Imports: ScalarValues (library), ISQ (library). ISQ is imported but no ISQ type is used.

## 9. What differs between the three reports on the same model

| Dimension | ME | PM | SE |
|---|---|---|---|
| Role sections, in order | parts, interfaces, requirements by part, equations and limit checks, modes | scope, scorecard, readiness, gaps, dependencies | traceability, interfaces, behavior, consistency, quality, packages |
| Shared sections | identical structure; `not_in_model` and `next` filtered by role | same | same |
| Unit of the tables | part | count | element id |
| Element kinds cited | parts, ports, attributes, requirements, constraints, calculations, states | requirements, top-level parts, verification cases, mostly as counts | every kind, including packages, use cases, actions and triggers |
| Values and equations | shown verbatim | never shown | shown as limits and in checks |
| Behavior | mode table only | none (one readiness count) | full |
| Gap types used | 1 to 4, 6, 7 | 1 to 6 | 1 to 7 |
| Not-in-model checklist | physical data (S01 App L, S05) | project data (S03, S08) | verification matrix columns, owners, units |
| Next-action wording | "Ask the systems engineer to ..." | "Ask the systems engineer to ..." | direct model edits |
| Narrative focus (persona) | what can and cannot be sized | coverage and readiness in counts | what to edit next |
| Measured by (RQ1) | Jaccard overlap of cited ids between reports; section list and order; first element kind cited; parser share; fact score | same | same |

## 10. Open questions for the researcher

Decision record: the researcher approved all nine recommendations below, and the sections above follow them.

| # | Question | Recommendation |
|---|---|---|
| 1 | The synthesis paragraph in "The system in brief" is model-written but not claim-checked in the report. Check it once per model (one extra validator call shared by all three roles)? | Yes for the pilot model. It is the only unchecked model text participants read. |
| 2 | PM narrative that breaks the counts-only rule is removed and logged, not shown with a flag. Accept removal? | Yes. A participant should never read an invented date or probability; the log keeps it for RQ1. |
| 3 | Should model-written text carry a visible label (*written by the model*) in the study, or only in the appendix? | Visible label. It supports trust calibration and matches how the tool works outside the study. |
| 4 | Keep one `section_notes` sentence per role section, or only the bottom line, gap notes and questions? | Keep them; they carry most of the role shaping RQ1 measures. Drop them first if the 15-claim cap is reached. |
| 5 | "Not in the model" uses keyword matching on attribute names and types. Accept, with matched ids shown and the wording "not found"? | Accept for the pilot; review the frother result by hand once. |
| 6 | Implement the limit check (reads `subject.attr op limit` in requirement constraints) now, or defer? | Now, in its minimal form; on the frother it already shows why no limit can be checked. |
| 7 | The PM report shows no behavior and the ME report shows modes only. Confirm these "leave out" choices for the pilot (design judgment)? | Confirm, and add one debrief question asking whether anything was missing. |
| 8 | The frother model names no verification method, so that column reads "not stated" in every row. Add method metadata to the study model? | No. The column then shows a real gap, and the Cameo model stays element-for-element equal. |
| 9 | (Added in review.) As specified, the report uses the parser plus one narrative call. The four pillar agents, the validator and the synthesizer reach the reader only through the system-brief paragraph and the `cross_checks`. RQ1 asks about an agentic system, so should the narrative call also read the validated pillar summaries and findings? | Yes. Add them to the narrative call's input, as `synthesizer.explain` already does. It costs input tokens only, no extra call, and the table-scope check still limits what the narrative may cite. |
