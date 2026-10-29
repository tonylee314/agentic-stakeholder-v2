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
`render` prop (not `asChild`). Colours are semantic tokens in `src/index.css` (`--success`, `--warning`, and one
`--pillar-*` colour per agent); graphs use their own hex palette in `src/lib/graph-style.ts` because Cytoscape cannot
read `oklch()`.
