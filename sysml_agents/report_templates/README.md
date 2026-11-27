# Report templates

These files decide what the Final Report says, in what order, and with which figures. You can change them without
touching the parser or any Python code. The full list of facts and the rules behind them are in
[docs/REPORT_SPEC.md](../../docs/REPORT_SPEC.md); sample output is in [docs/report_samples/](../../docs/report_samples/).

| File | What it is |
|---|---|
| `pm.md.j2` | The report for the project manager and leadership. |
| `mechanical.md.j2` | The report for the mechanical engineer. |
| `se.md.j2` | The report for the systems engineer. |
| `_macros.j2` | Shared pieces: how names are printed, the definitions of SysML terms (`TERMS`), the figure captions (`CAPTIONS`), and the shared closing tables. |
| `assets/vt_logo.png` | The Virginia Tech logo in the header of the Word export (`report_docx.py`). |
| `names/<model>.json` | The plain names for one model, for example `names/milk_frother.json`, and optionally the units and constants of its equations (see "Equations"). |

The templates use Jinja2, a common template language. Text outside `{{ }}` and `{% %}` is printed as written. `{{ ... }}`
prints a fact. `{% if ... %}`, `{% for ... %}` and `{% set ... %}` decide what is printed. `{# ... #}` is a comment.

## After every change

Run `python test_sysml_agents.py`. It renders all three templates for both example models and for an empty model and reads the result for leftover template
syntax, doubled spaces and similar slips. A typo stops the render with the file name, the line and what was wrong (for example `'requirement' is undefined`),
and the report comes back with no body and that message under `checks.template_error`. Then run
`python run_sysml.py report examples/milk_frother.sysml --role all --mock --out <folder>` and read the result.

## Title block

The top of every report, and the running header of the Word file, comes from one line near the top of each role template:

```
{{ m.front(title, subtitle, prepared_for) }}
```

The three texts are the title (stock wording: the system's plain name in title case plus "System Model", for example "Milk Frother System Model"),
the subtitle line under it, and the "Prepared for the ..." line where a whitepaper shows the author. Change the quoted words in that
call in `pm.md.j2`, `mechanical.md.j2` or `se.md.j2`; leave the rest of the line alone. Use single quotes inside the texts (a double quote is turned into a single quote).
The date line ("SysML Lens, file name, date") is built by the code. A template without an `m.front` call gets the stock wording.

## Reword a sentence

Find the sentence in the role's template and change the words outside the braces. Keep the braces whole.

```
Before:  The {{ m.n(r, "requirement") }} states: {{ r.doc|sentence|quote }}
After:   The {{ m.n(r, "requirement") }} reads: {{ r.doc|sentence|quote }}
```

Names of model elements always go through `m.n(...)`. It prints the plain name with the technical name in brackets the
first time the element appears in a section, for example "overheating (OverTemp)", and the plain name after that. Write
operating modes with `m.q(...)`, which adds single quotes: 'heating'. Write a SysML term with `m.term("port")`; the sentence prints the term only, and the Terms tables at the end of
section 1 and in the appendix list its definition from `TERMS` in `_macros.j2`. A term you never wrap in `m.term` is not listed.

Name a part with `m.pn(p)` (or a list of parts with `m.pp(parts, "the")`). It works like `m.n`, and on the first mention in a
section it also gives the definition when the definition name differs from the usage name: "power base (base, defined as
PowerBase)", "whisk (defined as MagneticWhisk)", and just "jug" when the definition is `Jug`. Use it where a section first
names a part.

Counts have helpers so the grammar stays right whatever the model holds: `count(n, "equation")` gives "two equations" or
"no equations", `of(3, 4)` gives "3 of 4", and `words(n, "is", "are")` picks the form that agrees with n.

## Keep the spaces right

The renderer removes the newline after a block tag (`{% if %}`, `{% endif %}`, `{% for %}`). When a sentence of one paragraph is
split over lines, end the conditional text with a space inside the tag: `{% if x %}Some words. {% endif %}`. The report joins the
lines with one space. A marker such as `{{ m.fixed() }}` or `{{ m.figure("modes") }}` always starts a line of its own.

## Reorder sections

Each section starts with a line like `{{ m.section("context", "Operational context and stakeholder needs") }}` and runs to
the next such line. Cut the whole block and paste it where you want it. The report numbers the sections in the order
they appear, and figure numbers follow the order too. Keep `open_points` before `appendix`. The last body section is
`organization` ("Model organization": the package paragraph and the package figure); the reference appendix holds tables
only, so a figure placed there is not shown on screen.

Section 1 (the executive summary) is two short paragraphs and then the Terms table (`{{ m.terms_table() }}`). The first
paragraph gives the state of the model for the role as counts; the second gives the largest gaps and what comes next. Keep it
high level: a sentence about one connection, one requirement or one equation belongs in a body section. Section 1 may point
at a later section by number ("section 4 sets them out"). The list `order` near the top of each template
(`{% set order = [...] %}`) must match the order of the `m.section` lines; the tests check it. When you move a section, change
the list too. The shared sentences of section 1 are `values_state` and `open_points` in `_macros.j2`. A list of parts in
section 1 turns into a count above `LONG` (10), set at the top of `_macros.j2`; `SHORT` (6) does the same for the largest gaps.

