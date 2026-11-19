# SysML Lens front end (source)

React + TypeScript + Tailwind + shadcn/ui (`nova` preset, Base UI primitives). The **built** UI is committed in
`../web/`, which FastAPI serves, so running the app needs only Python. You need Node only to change the UI.

```
cd sysml_agents/web_src
npm install
npm run dev        # http://localhost:5173, proxies /api to `python run_sysml.py serve` on :8080
npm run build      # type-checks, then writes ../web (index.html + assets, fonts bundled)
```

Add shadcn components with `npx shadcn@latest add <name>`. This preset uses Base UI, so custom triggers use the
`render` prop (not `asChild`).

## Colours, corners and motion

Colours are semantic tokens in `src/index.css`. The surfaces (background, card, popover, muted, secondary, accent, sidebar) and the main text
colour are neutral. The Virginia Tech palette is used for accents only, as colours (no logo or wordmark):
Chicago Maroon `#861F41`, Burnt Orange `#E5751F`, Hokie Stone `#75787B`.

- `--primary` (buttons, links, small uppercase labels, `text-primary`): Chicago Maroon with white text in the light theme, Burnt Orange with near-black
  text in the dark theme. Maroon is never used as text on dark.
- `--ring` and `--highlight` (focus rings, active tab underline, selected source line, left accent of answers): Burnt Orange in both themes.
- `--brand` and `--brand-foreground`: Chicago Maroon fill with white text (top bar rule, logo, selected toggle buttons) in both themes.
- `--border` is a Hokie Stone tint for separators and card edges. `--input` is Hokie Stone for the boundary of controls and is at least 3:1 on every
  surface, so use `border-input` (not `border-border`) on anything the user presses or types into.
- Status: `--success`, `--warning` (yellow) and `--destructive` (a bright red) stay apart from the brand. Every status also carries text or an icon.
- One `--pillar-*` colour per agent (six) is a categorical code, not branding. Keep them apart from the brand and status colours.
- The Diagrams tab and the Final Report figures are SVG and read the tokens through CSS variables (the `--dg-*` block in `index.css`), so they need no second palette.
  A figure PNG is made in a hidden box with the light tokens (`.dg-light`) or the dark ones (`.dark`).

Every corner is square: `--radius` is `0`, so avoid `rounded-*` classes. Circles are kept only where they are circles by nature (a spinner, the
radio dot in the quiz). The diagram shapes round only where the notation does (actions, states, use cases, actors).

Motion is restrained. The `ease-out` curve is `cubic-bezier(0.23, 1, 0.32, 1)` (set in `index.css`) and colour changes use `ease`. Animate only
`transform` and `opacity`, never `transition: all`. Pressable controls use the `press` utility (a 0.97 scale on `:active`). Hover styles only apply on
devices that hover (the `hover:` variant is redefined in `index.css`). Tab switching does not animate. Under `prefers-reduced-motion` the movement is
dropped and opacity and colour changes stay.

## Diagrams tab

The tab draws the nine SysML diagrams from the specs of `GET /api/diagrams/{key}/{diagram_id}` (what a spec holds, the catalog and the
notation per type: [docs/DIAGRAMS.md](../../docs/DIAGRAMS.md)). `src/components/views/diagrams.tsx` is the tab: the list grouped by
type (a `<select>` above the diagram on narrow screens), the catalog and specs kept for the session, the last diagram opened per model
(`store("diagram:<model key>")` in `lib/sysml.ts`), and the entry a Final report "Open this view" link asked for. `requirements-table.tsx` (the
trace table) and `package-tree.tsx` (the containment tree) are entries of that list, not tabs. App.tsx loads `diagrams.tsx` with
`React.lazy`, so the diagram code and ELK are fetched when the tab first opens.

