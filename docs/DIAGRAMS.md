# SysML Lens: the nine diagrams

The **Diagrams** tab draws the nine traditional SysML diagrams in Cameo notation: requirement (REQ), use case (UC), activity
(ACT), sequence (SD), state machine (STM), block definition (BDD), internal block (IBD), parametric (PAR) and package (PKG).
They are built from the parser alone, so a diagram costs no model call and shows what the file says, not what an agent
wrote. Where the tab sits in the app: [ARCHITECTURE.md](ARCHITECTURE.md). How the drawing code is organized and how to add a
shape or a type: [sysml_agents/web_src/README.md](../sysml_agents/web_src/README.md).

## Where the data comes from

- `sysml_agents/diagrams.py` has two functions: `list_diagrams(index, detail=True)` returns the catalog, `build_diagram(index,
  diagram_id, detail=True)` returns one spec (or `None` for an unknown id). `detail=False` gives the plain spec the Final Report
  figures start from (see "Detail" below).
- `GET /api/diagrams/{key}` returns the catalog of a saved analysis. `GET /api/diagrams/{key}/{diagram_id}` returns one spec;
  the id is URL-encoded (`ibd:factoryContext`). An unknown id is a 404.
- Both endpoints re-parse the saved file on request. Nothing is added to `final.json`, `PIPELINE_VERSION` stays 4 and no prompt
  changed, so cached model replies and saved analyses stay valid.
- The server does no layout. The browser lays each spec out (ELK, or a fixed layout for UC and SD) and draws it. The Final Report figures are specs of this shape too, relabeled with plain names ([REPORT_SPEC.md](REPORT_SPEC.md) section 6).

## The catalog

`list_diagrams` returns `{types: [{type, label, diagrams: [{id, name, frame}], empty_reason}]}`, always in the order REQ, UC,
ACT, SD, STM, BDD, IBD, PAR, PKG (the order on cameomagic.com). A type the model has no content for has an empty `diagrams`
list and `empty_reason: "not in this model"`; the tab shows it greyed in the list.

A diagram id is `<type>:<element id>`; `<root>` stands for the model root (`bdd:<root>`) and the package diagram is always
`pkg:model`. Like Cameo's containment tree, there is one diagram per context:

| Type | One diagram per | Example ids |
|---|---|---|
| REQ | package (or the model root) that holds requirements | `req:MilkFrotherModel::Requirements` |
| UC | package (or the model root) that holds use cases | `uc:MilkFrotherModel::Behavior` |
| ACT | action with successions | `act:lawnmowerPackage::lawnmower::cutgrass` |
| SD | occurrence with messages | `sd:OrderSequence::OrderInteraction` |
| STM | top-level state machine (nested states are drawn inside it) | `stm:MilkFrotherModel::Behavior::FrotherStates` |
| BDD | package (or the model root) that holds blocks | `bdd:<root>`, `bdd:lawnmowerPackage` |
| IBD | part with inner parts (with `detail=False`, only one that also has connections of its own) | `ibd:factoryContext::Manufacturer` |
| PAR | element that holds constraints or calcs | `par:MilkFrotherModel::Parametrics::frotherAnalysis` |
| PKG | the whole model | `pkg:model` |

An IBD shows one level of parts, plus the deeper parts a connection ends on, so a link from `Customer` to
`Manufacturer.Sales` is drawn to Sales inside Manufacturer. An inner part that has its own IBD carries a marker; a double
click opens that diagram. A BDD lists block definitions and, for a model with no part definitions, part usages as blocks.

The app adds two entries that are tables, not diagrams: **Requirements table** (the trace table with its status filter) under
REQ, and **Containment tree** under PKG.

## The spec

`build_diagram` returns `{frame, about, nodes, edges, legend}`; the TypeScript types are in `web_src/src/types.ts`.

- `frame`: `{type, element_kind, context, name}`. The tab draws it as the Cameo header, for example
  `ibd [Part] Manufacturer [ Manufacturer ]`.
