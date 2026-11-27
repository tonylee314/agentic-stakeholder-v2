# Final Report specification, version 3

Status: version 2 was approved by the researcher with three trims (section 13). Version 3 (2026-11-16) is built in the backend: model-written notes are off by default, the report has a title block, and it exports to Word. The UI part of version 3 (whitepaper-style sheet, "Download Word" button) is in progress; see [STATUS.md](STATUS.md). On 2026-11-19 section 1 became a detailed executive summary and the package figure moved to a last body section, "Model organization" (section 15). On 2026-11-27, after pilot feedback, section 1 became two short paragraphs plus a Terms table, body sections open with a "Key points" box, and the mechanical and systems engineer reports set equations apart, numbered, with a "where" list (section 16).
Version 1 (tables per role, 2026-11-15) is replaced. Its parser helpers, notes post-processing chain and claim check stay, and run only when the notes switch is on (section 7).
Sample output: [report_samples/](report_samples/) (one report per role for the milk frother, rendered by the code on the mock backend).
Templates: [../sysml_agents/report_templates/](../sysml_agents/report_templates/). Sources for the structure: [ARTIFACT_EVIDENCE.md](ARTIFACT_EVIDENCE.md), last section.

## 1. What the report is

- A short, figure-led summary of one SysML v2 model for one reader: project manager (`pm`), mechanical engineer (`mechanical`) or systems engineer (`se`).
- Eight body sections: the six from the researcher's outline (the executive summary and five more), "Open points and next steps" and "Model organization", then a reference appendix of plain tables. Section 1 holds no figure; the package figure is in the last body section (section 6).
- Every sentence is template text filled with parser facts. By default no model writes any text. A switch (section 7) adds a few short, fact-checked notes.
- With a complete plain-names file a report needs 0 model calls and is identical on every run.
- Readers who want detail use the SysML Lens tabs; the report says what the model holds, in plain words with the technical name in brackets.
- One editable template per role sets section order, depth, wording and figures. Changing a template needs no code change.

## 2. Three layers

```
parser.py (unchanged) -> views.py and report.py helpers -> facts dictionary (report_facts.py), plain names (report_names.py)
                      -> Jinja2 template per role (report_templates/*.md.j2) -> marked Markdown -> blocks (report_render.py) -> report JSON
                      figures (report_figures.py) come from the same parser data
```

| Layer | File | Rule |
|---|---|---|
| Parser | `sysml_agents/parser.py` | Does not change. |
| Views and helpers | `sysml_agents/views.py`, the helpers in `sysml_agents/report.py` | `views.py` does not change. `report.py` keeps `part_tree`, `interfaces`, `limit_checks`, `quality_checks`, `gap_list`, `not_in_model` (its rows now also carry `key`, `valued`, `design_hit`, `analysis_hit`), the `Facts` class, `notes_prompt`, `_postprocess`, the claim mapping, `build_report` and `to_markdown`; the v1 section builders (`_b_*`, `SECTIONS`), the glossary and the v1 Markdown renderer are deleted. |
| Facts | `sysml_agents/report_facts.py` | One function `build_facts(index, final, role, labels, notes, trust) -> dict`. `labels` is `{ref: {label, source}}`. Plain data only (dicts, lists, strings, numbers, booleans, None). Every key in section 3 is always present, empty when the model has nothing. Two extra keys serve the code, not the templates: `entities` (every entity made, by id) and `figure_data` (the figure graphs). |
| Plain names | `sysml_agents/report_names.py` | Override file, one cached model call, rule labels, guard rails (section 4). |
| Rendering | `sysml_agents/report_render.py` | The sandboxed environment, the text helpers, the `tracker`, the parser of the marked Markdown (including the `front` marker: `parse_front`, `default_front`, `titlecase`), `TemplateError`. |
| Word export | `sysml_agents/report_docx.py` | Builds the .docx from the report JSON (section 10a). |
| Figures | `sysml_agents/report_figures.py` | The nine figure graphs and their alternative text (section 6). |
| Templates | `sysml_agents/report_templates/` | `_macros.j2`, `mechanical.md.j2`, `pm.md.j2`, `se.md.j2`, `README.md`, `names/<model file stem>.json`. |
| `PIPELINE_VERSION` | `sysml_agents/pipeline.py` | Does not change. The report is built from a saved analysis and is not part of the analysis key. |

## 3. The facts dictionary

### 3.1 Entities

Every element a template can name is an **entity**: a dict with at least these keys.

| Key | Type | Meaning | Example |
|---|---|---|---|
| `id` | str | Full parser id. Used for tracking and grounding, never printed. | `MilkFrotherModel::Behavior::OverTemp` |
| `ref` | str | Id without the single root package (the key of the names file). | `Behavior::OverTemp` |
| `name` | str | Technical name as written in the file. | `OverTemp` |
| `plain` | str | Plain label (section 4). | `overheating` |
| `doc` | str | The element's `doc` comment, or `""`. | `""` |
| `kind` | str | Parser kind. | `attribute def` |
| `kind_plain` | str | Kind in words, for the names table. | `trigger event` |

