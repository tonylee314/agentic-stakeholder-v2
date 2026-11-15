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

`src/components/views/report.tsx` renders `POST /api/report` (contract in `docs/REPORT_SPEC.md`). `src/hooks/use-report.ts` keeps one report per
audience for the open analysis and fetches only while the tab is showing. `src/components/status-line.tsx` folds the pipeline strip and the validation
panel into one line after a clean run. The print stylesheet is the last block of `src/index.css`: it hides everything marked `data-no-print` and
prints only `#report-print`, in black on white.