- `about`: one plain sentence under the frame for readers who do not know the notation.
- `nodes`: `id`, `ref`, `kind`, `shape`, `stereotype`, `name`, `type`, `multiplicity`, `compartments` (`[{title, lines, kind?}]`;
  `kind` is `"doc"` for wrapped documentation text or `"constraint"` for an expression), `label` (text drawn in place of the name on a
  port or parameter, with its type),
  `parent` (a node id, for nesting), `direction` and `conjugated` (ports), `boundary`, `marker` (a link to another diagram),
  `doc`, plus fields one shape needs (`req_id` and `text` for a requirement, `expression` and `params` for a constraint,
  `order` for a lifeline).
- `edges`: `id`, `ref`, `kind`, `label`, `src`, `dst`, `src_port`, `dst_port`, `src_part`, `dst_part`, `role`, `src_mult`,
  `dst_mult`, plus `trigger`, `guard` and `effect` on a transition and `order` on a message.
- `ref` is an element id of the parser index, or `None` for something with no element (a transition, a boundary). A click on a
  node or edge with a `ref` opens the Inspector.
- `legend`: the edge kinds and shapes the diagram uses.

Shapes: block, part, port, requirement, usecase, actor, subject, action, initial, final, decision, fork, state, constraint,
parameter, value, package, lifeline, note. Edge kinds: composition, reference, generalization, connector, item flow, binding,
satisfy, verify, derive, refine, include, extend, association, succession, transition, message, containment, import,
dependency, variant.

## Detail: every fact of the file is drawn

The Diagrams tab is the baseline condition of the study (in place of a Cameo model), so the specs hold every fact the file has,
whatever a quiz asks. With `detail=True` (the default):

- **Documentation.** `doc /* ... */` text is a `documentation` compartment (wrapped to 40 characters, small italic, default shown) on
  blocks, parts, packages, states, actions, use cases (inside the ellipse), constraint blocks, and satisfy and verify boxes in the
  requirement diagram. The documentation of the element a diagram is about (an activity, state machine or parametric owner) is a
  note in the diagram. The toolbar button "Hide documentation" removes these compartments and notes in the browser; the choice is
  kept in `localStorage` (`dg:doc`). The button shows only on a diagram that has documentation.
- **Requirements.** The box shows `name : Definition`, the statement, `attributes` with type and value (`minVolumeRatio : Real =
  2.0`), `constraints` (`frother.foamRatio >= minVolumeRatio`) and the `subject` as `frother : MilkFrother`. A verification box also
  shows its `objective` (`verify frothQuality`).
- **Ports.** A part's `ports` compartment lists `in mainsIn : PowerPort` and `in heatIn : ~HeatPort`. A port with no written
  direction takes the direction of its port definition (all `in` features give `in`, all `out` give `out`; conjugation flips it),
  which also sets the arrow inside the port square. A port on the diagram frame and a parameter of a constraint block carry the
  type in `label`.
- **Internal block diagrams.** There is one for every part definition or part with inner parts, connected or not (`PowerBase`).
- **Packages.** A package lists its `relations` (`satisfy frothQuality by MilkFrother`, `verify frothQuality by FrothTest`) beside the
  member lists (up to 14 names).
- **Behavior BDD.** Attribute definitions with no features (the event names `StartPressed` and so on) are blocks.
- **Use cases and parametrics.** The subject and actor are named `frother : MilkFrother` and `user : User`. The parametric frame shows
  `frotherAnalysis : MilkFrother`.

`detail=False` is exactly the spec of before the detail was added. `report_figures.py` calls it that way, so the Final Report
figures keep their labels (`tests_fixtures/milk_frother_report_figures_snapshot.json` holds the labels of the frother figures for
all three roles, and `test_frother_report_figures_keep_their_labels_exactly` compares them).

**Coverage test.** `test_every_file_fact_is_drawn` (in `test_sysml_agents.py`) takes the parser's elements and relations of
`examples/milk_frother.sysml` and fails when one is in no spec: every element name, every `doc` text, `name : Type` of attributes,
ports, parts, subjects and actors, attribute values, port directions, requirement constraints, constraint and calc expressions,
connection, interface and flow labels, an edge for every connect, flow, bind, satisfy, verify, succession, transition,
include and extend, transition triggers, guards and effects, the `satisfy` and `verify` lines of the package diagram, and the
imported library packages by name. Exceptions (`COVERAGE_EXCEPTIONS` in the test): anonymous elements (their content is checked through
the owner), the library packages ScalarValues and ISQ (drawn by name only), the wording `private import X::*`, and the direction of
a port whose port definition mixes `in` and `out`. The same check runs on the lawnmower and Fischertechnik files and only prints
its gaps. The test reads names and strings from the specs, so it cannot say a drawing is readable; that is checked by eye.