An entity used as a satisfier also has `is_system` (true for the system of interest). The entity also carries `source` (the label's source), `owner_name` and `ambiguous` (used for the names table). A connection entity's `id` is the interface element id when the connection is named (`Structure::MilkFrother::heating` exists as an element of kind `interface`), else `<source port id> -> <target port id>`, with the rule label "<from part> to <to part> connection" (that id is not a model element, so it never appears in a section's `ids` or in `labels`).

### 3.2 Keys

"Built from" names the existing function; anything else is a small addition in `report_facts.py`. Examples are the real milk frother values (parser run offline, source SHA-256 `a4758a452d98`, 91 elements, 73 relations, 0 warnings).

| Key | Type | Built from | Example (milk frother) |
|---|---|---|---|
| `role`, `audience` | str | request | `pm`, `project manager` |
| `model` | entity plus `file`, `sha12` | root package; file name; SHA-256 | `MilkFrotherModel`, "milk frother model", doc "System model of a countertop electric milk frother, the design challenge used in the frother_gabm fixation study." |
| `soi` | entity or None | `views.guess_soi` | `MilkFrother`, "milk frother", doc "The system of interest." |
| `packages` | list of entity plus `members` (int, direct members), `kinds_text` (str, number words to ten) | `views.package_tree` (the packages inside the single root package; a model whose root holds no package, such as the delivery drone, has none, so its package figure is unavailable), `report._kind_plural` | Requirements: 8 members, "four requirement definitions and four requirements" |
| `imports` | list of {`name`, `library`} | `views.package_tree()["imports"]` | ScalarValues, ISQ (both library) |
| `requirements` | list of requirement (next row) | `views.requirement_table`, `report._req_parts` | 4 |
| requirement | entity plus `defined_by` (entity or None), `subject` (entity: the subject's definition, or None), `limits` (list of entity plus `value`, `unit`), `satisfied_by` (entities with `is_system`), `verified_by` (entities), `has_design`, `verified` (bool), `method` (str, "not stated" or a `VerificationMethodKind` value), `mentions_unlinked` (part entities named as whole words in `doc` that are not linked to it; the v1 consistency rule) | as above, `report._verification_methods` | cleanability: no satisfier, no verifier, `mentions_unlinked` = jug, whisk |
| `verifications` | list of entity plus `verifies` (requirements), `method` | relations `verify` | FrothTest verifies frothQuality, method "not stated" |
| `parts` | list of part: entity plus `path`, `depth` (0 for the system of interest), `is_system`, `definition` (entity; the part's own entity when it has no definition), `contains` (parts), `attributes` (design attributes with `value`, `unit`), `ports` (ports on the part or its definition), `requirements` (requirements it satisfies) | `report.part_tree` | six in all: MilkFrother (depth 0), base, controller (inside base), jug, whisk and lid |
| `top_parts` | parts with depth 1 | `part_tree` | base, jug, whisk, lid |
| `attributes` | design attributes (owned by part, port and item definitions): entity plus `owner` (entity), `value` (str or None), `unit` (str or None: the bracketed unit when the model writes one, as in `10 [kg]`, with `value` then holding `10`; a quantity type alone gives no unit, because the model does not say which), `has_value` | `report._attr_groups` | 11; only `Jug::capacity` = "0.3", unit None |
| `ports` | list of port: entity plus `owner` (part entity in the tree, else its definition), `port_def` (entity), `conjugated`, `connected` (bool), `connected_to` (port entity with `owner`, or None), `carries` (attribute entities plus `direction` seen from this port, `value`) | elements kind `port`, `report._payload`, relations `connect` | 5 |
| `open_ports` | ports on part definitions with `connected` false | `views.rule_checks` "is never connected" | `PowerBase::mainsIn`, owner base, port_def PowerPort, carries voltage (in) |
| `connections` | list: entity (the interface element when the connection is named, else a connection entity) plus `named` (bool), `from_part`, `to_part`, `from_port`, `to_port` (entities), `port_def` (entity), `carries` (attribute entities plus `direction`, `value`) | `report.interfaces` | the heating interface (HeatPort) and an unnamed connection (TorquePort) |
| `flows` | list: {`id`, `item` (entity), `from_part`, `to_part`, `carries` (attribute entities)} | `report.interfaces` | Milk from jug to whisk, carrying volume and temperature |
| `use_cases` | list: entity plus `subject` (entity), `actors` (entities), `linked_behavior` (entities reached by `includes` or `performs`) | elements kind `use case def`, `use case`; relations `subject`, `actor` | MakeFrothedMilk (doc "The user prepares hot frothed milk for a drink."), CleanFrother (no doc); both link to no behavior |
| `actors` | list of actor definitions: entity plus `use_cases` | relations `actor`, resolved to the actor's type | User, in both use cases |
| `stakeholders` | list of entity | elements kind `stakeholder`, `concern`, `concern def` | empty |
| `state_machines` | list: entity plus `states` (entities), `initial` (state entity or None), `transitions` (list of transition) | `report._state_machines` | FrotherStates: off, heating, frothing, cooldown; initial off |
| `transitions` | list over all machines: {`from` (state entity or None), `to`, `trigger` (entity or None), `machine`, `is_initial`} in file order | relations `initial`, `transition` | 6: entry to off; off to heating on StartPressed; heating to frothing on TempReached; frothing to cooldown on CycleDone; cooldown to off with no trigger; heating to off on OverTemp |
| `modes` | list of state entities plus `machine` (entity) and `reachable` (bool) | `report._state_machines` | off, heating, frothing, cooldown, all reachable |
| `activities` | list: entity plus `steps` (action entities in succession order) | relations `succession` (as `report._activities`) | Froth: fillJug, selectMode, heatAndSpin, serve |
| `main_activity`, `steps` | the activity with most successions, and its steps | as above | Froth; 4 steps |
| `interactions` | list | always empty: the parser files `message` under kind `flow`, so a message cannot be told from a flow | empty |
| `behavior_links` | list of {`kind`, `from`, `to`} | `report._behavior_links` | empty |
| `equations` | list of constraint and calculation definitions: entity plus `kind` ("constraint" or "calculation"), `expression` (as written), `constants` (numbers in it), `latex` and `unicode` (the typeset forms from `math_forms`, both empty when the expression cannot be read), `symbols` (each `in` and `out` parameter: entity plus `symbol`, `role` "input" or "output", `unit`, `unit_source` "researcher", "model" or ""), `constants_explained` ([{`value`, `meaning`}] from the names file), `constants_unexplained` (numbers the names file does not explain), `inputs`, `output` (entity or None), `used_in` (uses, with `owner`), `bound` (list of {`param`, `attribute`, `equation`}), `unbound` (input entities no design value feeds), `is_bound` (bool) | `report._equation`, relations `bind` | HeatingEnergy (constraint, 4 inputs, none bound) and FoamRatio (calculation, 2 inputs, result bound to foamRatio) |
| `analysis_cases` | list of entity | elements kind `analysis def`, `analysis` | empty |
| `limit_checks` | list: {`requirement` (entity), `limit` (entity plus `value`), `attribute` (entity or None), `expression`, `design_value`, `computable` (bool), `result` ("meets", "does not meet" or None), `reason` (None, "no_value", "not_number", "limit_not_number", "no_attribute")} | `report.limit_checks` | 3 rows, none computable; frothQuality tied to foamRatio by `frother.foamRatio >= minVolumeRatio`, reason no_value |
| `gaps` | gaps for **this role** only: {`ref`, `rank` (1 to 7), `type` (v1 words), `entities`, `params` (rank 4, else empty), `count`, `total` (ranks 6, 7), `text_plain` (one sentence with plain names, built in Python as `plain (Technical)`), `why`} | `report.gap_list`, filtered by `roles` | pm: G1 to G8; mechanical: G1 to G6, G8, G9; se: G1 to G9 |
| `not_in_model` | rows for this role: {`item`, `short` (plain phrase), `status` (found, partial, not found, not in the model, needs a second model version), `status_plain` (words, with the matched elements by plain name), `detail`} | `report.not_in_model` | pm: 8 rows; "Schedule, milestones, dates" is "not in the model" |
| `quality` | rows {`n`, `question`, `short`, `count`, `result`} | `report.quality_checks()["rows"]` | Q2 "requirements linked to design", "3 of 4", fail |
| `counts` | dict of int (below) | `quality_checks()["counts"]` and list lengths | |
| `figures` | dict kind to {`available` (bool), `alt` (str)} | section 6 | `figures.steps.available` true |
| `notes` | {`lead` (str), `sections` (dict section id to str), `questions` (list of str)} | section 7; always empty when the notes switch is off, and on the first render or after a failure when it is on | |
| `trust` | {`pillars_validated` (list), `synthesis_validated`, `fact_check` {`supported`, `total`, `error`, plus `counts`, `fact_score`, `claims_capped`}, `parser_warnings`, `labels` {`override`, `model`, `rule`: the labels named in this report, by source}, `notes_present`, `note_count`} | `final`, `claims.check_claims` | parser_warnings 0 |
| `synthesis` | str | validated `synthesis.overview`, or `""` | not used by the default templates (question 3 in section 12) |

`counts` keys and milk frother values: `requirements` 4, `requirements_with_design` 3, `requirements_verified` 1, `requirement_hierarchy` 0, `top_parts` 4, `parts` 6, `connections` 2, `flows` 1, `ports` 5 (on part definitions), `ports_all` 5, `ports_connected` 4, `ports_typed` 5, `design_attributes` 11, `design_values` 1, `attributes` 21, `attributes_with_units` 0, `use_cases` 2, `actors` 1, `modes` 4, `modes_reachable` 4, `modes_terminal` 0, `transitions` 6, `steps` 4, `equations` 2, `equations_bound` 1, `limit_checks` 3, `limit_checks_computable` 0, `verifications` 1, `packages` 5, `behavior_links` 0, `key_elements` 60, `documented` 17.

`not_in_model` short phrases (static, in `report_facts.py`): mass properties, coordinate systems, units, tolerances, dimensions, materials, mechanical loads, thermal conditions, electrical power values, interface responsibilities, review analyses, margins, verification methods, verification results, requirement owners, schedule, costs, risk ratings, work breakdown structure, trends, interface approval status, allocation history. Appendix tables show `short` with a capital first letter, not the longer v1 `item` wording.
`quality` short phrases: requirement hierarchy, requirements linked to design, requirements verified, parts that carry behavior, ports connected, ports and flows typed, units on interface quantities, design values filled in, modes reachable, elements documented, parser read everything.

### 3.3 Text helpers (template globals and filters)

| Helper | Gives | Example |
|---|---|---|
| `num(n)` | number word to ten, digits above | `num(4)` "four", `num(11)` "11" |
| `count(n, word, plural=None)` | number word and noun; "no" for zero | `count(2, "equation")` "two equations"; `count(2, "library", "libraries")` |
| `words(n, singular, plural)` | the form that agrees with n | `words(1, "is", "are")` "is" |
| `of(k, n)` | counts in the project-manager style | `of(3, 4)` "3 of 4" |
| `join_and(items, conj="and")` | "a, b and c" (or "a, b or c") | |
| filter `cap` | first letter upper case, rest untouched | "foam ratio formula" to "Foam ratio formula" |
| filter `sentence` | adds a final period when missing | |
| filter `quote` | curly double quotes | `“Milk shall be frothed to at least double its volume.”` |
| filter `cell` | escapes `|` and line breaks for a Markdown table cell | |
| filter `attr` | replaces `"` with `'` inside marker attributes (it replaces Jinja's built-in `attr` filter, which no template uses) | |
| `tracker` | render-state object (5.3) | |

## 4. Plain names

| Rule | Detail |
|---|---|
| Writing rule | First mention of an element in a section: `plain (Technical)`. Later mentions in the same section: `plain`. The bracket is left out when the plain label equals the name apart from capital letters ("lid", "Lid"). Example: "In frother mode (FrotherStates), overheating (OverTemp) triggers the transition from 'heating' to 'off'." |
| Modes and use case names | Written in single quotes ('heating'), with the same bracket rule. |
| Appendix tables | Every cell names an element as `plain (Technical)`, since rows are read alone. |
| Source order | 1. Override file `sysml_agents/report_templates/names/<model file stem>.json`, edited by the researcher; keys are entity `ref`s. 2. One model call per model, shared by all roles and cached, for elements the override file does not cover; it is skipped when the file covers every element a report can name. 3. A rule that splits the technical name: camel case and underscores to words, lower case, plus a short expansion table (temp to temperature, req to requirement, max to maximum, min to minimum). |
| Guard rails on model labels | At most four words; letters, spaces, hyphens and apostrophes only (no numbers, no unit symbols, no unit words from a fixed list); not empty; no label shared by two elements, except a usage and the definition it is typed by (jug and Jug), or two usages typed by the same definition. A rejected label falls back to the rule label and is logged in `checks.labels_rejected`. The override file is checked with the same rules, plus "no such element in the model" for a key that matches nothing; a violation is reported in `checks.names_file_violations`, not silently fixed, and the label is still used. The unit words are a fixed list in `report_names.py`. |
| Model call | Input: one line per element (`ref`, name, kind, doc, owner name). Output: `{"labels": [{"ref": "...", "label": "..."}]}`. First task line `TASK: labels`. At most 200 elements are asked about. The reply is cached with the other model calls. Mock reply in `mock.py` returns the rule labels. A failed call is logged in `checks.labels_error` and the rule labels are used. |
| Shown to readers | The appendix table "Terms and plain names used in this report" lists every label used in the report with its technical name and kind. The source ("override", "model" or "rule") is not shown; it stays in `labels[].source` of the report JSON. |
| Equation notes | The names file may hold an `equations` block, keyed by equation `ref`: `units` maps a parameter name to its unit, `constants` maps a number as written in the expression to what it stands for. The researcher writes it, because a model can give its equation parameters no units and its numbers no meaning (the frother writes `3900`, the specific heat of milk, as a bare number). Each item from it carries `researcher: true` in the equation block's `where` list of the report JSON; the page, Word and Markdown do not mark it. `report_names.load_equation_notes` reads it; `check_equation_notes` reports an unknown equation, a parameter the equation does not have and a number not in its expression in `checks.equation_notes_violations`. No model call. |
| Research record | `trust.labels` counts the labels named in the report by source; RQ1 reports the count, the share from the model, and the labels the researcher corrected. |

## 5. Template language

### 5.1 Environment

`jinja2.sandbox.SandboxedEnvironment(loader=FileSystemLoader(report_templates), undefined=StrictUndefined, autoescape=False, trim_blocks=True, lstrip_blocks=True)`.
Jinja2 (3.1 or later; the templates use `loop.previtem`, the `in` test and `sum(start=[])`) is a new line in `requirements_sysml.txt`.
A missing key or a typo raises `UndefinedError`; the backend reports it as `template error in <file>, line <n>: <message>` in `checks.template_error` (the file is the innermost template, so an error in `_macros.j2` names that file) and returns no report body (`sections` is empty, the Markdown holds the message). A syntax error and any other render error are reported the same way. Attributes that start with `_` are blocked by the sandbox, so facts and helpers never use such names.

### 5.2 Macros in `_macros.j2`

Templates load them with `{% import "_macros.j2" as m with context %}`. Because `trim_blocks` removes the newline after a block tag, a line that ends in `{% endif %}` or `{% endfor %}` and is followed by more text of the same paragraph ends its conditional text with a space (`...quote }} {% endif %}`); the parser joins lines with one space.

| Macro | Prints | Notes |
|---|---|---|
| `n(x, noun="")` | `plain noun (Technical)` the first time in the section, then `plain noun` | records `x.id` for the section |
| `nn(xs, noun, article, conj)` | a joined list of `n` | `nn(top_parts, "", "the")` gives "the power base (base), the jug, the whisk and the lid" |
| `pn(p, noun="")`, `pp(xs, article, conj)` | a part usage and, on its first mention in a section, its definition when the definition's name differs: "power base (base, defined as PowerBase)", "whisk (defined as MagneticWhisk)", just "jug" | `pp` joins several like `nn`; records the ids of the part and of its definition |
| `full(x)` | always `plain (Technical)` | appendix cells |
| `q(x)`, `qq(xs)` | 'plain' in single quotes, same bracket rule | modes and use case names |
| `who(x)`, `who_list(xs)` | "the milk frother as a whole" for the system of interest, else "the lid" | satisfy links |
| `term(key, form="")` | the term only (trim 1, section 13); it records the term, and the Terms table in the appendix lists its definition | definitions in `TERMS` inside `_macros.j2`, editable |
| `value(a)` | "0.3, with no unit stated" or "0.3 kg" | |
| `section(id, title)` | a section marker | ids below. Every marker macro puts the marker on a line of its own, whatever precedes it |
| `fixed()` | a static marker for the next paragraph | |
| `fig_ref(kind)` | "Figure 3" | number assigned at first reference or placement |
| `figure(kind, caption="")` | a figure marker, or nothing when `figures[kind].available` is false | captions in `CAPTIONS`, editable |
| `lead()`, `note(section_id)`, `questions(intro)` | the model notes with a note marker, or nothing | |
| `table(id, title)` (call block), `table_ref(id)` | an appendix table marker and the Markdown table; "Appendix table C" | letters from `tracker.set_appendix([...])` |
| `gap_action(rank, gaps, detail=False)` | one plain instruction per gap rank | |
| `values_state()`, `gap_clause(rank, gs)`, `open_points(gaps)` | the shared sentences of section 1 (the executive summary) | Built from facts only. What each one prints, and the `SHORT` and `LONG` limits after which a list becomes a count: [report_templates/README.md](../sysml_agents/report_templates/README.md), "Reorder sections", and the comment above the macros in `_macros.j2` |
| `gap_text(g)` | the plain sentence of a gap for an appendix table, and records the elements it names | keeps the Terms and plain names table complete |
| `front(title, subtitle, prepared_for)` | the title block marker (5.4); call it once at the top of each role template, before the first section | texts are plain; `"` becomes `'`. Wording and defaults: [report_templates/README.md](../sysml_agents/report_templates/README.md), "Title block" |
| `names_table()`, `about_table()` | the two shared closing tables | the names table has no source column; the About table has a model-notes row only when notes exist |
| `terms_table()` | the Term and Meaning table at the end of section 1: every term the whole report uses (`all_terms`, section 5.5), with no appendix letter | the appendix names table keeps the same rows |
| `eq_lead(e)`, `eq_ref(e)`, `equation(e)` | "The heating energy balance (HeatingEnergy) is a constraint, Eq. (1):"; "Eq. (1)"; the display equation marker and its "where" list | mechanical engineer and systems engineer analysis sections |
| `keypoints()` (call block), `kp_structure()`, `kp_requirements()`, `kp_analysis()`, `kp_behavior()`, `kp_context()`, `kp_open()`, `kp_organization()` | the shaded "Key points" box at the start of a body section, and the shared bullets per section kind (counts and gaps only, one to four bullets) | a role template may add its own `- ...` lines inside the call; no box when the call gives no bullet |

Section ids: `summary`, `context`, `requirements`, `structure`, `behavior`, `analysis`, `open_points`, `organization`, `appendix`. Body sections are numbered by the backend in the order they appear; the appendix is not numbered. `summary` ("Executive summary") is first and `organization` ("Model organization") is the last body section, right before `appendix`. Each template also lists its body ids in `order`, so that section 1 can point at later sections by number; the tests check that the list matches the section lines.

### 5.3 The `tracker` object

A plain Python object in the render context. Methods return `""` or a value.

| Method | Returns |
|---|---|
| `start_section(id)` | `""`; resets first-mention tracking; starts a new id set for the section |
| `first_mention(id)` | true the first time an id is named in the current section; records the id |
| `first_term(key)` | true the first time a term is used in the report; records the key (`term()` calls it for the record only) |
| `figure_number(kind)` | the figure's number (1, 2, ...), assigned on first call |
| `equation_number(id)` | the display equation's number (1, 2, ...), assigned on first call |
| `set_appendix(ids)`, `table_letter(id)` | `""`; the letter of a table id in that list (A, B, ...); an unknown id raises an error |
| `used_terms()`, `mentioned_labels()` | term keys used so far; label rows {`plain`, `name`, `kind_plain`, `source`} for ids named so far, in order of first mention. `name` adds the owner, as in "time (in HeatingEnergy)", when another element of the model has the same technical name. |

### 5.4 The rendered intermediate format

The template renders Markdown with marker lines. A marker is a whole line: `<!--@kind key="value" ...-->`. The backend:

1. Collapses runs of blank lines to one and strips trailing spaces.
2. Splits at `<!--@section` markers. Text before the first one is an error, except the `front` marker line, which `parse_front` reads first. A template with no `front` marker gets the stock title block from `default_front` (title: the system's plain name in title case plus "System Model"; a stock subtitle; "Prepared for the <Audience>").
3. Inside a section, splits at blank lines and marker lines. Each paragraph becomes a block; line breaks inside a paragraph become spaces and runs of spaces one; a line starting with `- ` ends the paragraph before it, and a run of such lines becomes a list block.
4. Gives each block a provenance from the marker line directly before it.

| Marker | Block | Provenance |
|---|---|---|
| `<!--@front title="..." subtitle="..." prepared_for="..."-->` | the title block (not a block of a section; read by `parse_front`) | |
| `<!--@section id="requirements" title="Requirements and traceability"-->` | starts a section | |
| (none) | paragraph or list | `template` (template text filled from parser facts) |
| `<!--@static-->` | next paragraph | `static` (fixed words) |
| `<!--@note field="lead"-->`, `field="section.<id>"`, `field="questions"` | next paragraph or list (for questions, the intro line and the list that follows it, two blocks) | `model` (model-written note) |
| `<!--@synthesis-->` | next paragraph | `synthesis` (validated synthesis text; the parser reads it, no template prints one) |
| `<!--@figure kind="connections" n="4" caption="..." alt="..."-->` | figure | `parser` |
| `<!--@table id="requirements" letter="A" title="..."-->` then one or more Markdown tables separated by a blank line | table (`letter` is empty for the `terms` table of section 1) | `parser` |
| `<!--@equation n="1" latex="..." unicode="..." source="..."-->` then lines `- <symbol> :: <meaning>` | display equation; the lines become its `where` list, and a meaning ending in `*` sets `researcher` | `parser` |
| `<!--@keypoints-->` then `- ` lines | key points box | `template` |

Each section also carries `ids`: every entity id named in it through `n`, `nn`, `q`, `full` or `who` (from the tracker). The note scope check (section 7) uses the union of the body sections.

Example of rendered intermediate text (start of the project manager report; the `note` line appears only when notes are on):

```
<!--@front title="Milk Frother System Model" subtitle="..." prepared_for="Prepared for the Project Manager"-->
<!--@section id="summary" title="Executive summary"-->
<!--@note field="lead"-->
The model gives a clear outline of a countertop milk frother: ...

The model describes the milk frother (MilkFrother), which is made of four main parts: the power base (base, defined as
PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. It holds four requirements: ...
...
<!--@section id="organization" title="Model organization"-->
Figure 6 shows the five packages of the model and the number of elements in each: ...

<!--@figure kind="package" n="6" caption="How the model is organized into packages (package diagram)" alt="Package diagram. ..."-->
```

### 5.5 Render sequence

Every render of a template runs it twice with no model call: the first run collects the SysML terms the whole report uses, the second passes them as `all_terms` so section 1 can list them all before later sections print them.

1. `build_facts` with empty `notes`; render once (first pass). Its mentioned ids define what notes may cite, and `trust.labels` is set from the labels it named.
2. Notes off (the default): this is the only pass. The title block comes from this render. No notes call and no claim check run; `trust.fact_check` is empty (zero counts, `fact_score` None) and `trust.notes_present` is false.
3. Notes on: the notes call (section 7) and its checks run, then the template is rendered a second time with the checked `notes` and `trust`. Rendering is deterministic, so the two passes differ only in the note blocks and the model-notes row of the "About this report" table.

## 6. Figures

All figures are drawn from parser data with no model call. Each one is a Cameo-style diagram: the backend builds the same spec the Diagrams tab draws (`diagrams.build_diagram`, [DIAGRAMS.md](DIAGRAMS.md)), replaces every visible name with the plain name of the element (`ent(id)["plain"]`, section 4) and prunes it to what the figure promises. The browser lays the spec out with the Diagrams tab code (ELK, or the fixed use case layout) and draws it with the same shapes, once, with no pan or zoom, into two PNG files: the light palette on white (screen, print and the Word file) and the dark palette on the dark page colour. The frame header reads like the Diagrams tab with the plain name of the context, for example `ibd [Block] milk frother [ milk frother ]`, never a `::` path or an identifier. A figure is `{kind, n, caption, alt, available, spec}`; `spec` is `{frame, about, nodes, edges, legend}` as in DIAGRAMS.md, or null when `available` is false. `frame.context` is always empty and `frame.title` (new, optional) is the name in the second bracket. Every node and edge keeps `ref`, an element id or None. Three fields exist only in figure specs: `unmet` on a requirement (dashed outline), `bound` on an equation input (filled square when tied to a design value, hollow when not), and the edge kind `open` (dashed line to an inlet nothing is connected to). Layered figures are tried in both directions at the column width and the one with the bigger labels is kept; labels are drawn at 11 px and the picture is shown at 80% to 110% of that, so 9 to 12 px (a figure wider than the column at 80% scrolls sideways on a narrow screen, and print and Word shrink it to 7 in). A picture is at most 560 px tall. How: `web_src/README.md`. The Markdown export keeps the caption: `*Figure 4: Connections between the parts of the milk frother (internal block diagram).*`

| Kind | SysML diagram | Built from | Available when | Default caption (`CAPTIONS`) | Alternative text pattern (`figures.<kind>.alt`) | Frother alternative text |
|---|---|---|---|---|---|---|
| `package` | package | `pkg` diagram, kept to the packages to depth 2 (the model package, its packages and theirs), each nested in its owner and labeled `plain name (member count)`. Member compartments and library imports are not drawn. | the model has a package | How the model is organized into packages (package diagram) | "Package diagram. The model {root} holds {n} packages: {list with member counts}." | "Package diagram. The model MilkFrotherModel holds five packages: Requirements (8 elements), Structure (10), Parametrics (3), Behavior (9) and Traceability (1)." |
| `context` | use case | `uc` diagrams of the model merged: the system boundary (subject) with the use cases inside, actors outside joined to their use cases, and each port of the system nothing is connected to as a square on the boundary with its plain name. Ports are drawn only when the model names a system of interest; actors with no use case are drawn alone. | a use case or an actor exists | The {system}, its users and their goals (context and use case diagram) | "Context diagram. {system} with actors {list} and use cases {list}; ports not connected: {list}." | "Context diagram. MilkFrother with actor User and use cases MakeFrothedMilk and CleanFrother; port not connected: mainsIn on base." |
| `trace` | requirement | `req` diagrams merged: each requirement (definitions folded into their usages), the design element that satisfies it and the verification case that verifies it. The arrows say "meets" (satisfy, dashed) and "checks" (verify, dashed). The requirement text, limits and subject are not drawn. A requirement no design element meets has a dashed outline and the line "no design element". | a requirement exists | Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram) | "Requirement diagram. {n} requirements. {name}: satisfied by {x}, verified by {y}; ..." | "Requirement diagram. Four requirements. frothQuality: satisfied by MilkFrother, verified by FrothTest; cycleTime: satisfied by MilkFrother, not verified; surfaceTemp: satisfied by Lid, not verified; cleanability: no links." |
| `parts` | block definition | `bdd` diagrams kept to the part definitions of the part tree, each marked in plain words («system», «part definition»), with the composition links labeled by the plain name of the part. Compartments are not drawn. | `parts` has more than one row and the parts have part definitions | The parts of the {system} (block definition diagram) | "Block definition diagram. {system} is made of {parts with definitions}." | "Block definition diagram. MilkFrother is made of base (PowerBase, which contains controller), jug (Jug), whisk (MagneticWhisk) and lid (Lid)." |
| `connections` | internal block | `ibd` of the system of interest: parts with their ports on the border, connections (a named one labeled by its plain name) and item flows labeled with the item. Each part also shows its own parts one level down, connected or not (the controller inside the power base). Part values are not drawn. Used by the mechanical and systems engineer reports. | a connection or flow exists and the system of interest has inner parts and connections of its own | Connections between the parts of the {system} (internal block diagram) | "Internal block diagram. {each link: from part.port to part.port, what crosses}; not connected: {ports}." | "Internal block diagram. base.coilOut to jug.heatIn (heating, HeatPort); base.driveOut to whisk.driveIn (TorquePort); Milk flows from jug to whisk; not connected: base.mainsIn." |
| `flows` | internal block (simplified) | new `_flows` in `report_figures.py` from the facts `top_parts`, `connections`, `flows` and `open_ports`, built as a spec in the same schema: one plain box per top-level part of the system of interest (no stereotype, no ports, no nesting), one arrow per connection or flow between parts (an end inside a top-level part is drawn on that part), solid, labeled in plain words with what passes (the carried attributes, the port definition if none, or the flowing item), and each inlet nothing is connected to as a note with a short dashed arrow labeled "not connected". The header is `ibd [Block] <system> [ what passes between the parts ]`. Used by the project manager report instead of `connections` | a connection or flow exists between top-level parts | What passes between the parts of the {system} | "Flow diagram. {system} has {n} parts: {list}. {part} passes {what} to {part}; ...; not connected: {port} on {part}." | "Flow diagram. MilkFrother has four parts: base, jug, whisk and lid. base passes heatFlow to jug; base passes torque to whisk; jug passes Milk to whisk; not connected: mainsIn on base." |
| `modes` | state machine | `stm` diagrams of the state machines: states, the start node, and transitions labeled by the plain name of the trigger. Guards and effects are not drawn. | a state machine exists | Operating modes of the {system} and what switches between them (state machine diagram) | "State machine diagram. {machine} starts in {s}. {from} to {to} on {trigger}; ..." | "State machine diagram. FrotherStates starts in off. off to heating on StartPressed; heating to frothing on TempReached; frothing to cooldown on CycleDone; cooldown to off; heating to off on OverTemp." |
| `steps` | activity | `act` diagrams of the activities that have a succession: actions and succession arrows | an activity has a succession | Steps of the {activity} in order (activity diagram) | "Activity diagram. {activity}: {step} then {step} ..." | "Activity diagram. Froth: fillJug then selectMode then heatAndSpin then serve." |
| `equations` | parametric | `par` diagrams: each constraint or calc block with its equation written in plain words (parameter names replaced by plain names), its inputs on the border (hollow when not tied to a design value, filled when tied), the design values and the binding lines. An equation no analysis block uses is drawn as a block of its own. | an equation exists | Equations in the model and the design values they are tied to (parametric diagram) | "Parametric diagram. {equation}: {expression}; {bound or not bound} ..." | "Parametric diagram. HeatingEnergy: power * time == mass * 3900 * deltaT, no input bound; FoamRatio: ratio = 1 + 0.0004 * rpm * time / 60, ratio bound to MilkFrother.foamRatio." |

Figure numbers follow the order the figures are first referred to or placed. Section 1 has no figure. The `package` figure is placed in the last body section, "Model organization", so it is the last figure in every report (Figure 6 for the project manager, 7 for the mechanical engineer, 8 for the systems engineer). It is not in the reference appendix because the on-screen `Appendix()` component in `report.tsx` renders only table blocks, so a figure placed there would not show on screen. The templates README says the same to template authors.

| Case | What the template prints instead of the figure |
|---|---|
| No use case and no actor | "The model defines no actors or use cases, so it does not say who uses the system or for what." |
| No requirement | "The model holds no requirements, so there is nothing to trace." |
| No parts under a system of interest | "The model defines no parts under a system of interest, so no structure figures are shown." |
| No connection or flow | "The model defines no connections or flows between parts." |
| No steps and no modes | "The model defines no steps or operating modes, so no behavior figure is shown." |
| No equation | "The model contains no equations." |
| Sequence diagram | Never drawn: `interactions` is always empty (the parser files messages as flows). Only the systems engineer report says so: "The model defines no messages between parts, so no sequence diagram (...) is drawn." |

## 7. Short model notes (optional)

Notes are off by default. Set `SYSML_REPORT_NOTES=1` in `.env` (setting `report_notes` in `config.py`) or pass `--notes` to `python run_sysml.py report`; `build_report(..., with_notes=True)` does the same in code. Their purpose is the RQ1 faithfulness test ([STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 8a). The participant report holds no model-written text. Reasons they are off, from the first real run: the model-written lead carried a long technical path and one wrong package count ("seven packages" where the parser finds six including the root), and the fact check summary does not keep per-claim flags.

With notes on there is one call per role (cached), replacing the v1 narrative call. Input: the persona body, the reader baseline, the first-pass rendered report as compact text with the ids of each section, the validated context (as in v1), and the schema. First task line: `TASK: report_notes`. The first-pass body goes in as one block per section, each followed by a `|| ids:` line (at most 30 ids).

```json
{
  "type": "object",
  "required": ["lead", "section_notes", "questions"],
  "properties": {
    "lead": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 520, "description": "executive summary lead, at most 80 words"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 6}}},
    "section_notes": {"type": "array", "maxItems": 7, "items": {"type": "object", "required": ["section", "text", "ids"],
      "properties": {"section": {"type": "string", "description": "a body section id of this report"},
                     "text": {"type": "string", "maxLength": 200, "description": "one sentence, at most 30 words: what this section means for you"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}},
    "questions": {"type": "array", "minItems": 2, "maxItems": 3, "items": {"type": "object", "required": ["text", "ids"],
      "properties": {"text": {"type": "string", "maxLength": 170, "description": "one question, at most 25 words"},
                     "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}}}
  }
}
```

| Rule | Detail |
|---|---|
| Existing chain | `extract_json`; any `A::B::C` path in a note replaced by the element's plain name (its last segment when the element is unknown; log in `checks.paths_replaced`); length enforcement (`_fit`, log in `checks.truncated_fields`); `validate.ground_ids`; scope check (ids must be among the ids the first pass rendered in the body; others go to `checks.out_of_scope_ids`); the project-manager counts-only filter (`pm_rule_violation`: removed, never edited, logged in `checks.pm_rule_removed`); `validator.numeric_hints`; `claims.check_claims` on all note text (one call). `_normalize`, `_postprocess` and `_map_claims` are reused with the new field names (`lead` replaces `bottom_line`; `gap_notes` is dropped). A note that contains a template marker (`<!--`) is dropped. Fewer than two questions: all questions are dropped. Section notes are accepted for body sections only. |
| Wording asked of the model | Plain names as the report shows them, technical name in brackets once; no number, unit or relation that is not in the report; "the model states" and "the model does not state"; for `pm`, counts only. |
| Display | Each note is set in italics with the label *written by the model*. With notes off there is nothing to label, and the header line does not mention notes. |
| Failure | A failed or rejected call leaves `notes` empty, `checks.notes_error` says why (`notes unavailable: ...`), and the report is complete without them. |
| Cost | Notes off: 0 calls per role, plus one shared plain-names call per model only when the override file is incomplete (cached). Notes on: two calls per role (notes, claim check), six for three roles, plus that names call. The synthesis claim check of v1 is dropped while no template prints `synthesis`. |

## 8. Appendix tables

Fewer columns than v1, plain headers, `plain (Technical)` in every cell, words instead of codes. Removed from view: the evidence column, gap codes (G1 ...), the ranking-rule paragraph, element ids, the "Open in Inspector" column (the GUI keeps a small link per row on screen, nothing in print). Letters follow each template's `set_appendix` list.

| Table id | Title | Columns | pm | mechanical | se |
|---|---|---|---|---|---|
| `requirements` | Requirements at a glance (se: Traceability matrix) | Requirement, What it asks, Linked design element, Verification case; mechanical and pm add Limit; se: Requirement, What it asks, Definition and limits, Linked design element, Verification case, Method, Open | A | C | A |
| `connections` | Connections and open ports (se: Ports and links) | mechanical: From, To, Through, What passes; se: Port or link, Port definition, Carries, Connected to | | B | B |
| `parts` | Parts and known values | Part, Defined as, Contains, Values; mechanical adds Ports | | A | C |
| `equations` | Equations and limit checks | two tables: Equation, Kind, Expression, Tied to a design value (se: Bound, Not bound); then Requirement, Limit, Compared with, Result | | D | D |
| `modes` | Operating modes (se: Operating modes and transitions) | From, Trigger, To | | E | E |
| `quality` | Model-quality checklist | Check, Count in the model, Result | | | F |
| `open_points` | Open points in the model | #, What is open, Why it matters | B | F | G |
| `not_in_model` | What the model does not hold (mechanical: Physical data the model does not hold) | Item, In the model? | C | G | H |
| `names` | Terms and plain names used in this report | Term, Meaning; then Plain name, Technical name, Kind | D | H | I |
| `about` | About this report | Item, Detail: model file and source hash, what was built from the parser, analysis checks passed, parser warnings, plain-name sources; a model-notes row with its fact check only when notes exist | E | I | J |

The reference appendix holds tables only; why a figure cannot go there is in section 6. Above section 1 sits the title block (section 10): title, subtitle, role line and a meta line with the file name and report date. It does not show the source hash. Under it, one line reads "Built from the model file." (with notes on: "Built from the model file; notes marked written by the model were fact-checked."). The hash and the rest are in "About this report". The names table does not show where a plain name came from; the labels in the report JSON keep `source` for RQ1.

## 9. Honesty rules for template authors

| Rule | Write | Never write |
|---|---|---|
| Source | "the model states", "the model describes X as", "the model does not state" | "the design has", "the frother will" |
| Results | "meets" or "does not meet" only inside `{% if lc.computable %}` | "confirms", "proves", "meets", "satisfies the requirement" anywhere else |
| Links | "is linked by a satisfy link to", "has a verification case", "verified by" (the researcher's phrasing for a verify link) | "is met by", "passes" |
| Results of checks | "The model records which verification case checks a requirement, not the result of that check." | "verified" as a claim that a test passed |
| Notation | "SysML v2 text" | the name of any modeling tool the file does not name |
| Analysis | Section 6 says plainly when `analysis_cases` is empty: "The model holds no analysis cases, so it records no simulation results or trade studies." | "the analysis shows" |
| Constants | numbers inside equations as written | an interpretation (3900 is not called a specific heat) |
| Units | "with no unit stated" when `unit` is None | a unit the model does not attach to the value, even one found in the requirement text |
| Project manager | counts written with `of(k, n)` ("3 of 4") | dates, costs, percentages of completion, probabilities, risk ratings, status colors |
| Gaps | "These are gaps in the model, not a risk assessment." | "risk", "critical", "severity" |
| Instructions | none | any text addressed to a language model |

## 10. Report JSON and Markdown export

`POST /api/report` request is unchanged (`{"key", "role"}`). Response:

```json
{
  "spec_version": "2",
  "role": "pm",
  "header": {"model_name": "the plain label of the model", "file": "...", "source_sha256": "12 characters", "analysis_key": "...", "analysis_date": "...", "report_date": "...",
             "audience": "project manager", "line": "Built from the model file.",
             "title": "Milk Frother System Model", "subtitle": "...", "role_line": "Prepared for the Project Manager", "role": "Project Manager",
             "meta_line": "SysML Lens · milk_frother.sysml · Nov 16, 2026"},
  "sections": [{"id": "summary", "number": 1, "title": "...", "appendix": false, "ids": ["..."],
                "blocks": [{"type": "text", "prov": "template|static|model|synthesis", "text": "...", "field": "lead"},
                           {"type": "list", "prov": "template|model", "items": ["..."], "field": "questions"},
                           {"type": "figure", "prov": "parser", "kind": "connections", "n": 4, "caption": "...", "alt": "..."},
                           {"type": "table", "prov": "parser", "id": "requirements", "letter": "A", "title": "...",
                            "tables": [{"columns": ["..."], "rows": [["..."]]}]},
                           {"type": "equation", "prov": "parser", "n": 1, "latex": "...", "unicode": "...", "source": "as written",
                            "where": [{"symbol": "3900", "meaning": "...", "researcher": true}]},
                           {"type": "keypoints", "prov": "template", "items": ["..."]}]}],
  "figures": {"connections": {"kind": "connections", "n": 4, "caption": "...", "alt": "...", "available": true,
                           "spec": {"frame": {"type": "ibd", "element_kind": "Block", "context": "", "name": "milk frother", "title": "milk frother"},
                                    "about": "...", "nodes": ["diagram nodes with plain names"], "edges": ["diagram edges"], "legend": ["..."]}}},
  "labels": [{"id": "...", "name": "...", "plain": "...", "kind_plain": "...", "source": "override|model|rule"}],
  "provenance": [{"section": "...", "field": "...", "text": "...", "ids": ["..."], "claims": []}],
  "trust": {"...": "as facts.trust, plus statements: {template, static, model, synthesis, figure, table, parser_share}"},
  "checks": {"ungrounded_ids": [], "out_of_scope_ids": [], "pm_rule_removed": [], "numeric_flags": [], "truncated_fields": [],
             "unmapped_claims": [], "labels_rejected": [], "names_file_violations": [], "paths_replaced": [], "notes_error": "", "template_error": "",
             "equation_notes_violations": []},
  "usage": {"model_calls": 0, "cached": true},
  "markdown": "added by build_report"
}
```

`header.line` names the notes only when `trust.notes_present` is true. `header.title`, `subtitle` and `role_line` come from the template's `front` marker (section 5.4). A statement is one sentence of a text block, one list item, one key point, one table row or one figure; a display equation counts as one plus one per "where" item. Parser share = (template, figure and table statements) / (all statements except static). `checks` also gets `labels_error` when the plain-name call failed. With notes off, `provenance` is empty and `trust.statements.model` is 0. `figures` holds all nine kinds; `n` is null for a kind the role's report does not place, and `caption` then is empty. `labels` and each section's `ids` list real model element ids only. Section `number` is null for the appendix. Role specificity (RQ1) keeps the v1 measure: Jaccard overlap of the entity ids named in two reports.

Markdown export (`to_markdown`):

```
# <title>
*<subtitle>*
<role line>
<meta line: SysML Lens · <model file> · <report date>>
<header line>

## <number>. <title>            body sections in template order
> **Key points**                 the shaded box, as a block quote
> - <key point>
<paragraphs>
$$
<latex> \tag{<n>}               display equation (mechanical engineer, systems engineer)
$$
where
- $<symbol>$: <meaning>
### Terms used in this report    the Terms table of section 1, no letter
*<note text>* (written by the model)           only with notes on
*Figure <n>: <caption>.*
- <list items>

## Reference appendix
### Table <letter>. <title>
<Markdown table>
```

The Markdown title is `header.title`, not the model name. Print uses the same order; figures print as images; table rows do not split across pages. The on-screen sheet and its print rules are built by the UI work (UI part in progress, [STATUS.md](STATUS.md)).

### 10a. Word export

`sysml_agents/report_docx.py` (`build_docx(report, figures)`) writes the report as a .docx. It is adapted from the MIT-licensed nathan-whitepaper skill (github.com/nathanconklin/skills); the credit is in the file.

| Item | Setting |
|---|---|
| Page | US Letter; margins 1 in top and bottom, 0.75 in left and right |
| Text | Times New Roman 10 pt; title 18 pt bold, centered |
| Tables | grid tables with a shaded header row that repeats on each page |
| Figures | picture, then a centered italic caption "Figure N: caption." Without a picture the caption alone appears |
| Display equations | Office math (Cambria Math) on a centre tab stop, the number "(N)" at the right margin, then "where" and one bullet per symbol |
| Key points | shaded paragraphs with a maroon left rule, so Word shows one box; bold "Key points" label, then bullets |
| Header and footer | logo on page 1 (`sysml_agents/report_templates/assets/vt_logo.png`); running title and role on later pages; footer "Page X of Y" with live fields. The cached total is 1 until Word recalculates, so a viewer that never recalculates shows "of 1" |

Endpoint: `POST /api/report/docx`, body `{"key", "role", "figures"?}` where `figures` maps a figure kind to a PNG data URL. At most 12 figures are read, each at most 5 MB decoded; anything that is not a PNG data URL is ignored. The response is the .docx (`<file stem>_<role>.docx`). The report is built exactly as for `POST /api/report` (same notes switch). The UI sends its light print PNGs. `python run_sysml.py report --docx` writes the file with captions only, no pictures.

## 11. What differs between the three reports

| Dimension | Project manager | Mechanical engineer | Systems engineer |
|---|---|---|---|
| Section order | summary, requirements, context, structure, behavior, analysis, open points, model organization | summary, structure, requirements (by part), analysis, behavior, context, open points, model organization | summary, context, requirements, structure, behavior, analysis, open points, model organization |
| Executive summary (section 1, no figure; two paragraphs, about 160, 170 and 205 words for the milk frother, then the Terms table) | main parts, requirement link and verification counts, design values, the planning data the model lacks; largest gaps and why the design cannot yet be checked | main parts, design values and units, ports connected, how many equations can be evaluated; largest gaps and the physical data still to supply | main parts, requirement link and verification counts, ports connected and typed, behavior counts, design values, parser warnings; quality check counts, largest gaps and where the edit list is |
| Display equations | none | analysis section | analysis section |
| Full depth | requirements | structure, analysis | all |
| Short (two to four sentences) | context, structure, behavior, analysis, model organization | context, behavior (modes only), model organization | none |
| Figures (the package figure is last) | trace, context, flows, steps, equations, package (6) | parts, connections, trace, equations, modes, context, package (7) | context, trace, parts, connections, steps, modes, equations, package (8) |
| Unit of attention | counts and requirements | parts, values, limits | links, completeness, model quality |
| Numbers shown | counts ("3 of 4"), requirement text and requirement limits | values, limits, equation expressions | values, limits, expressions, quality counts |
| Requirements written as | statement and links, two requirements per paragraph | grouped by the part they apply to, then limits, then verification | per requirement: statement, definition, limits, links |
| Behavior | the steps in order and how the modes return to the start | every mode transition | activity, every transition, reachability, links to structure, sequence note |
| Open points | gap instructions, planning data the model lacks | gap instructions naming unbound inputs, physical data the model lacks | quality summary, gap edits, data the model cannot hold |
| Appendix tables | 5 | 9 | 10 |
| Measured by (RQ1) | section order and depth; figure set; Jaccard overlap of entity ids named between two reports; parser share; fact score of the notes | same | same |

Departures from the plan's starting table, and why:
1. **Mechanical order puts requirements before analysis** (plan: analysis, then requirements). The limit checks in section 6 compare design values with requirement limits, so the reader should meet the limits first. The Samares example document also presents each component with its requirements.
2. **Project manager behavior uses the steps (activity) figure, not the modes figure.** An ordered list of user steps needs no notation knowledge; the Samares article notes that many readers of generated documents do not read modeling notation. The modes appear in one sentence.
3. **Project manager structure shows the flows figure only**, not the parts or connections figure: one picture shows the parts and what passes between them in plain words, with no ports, which keeps the report short.
4. **The systems engineer keeps the outline order**, which matches the order of the sysml.org example model (architecture and packages, then requirements with use cases, then analysis with activities, then design with blocks, sequence and state machines).

## 12. Open questions for the researcher

Questions 2 and 3 are decided (section 13, and no template prints `synthesis`). The others are still open.

| # | Question | Recommendation |
|---|---|---|
| 1 | Approve the frother plain-name list (`names/milk_frother.json`) as the frozen override file for the pilot? Labels I was unsure of: "ease of cleaning" (cleanability), "heat outlet" (coilOut), "heated mass" (mass), "temperature change" (deltaT), "rotational speed" (FoamRatio rpm), "frothing procedure" (Froth), "frother cycle time" and "frother surface temperature" (design attributes that share a name with requirements). | Review the list once and freeze it, so no plain-names model call runs in the study. |
| 2 | The root package doc mentions "the frother_gabm fixation study", and every report quotes it as the model's own description. Keep it? | Keep it in the systems engineer report; delete the one `model.doc` line from the other two templates, since it describes the study rather than the frother. |
| 3 | The validated synthesis paragraph is available as `synthesis` but no template prints it. Use it? | No. It is model-written, the notes already carry the model's voice, and leaving it out saves one claim-check call per model. |
| 4 | Six figures in a project manager report. Drop the package and equations figures for that role? | Keep all six for the pilot (the researcher asked for a diagram per section); add a debrief question on which figures helped. |
| 5 | Quiz fit: each role's 10 questions in `study_sets/final_quiz.json` must be answerable from the report body, figures or appendix. | Check right after this checkpoint, before code; redraw any question that is not answerable, or tell participants the GUI tabs are part of the "after" condition. |
| 6 | (Version 2 question; moot while notes are off by default.) Model notes: keep the lead, one note per section and two or three questions (about 300 words), or only the lead and the questions? | Keep the section notes; they carry much of the role shaping RQ1 measures. Drop them first if the claim-check cap (15 claims) is reached. |

## 13. Approved trims (2026-11-16)

The researcher approved the samples with three trims, applied in the templates:

1. **Term definitions leave the sentences.** `term()` prints the term only. It still records the term, so the "Terms" table in the appendix lists its definition (`TERMS` in `_macros.j2`). A template must call `m.term()` for a term to be listed (the project manager report does this for the verification case in section 2).
2. **The model's own description is not quoted** in the project manager and mechanical engineer reports ("The model describes itself as ..."). The systems engineer report keeps it. The descriptions of packages, use cases, parts and verification cases stay.
3. **The project manager report is shorter.** Its body before the appendix was about 900 words or fewer for the milk frother (801 words of template text, 872 with the mock notes; it was about 1,330). Section 1 was the lead note, one short paragraph of counts and one sentence that introduced Figure 1 (it also named the packages). The traceability sentence, the "model describes itself" sentence, the "summary for planning and review" sentence and the description of the verification case in section 2 were removed. No section, figure or honesty statement ("the model does not state ...") was removed. **Superseded on 2026-11-19 (section 15):** section 1 is now a detailed executive summary, so the project manager body is about 1,290 words and the 900-word target no longer holds.

## 14. Where the build differs from the first draft of this file

- `build_facts` takes `(index, final, role, labels, notes, trust)`, not `(index, role, labels, final)`.
- The Markdown is built by `build_report` (field `markdown`); the endpoint returns the report as is.
- `status_plain` in `not_in_model`, `text_plain` in `gaps` and `kinds_text` in `packages` are built in Python; the alternative text of the equations figure follows the spec example (it names the bound inputs and the inputs drawn hollow are not listed in the text).
- The header `model_name` is the plain label of the model; the file name is `header.file`.
- `checks.names_file_violations` and `checks.labels_error` are new; `trust.fact_check` carries `counts`, `fact_score` and `claims_capped` as well.
- The role-specificity measure (Jaccard overlap of the entity ids two reports name) is not computed by the report code; the study analysis computes it from the section `ids` of the report JSON.
- `personas/*.md` still carry the version 1 `report_sections` lists. The version 2 backend does not read them; the section order is the template's.

## 15. Version 3 changes (2026-11-16)

- Model-written notes are off by default (section 7); the notes call, claim check and path replacement run only with the switch on. One render pass when off, two when on.
- Title block: header fields `title`, `subtitle`, `role_line`, `role`, `meta_line`; the `front` macro and marker; the Markdown starts with the title block; figure captions read "Figure N: caption."
- The header line no longer mentions notes when there are none, and the source hash is not in the title block.
- The names table has no source column; the About table has a model-notes row only when notes exist.
- Word export and `POST /api/report/docx` (section 10a).
- `checks.paths_replaced` is new. `spec_version` stays "2" in the code.
- Figures (2026-11-17): each figure is a Cameo-style diagram spec with plain names, drawn with the Diagrams tab renderer (section 6). The report JSON field `figures.<kind>` holds `spec` in place of `layout` and `elements`. Cytoscape is gone from the UI.

### Executive summary and model organization (2026-11-19)

- Section 1 of all three reports is "Executive summary": detailed prose with the bottom line, the findings for the role, what each later section covers (pointing at sections by number) and the largest gaps, built from the shared macros at the end of `_macros.j2` (section 5.2). It has no figure and no sentence about the report or the file. A part is named with its definition where the definition differs: "power base (base, defined as PowerBase)". The sizes for the milk frother are about 510 words (project manager), 490 (mechanical engineer) and 810 (systems engineer).
- A new last body section 8, "Model organization" (id `organization`), holds the package paragraph and the package figure, which left section 1. They cannot go in the reference appendix because the on-screen `Appendix()` component renders only tables (section 6). The package figure is now the last figure in every report: Figure 6, 7 and 8 for the project manager, mechanical engineer and systems engineer.
- The project manager body is about 1,290 words (the test limit is 1,400 words, counted over the text blocks and lists of the body sections). The 900-word target of trim 3 (section 13) is dropped.
- The quiz fit was re-checked on the new reports: [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 3, "Quiz fit with the version 3 report (executive summary)".
- `spec_version` stays "2" in the code.

## 16. Pilot feedback changes (2026-11-27)

Participant comments that prompted this round: a systems engineer found the report repetitive and asked for it to be more concise (section 1 restated every later section); a mechanical engineer asked "Eqs not defined correctly. Random numbers? Where is the 3900 coming from?"; participants asked for bullet points that let them skim, and for equations set apart as in a conference paper.

- **Section 1 is two short paragraphs**, then the Terms table. Paragraph one gives the state of the model from the role's view as counts; paragraph two gives the largest gaps and what has to happen next. The element-by-element sentences (each connection, flow, requirement, transition and equation) and the paragraph that pointed at every later section are gone; the body sections still state them. The milk frother sizes are about 160 (project manager), 170 (mechanical engineer) and 205 (systems engineer) words, tested at 210 or fewer. The systems engineer's "The model describes itself as ..." sentence moved to section 8, "Model organization".
- **Terms table in section 1** (`terms_table()`): the first table of the appendix names table, Term and Meaning, for every term the report uses. It has no appendix letter. A two-pass render collects the terms (section 5.5).
- **Key points**: every body section opens with a shaded box of one to four bullets of counts and gaps (`keypoints()` and the shared `kp_*` macros). The prose that follows is unchanged.
- **Display equations** (mechanical engineer and systems engineer, analysis section): each equation stands on its own line, typeset (KaTeX in the app, Office math in Word, LaTeX in Markdown), numbered (1), (2) at the right, with a "where" list that gives each symbol's plain name and unit and what each number stands for. The prose cites "Eq. (1)". An expression the reader cannot parse is shown as written. The project manager report shows no equations.
- **Equation notes in the names file** (section 4): the frother file explains 3900, 1, 0.0004 and 60 and gives the units of every equation parameter. A number with no note is listed as "a number the model does not explain". The meanings of 1, 0.0004 and 60 are the researcher's reading of the formula; the model gives no source.
- The quiz fit record in [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 3 dates from 2026-11-19 and has not been re-checked against this version.