## Key points

Every body section starts with a shaded "Key points" box, right after its `m.section` line:

```
{% call m.keypoints() %}{{ m.kp_analysis() }}{% endcall %}
```

The bullets for each kind of section are the `kp_...` macros at the end of `_macros.j2`; change the wording there and all
three roles follow. To add a bullet for one role only, write it inside the call on a line of its own that starts with `- `:
`{% call m.keypoints() %}{{ m.kp_analysis() }}- One more point.{{ "\n" }}{% endcall %}`. Keep one to four bullets of counts
and gaps; the tests check the count. The box is left out when the call gives no bullet.

## Equations

The mechanical engineer and systems engineer templates set each equation apart, numbered at the right, as in a paper:

```
{{ m.eq_lead(e) }}

{{ m.equation(e) }}
```

`eq_lead` prints "The heating energy balance (HeatingEnergy) is a constraint, Eq. (1):", `equation` prints the equation and its
"where" list. Write `{{ m.eq_ref(e) }}`
to cite an equation elsewhere ("Eq. (2)").

The model file often gives equation parameters no units and its numbers no meaning. Add them to the `equations` block of
`names/<model>.json`, keyed by the equation ref:

```
"equations": {
  "Parametrics::HeatingEnergy": {
    "units": {"power": "W", "time": "s"},
    "constants": {"3900": "specific heat capacity of milk, in J/(kg·K)"}
  }
}
```

The report shows these like any other item; the report JSON flags each one as set by the researcher. A number with no
entry is listed as "a number the model does not explain". A key that matches no equation, parameter or number is reported in
`checks.equation_notes_violations`.

## Change the depth of a section

Delete sentences or paragraphs you do not want, or copy a paragraph from another role's template (the facts are the
same for every role). For example, the systems engineer report lists every mode transition; the project manager report
keeps one sentence about how the modes return to the start. Keep the `{% if %}` and `{% endif %}` lines that surround a
paragraph together when you delete it.

Every section should still say something when the model has nothing for it. That is what the `{% else %}` branches with
`{{ m.fixed() }}` do, for example "The model contains no equations."

## Add or remove a figure

A figure needs two lines: a sentence that refers to it and the line that places it.

```
{% if figures.modes.available %}{{ m.fig_ref("modes") }} shows the modes and what switches between them.

{{ m.figure("modes") }}
{% endif %}
```

To remove a figure, delete both. To add one, copy the pair into any section. The figure kinds are `package`, `context`,
`trace`, `parts`, `connections`, `flows`, `modes`, `steps` and `equations`. `connections` draws the parts with their ports (for engineers);
`flows` draws one box per main part and one labeled arrow per connection or flow, with no ports (for the project manager). Captions are in `CAPTIONS` in `_macros.j2`; to use a
different caption in one report only, write `{{ m.figure("modes", "Your caption (state machine diagram)") }}`.

## Change the appendix

The list right after the import line, `{{ tracker.set_appendix([...]) }}`, gives the appendix tables in order; each table
gets the letter of its place in the list (A, B, C ...). If you add or remove a table, change this list too. Each table is a
block that starts with `{% call m.table("id", "Title") %}` and ends with `{% endcall %}`, with an ordinary Markdown table
inside.

## Change a plain name

Edit `names/<model>.json`. The key is the element's id without the top package, for example
`"Behavior::OverTemp": "overheating"`. A plain name has at most four words, no numbers and no units, and no two elements
share one (a part and the definition it uses may). The appendix of every report lists each plain name and where it came
from.

## Facts you can use

Every template sees the same facts for its model. The main ones:

| Fact | What it holds |
|---|---|
| `soi`, `model` | the system of interest and the model file |
| `packages` | the top-level packages |
| `requirements`, `verifications`, `limit_checks` | requirements with their links, limits and checks |
| `parts`, `top_parts`, `attributes`, `ports`, `open_ports` | the part tree, design values and ports |
| `connections`, `flows` | what passes between parts |
| `use_cases`, `actors`, `stakeholders` | who uses the system and for what |
| `state_machines`, `transitions`, `activities`, `steps` | operating modes and steps |
| `equations`, `analysis_cases` | constraints, calculations and analysis cases |
| `gaps`, `not_in_model`, `quality` | open points for this role, data the model lacks, model-quality checks |
| `counts` | ready-made counts, for example `counts.requirements_verified` |
| `notes`, `trust`, `figures` | the short notes written by the model (may be empty), what was checked, and which figures exist |

Each element has `name` (technical), `plain` (plain name) and `doc` (its description in the model). In an appendix table, write a gap's sentence with `{{ m.gap_text(g) }}`. The full list, with
types and milk frother examples, is in section 3 of [docs/REPORT_SPEC.md](../../docs/REPORT_SPEC.md).

## Rules for the wording

- Say "the model states" or "the model does not state". Say "meets" only where a limit check is computable.
- Name the notation (SysML v2 text), never a modeling tool.
- In the project manager template, write counts as "3 of 4" and never dates, costs, percentages of completion or
  probabilities.
- Do not write instructions to a language model in a template; the model only fills the notes.