## Notation per type

| Type | What is drawn |
|---|---|
| REQ | requirement boxes with id, text, attributes, constraints and subject; dashed satisfy and verify arrows from the satisfying part or the verification to the requirement; derive and refine arrows where the file tags a dependency |
| UC | the subject boundary with ellipse use cases stacked inside, stick-figure actors on both sides, association lines, dashed include and extend arrows |
| ACT | rounded actions, filled start node, bullseye done node, decision, merge, fork and join bars, succession arrows (top to bottom) |
| SD | lifeline heads in columns, dashed lifelines, message arrows in rows, in source order |
| STM | rounded states (nested states inside their machine), filled initial node, transitions labelled `trigger [guard] / effect` |
| BDD | blocks with «stereotype» and compartments (values, parts, ports); filled diamond for composition, hollow triangle for generalization, open arrow for a reference to a type, dashed variant links |
| IBD | parts with ports on the border (small squares, hollow when conjugated, a direction arrow inside); connectors between ports and item flows labelled with the item |
| PAR | constraint blocks with their parameters on the border (inputs left, outputs right), value properties, binding lines |
| PKG | folder-tab packages nested by containment, dashed import arrows, external imports in a separate style |

The look follows the app: Geist, the color tokens through CSS variables (light and dark), square corners except where the
notation needs rounding, and the pillar accent per diagram type in place of Cameo's fills. Pan, zoom, Fit, keyboard
navigation and PNG and SVG download are in `DiagramView.tsx`.

## What each model shows

| Model | Diagrams |
|---|---|
| `examples/Fischertechnik.sysml` ("Fischertechnik factory") | BDD, IBD (4: `factoryContext`, `Manufacturer`, `Production`, `AngleProductionLine`), PKG |
| `examples/lawnmowerPackage.sysml` ("Lawnmower") | BDD, IBD (5: `lawnmower`, `Engine`, `Wheel`, `ConnectingRod`, `rodBolt`), ACT, PKG |
| `examples/milk_frother.sysml` (demo and current study model) | 8 of 9: no SD; IBD for `PowerBase` and `MilkFrother` |
| `tests_fixtures/order_sequence.sysml` (test fixture, not shown in the app) | SD, BDD, PKG |

The two advisor-approved models are loaded unchanged. The Fischertechnik file has slips (an `in` port connected to an `out`
port, a connection written twice, connected ports with mismatched types, a nameless `out item PurchaseOrder;`, a top-level
`part Machine` nothing uses). They are drawn as written and reported as findings by the rule checks in `views.py`
(`rule_checks`), not corrected. SD is built and tested on the fixture only: no model shipped in `examples/` has messages.

## Known gaps

- **ACT:** `perform` actions and swimlanes are not drawn.
- **ACT, milk frother:** `Froth` has no start or done node because the file writes none.
- **SD:** message order is source order only, and lifeline heads show the name without the type.
- **REQ:** derive and refine arrows appear only for dependencies tagged as such in the file.
- **STM:** a transition effect written as a block (not a plain `do` action) is not shown on the label.
- **UC:** `include use case X` with a placeholder name is not redirected to the use case it names.
- **PAR:** the order of the parameters on a constraint block follows the layout engine, not the file.

## Adding or changing a diagram

1. Backend: add a builder in `diagrams.py`, list its candidates in `_entries`, add the type to `TYPE_ORDER`, `TYPE_LABEL`,
   `ABOUT` and the dispatch in `build_diagram`, and add a test in `test_sysml_agents.py` (every `ref` must exist in the index).
2. Frontend: add shapes, edge styles and a layout profile as described in
   [sysml_agents/web_src/README.md](../sysml_agents/web_src/README.md), then `npm run build`.
3. If the parser needs a new fact, change `parser.py` and check that `tests_fixtures/milk_frother_parse_snapshot.json` still
   matches (`test_the_frother_parse_only_changes_where_intended` compares element ids and relations).
