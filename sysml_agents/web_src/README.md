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
- Graphs use their own hex palette in `src/lib/graph-style.ts` because Cytoscape cannot read `oklch()`. Keep it equal to the tokens.

Every corner is square: `--radius` is `0`, so avoid `rounded-*` classes. Circles are kept only where they are circles by nature (a spinner, the
radio dot in the quiz).

Motion is restrained. The `ease-out` curve is `cubic-bezier(0.23, 1, 0.32, 1)` (set in `index.css`) and colour changes use `ease`. Animate only
`transform` and `opacity`, never `transition: all`. Pressable controls use the `press` utility (a 0.97 scale on `:active`). Hover styles only apply on
devices that hover (the `hover:` variant is redefined in `index.css`). Tab switching does not animate. Under `prefers-reduced-motion` the movement is
dropped and opacity and colour changes stay.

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

**Figures.** `src/components/report-figure.tsx` takes the figure block and the matching entry of `figures`. `src/lib/static-figure.ts` draws the elements
with Cytoscape in a hidden box (the existing styles in `lib/graph-style.ts`, the layouts in `lib/cy.ts`, no pan, zoom or selection), measures the graph at
zoom 1 and exports two PNGs with `cy.png`: light palette on white, and the dark palette on `#171717`. Both go in the `<figure>` as `<img alt=...>`
(`.fig-light`, `.fig-dark`); `index.css` always shows the light one because the sheet is always light, and the dark one stays hidden. The picture is sized to the
graph (labels about 12 px), shown at most 560 px tall and as wide as the column. If the graph is wider than the column it is drawn again with bigger
labels (up to five tries), so labels stay near 12 px on a narrow screen where that is possible.
Each figure is laid out in every layout that suits it: the one `layout` names, the layered layout turned the other way, and a force layout (fcose) for a
figure with a cycle (operating modes that return to the start) or boxes inside boxes. After each layout, `static-figure.ts` bends every line sideways
(`unbundled-bezier`) just far enough to clear boxes and labels, and judges the picture: edge labels on boxes or on other labels, lines through boxes they do not
join (the label of a port a line ends on counts as part of that box), crossing lines, and how far lines were bent. The picture with the fewest faults is kept, then
the one with the biggest labels at column width. fcose figures use a tighter layout and a fixed seed (the best of ten by that judgement), so a figure is the
same each time. Ranks are spaced by the longest edge label, so a label fits between two boxes. An inlet nothing is connected to (`stub` nodes of the `flows`
figure) is not part of the layout; it is put next to its part in the first free place. Edge labels take the colour of satisfy and verify lines, and `passes`
(solid, labeled in words) and `open` (dashed stub) are the edge kinds of the flows figure. The `<img>` carries `data-layout` and `data-issues` (labels / lines through boxes /
crossings / bending) for a check of the drawn figure. A figure whose `available`
is false has no block and nothing is drawn. Drawn figures are cached per figure and column width. "Open this view" (not printed) calls `setMainTab`.

The print stylesheet is the last block of `src/index.css`: it hides everything marked `data-no-print` and prints only `#report-print`, in black on
white, keeps each figure and its caption together, keeps headings with the next paragraph, opens the appendix panels and never splits a table row.