`src/components/diagram/` holds the renderer (the package's `index.ts` exports it):

| file | job |
|---|---|
| `DiagramView.tsx` | the canvas: Cameo frame with its name tab, pan, wheel and button zoom, Fit, keyboard (Tab between elements, Enter or Space to select, plus, minus, 0 and arrows), selection that lights an element and its lines, legend, "what this diagram shows", PNG and SVG download |
| `layout.ts` | ELK layout. `PROFILES` says per diagram type how it is laid out (direction, nested parts, port sides, options). If ELK throws, a plain grid is used and the result carries a message |
| `fixed.ts` | the two fixed layouts, with no ELK: use case (actors on both sides of the subject) and sequence (lifelines in columns, messages in rows) |
| `laid.ts` | the result type of a layout (`Laid`) and the step every layout ends with |
| `measure.ts` | text measurement (the fonts the SVG also uses, so boxes fit their text) |
| `edges.tsx` | the style of each edge kind (line, end decorations, labels) and the edge drawing |
| `export.ts` | PNG and SVG files: light palette on white, Geist embedded, no CSS variables left |
| `shapes/` | one file per shape family and `registry.ts` (the shape interface and `registerShape`); `shapes/index.ts` registers them |

**ELK is its own chunk.** `layout.ts` imports `elkjs/lib/elk.bundled.js` dynamically, so the build writes it as `assets/elk.bundled-*.js` (about
1.5 MB, which is why `chunkSizeWarningLimit` is 1500 in `vite.config.ts`) beside `assets/diagrams-*.js`. The first screen does not load either.

**Detail and the documentation toggle.** A compartment with `kind: "doc"` is drawn in the small italic `doc` font (`TXT.doc`, class `dg-t-doc`); the use case
shape draws it inside the ellipse. `DiagramView.tsx` strips these compartments and the `doc:` notes when the "Hide documentation" button is on (`withoutDoc`).
A port or parameter with `label` draws and measures that text in place of its name (`port.tsx`, and the frame padding in `layout.ts`). The Final Report
figures never carry these fields, because `report_figures.py` builds its specs with `detail=False` (docs/DIAGRAMS.md).

**Add a shape.** Write a `ShapeDef` (`measure(node)` gives the size, `render(props)` draws it with the `dg-*` classes and the `TXT` fonts, an
optional `legend`) in a file under `shapes/`, then add one `registerShape("name", def)` line in `shapes/index.ts`. The spec's `shape` field
(from `diagrams.py`) picks it. A shape that sits on the border of its owner (a port, a parameter) must also be added to `isPortShape` in `shapes/registry.ts`.
An unknown shape name falls back to the block.

**Add an edge kind.** `registerEdgeStyle("kind", { dashed, src, dst, center, end })` in `edges.tsx`. A new end decoration is a case in `decoPath`.

**Add a diagram type.** In `diagrams.py` add the builder and catalog entry ([docs/DIAGRAMS.md](../../docs/DIAGRAMS.md), "Adding or changing a
diagram"). Here, add its shapes and edge styles as above, add a `PROFILES` entry in `layout.ts` (or a fixed layout in `fixed.ts` and a line in
`fixedLayout`), and an accent in `DiagramView.tsx` if the type needs one. Run `npm run build` and look at it on a model that has the type.

The old Structure, Requirements, Behavior and Packages views (`structure.tsx`, `requirements.tsx`, `behavior-packages-source.tsx`) and the Cytoscape
canvas `graph.tsx` are gone. Cytoscape, its layout plugins and dagre are gone too (`lib/cy.ts`, `lib/static-figure.ts` and `lib/graph-style.ts` were deleted, and the
packages removed from `package.json`); the Final report figures use the renderer above. `Scene.tsx` holds the picture of one laid-out diagram (frame, shapes,
lines, legend) and `DiagramView.tsx` adds pan, zoom and selection around it.

## Final report tab

`src/components/views/report.tsx` renders `POST /api/report` (version 2; contract in `docs/REPORT_SPEC.md` section 10) as a page-like "whitepaper" sheet:
US Letter proportions (max 8.5 in), Times New Roman 10 pt, the title block from `header` (VT logo, title, subtitle, `role_line`, `meta_line`), 14 pt
section headings, full-grid tables with a #EDEDED header row, centered figures with an italic "Figure N: caption" below, and a "Reference appendix" of
collapsible tables ("Table A. ..."), closed on screen and open in print. The sheet is light in both themes (it sets its own light tokens, and the `dark:`
variant is switched off inside it); everything around it stays dark, and print and the Word file are black on white. The sheet styles are the `.sheet`
rules in `index.css`. **Layout:** the tab is last in the tab row, in Chicago Maroon bold on a pale maroon chip (`.tab-final`; maroon on the dark card
alone is about 1.5:1, on the chip 7.8:1). While it is open the side panel (guide, inspector, quiz) is hidden but stays mounted, so a quiz in
progress is kept. The page is scaled with CSS `zoom` through `--sheet-zoom`: "fit" fills the width the report has (5% steps, up to 220%), the toolbar
buttons zoom from 60% to 300%, and the choice is remembered (`report-zoom`). Print resets the zoom to 100%. Print uses `@page` (letter, 1 in top and bottom, 0.75 in sides); the running header (logo
and title/role from page 2) and the "Page X of Y" footer are `@page` margin boxes, and the header text is written into an `@page` rule by `PrintHeader` in
`report.tsx` because a margin box cannot read the page. The browser's own date and URL line is not controllable by CSS; untick "Headers and footers" in the
print dialog. Text blocks go through `renderInline` (`src/lib/sysml.ts`: Markdown, sanitized, raw HTML shown as text). Only blocks with `prov` `model`
(present only when the server runs with `SYSML_REPORT_NOTES=1`) are italic and labelled "(written by the model)". "Download Word" draws the light PNG of
every figure with the same code as the print view (`drawFigure`), posts `{key, role, figures}` to `POST /api/report/docx` and saves the response.
`src/hooks/use-report.ts` keeps one report per audience for the open analysis and fetches only while the tab is
showing. `src/components/status-line.tsx` folds the pipeline strip and the validation panel into one line after a clean run.

**Hiding the side panel.** The whole side panel (guide, inspector, quiz) can be hidden so the views use the full width, for example for the baseline condition of the study. The top bar button "Hide side panel" / "Show side panel", Ctrl+\ (ignored while typing in a field) and a thin edge tab on the right edge when hidden all toggle it. `App.tsx` holds the state and keeps it in `localStorage` (`side-hidden`, expanded by default). The panel stays mounted but is `display: none` and `inert`, so it cannot be focused or read and its guide and quiz history survive. While hidden, selecting an element only records the selection (the Inspector shows it when the panel returns), nothing switches or opens the panel, and "Orient me" is disabled so no guide call can run unseen.

**Figures.** `src/components/report-figure.tsx` takes the figure block and the matching entry of `figures`, whose `spec` is a diagram spec with plain names
(`report_figures.py`, contract in `docs/REPORT_SPEC.md` section 6). `src/components/diagram/figure.tsx` (`renderFigureSpec`) lays the spec out with `layoutDiagram`
(ELK, or the fixed use case layout) and draws it with `Scene` into a hidden box, no pan, zoom or selection, then `export.ts` (`pngDataUrl`) turns the SVG into two PNGs:
the light palette on white and the dark palette on `#171717`. Both go in the `<figure>` as `<img alt=...>` (`.fig-light`, `.fig-dark`); `index.css` always shows the
light one because the sheet is always light, and the dark one stays hidden. The frame header comes from `frame.name` and `frame.title`.
Sizing: labels are drawn at 11 px. The picture is shown at 110% of that at most and at 80% at least (9 to 12 px), at most `MAX_FIGURE_HEIGHT` (560 px) tall and
as wide as the column. A layered diagram is laid out in both directions with closer spacing (`compact` in `layout.ts`, used only here) and the direction with the
bigger labels is kept; one that fits at 90% or better is taken without trying the other. If the diagram is still wider than the column at 80%, it keeps 80% and
the frame scrolls sideways (`data-floored`); print and the Word file then shrink it to 7 in. The `<img>` carries `data-font-px`, `data-direction` and `data-tries`
(every layout tried, as `direction:widthxheight`) for a check of the drawn figure. Drawn figures are cached per figure and column width. The ELK chunk stays lazy:
a report loads it when its first figure is drawn. A figure whose `available` is false has no block and nothing is drawn. Four things exist only for figures: the
`unmet` field of a requirement (dashed outline), the `bound` field of a parametric input (filled when tied to a design value), the edge kind `open` (dashed line to
an inlet nothing is connected to) and ports on the use case boundary (`fixed.ts`). Satisfy and verify lines show their `label` ("meets", "checks") when the spec gives one
and the stereotype otherwise. "Open this view" (not printed) calls `openDiagram(type)`, which opens the Diagrams tab on the first diagram of the matching type (`VIEW` in `report-figure.tsx`).

The print stylesheet is the last block of `src/index.css`: it hides everything marked `data-no-print` and prints only `#report-print`, in black on
white, keeps each figure and its caption together, keeps headings with the next paragraph, opens the appendix panels and never splits a table row.
