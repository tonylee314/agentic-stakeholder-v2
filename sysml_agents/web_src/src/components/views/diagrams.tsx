import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { DiagramView } from "@/components/diagram"
import { PackageTree } from "@/components/views/package-tree"
import { RequirementsTable } from "@/components/views/requirements-table"
import { useApp } from "@/lib/app-context"
import { api, store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { DiagramCatalog, DiagramCatalogEntry, DiagramSpec } from "@/types"

// What was fetched, kept for the session so going back to the tab or to a diagram costs no request.
const catalogs = new Map<string, DiagramCatalog>()
const specs = new Map<string, DiagramSpec>()

type Load<T> = { state: "loading" } | { state: "error"; message: string } | { state: "ready"; value: T }

/** Entries that are not diagrams: the requirement trace table under REQ and the containment tree under PKG. */
const REQ_TABLE = "view:req-table"
const PKG_TREE = "view:pkg-tree"
const extra = (type: string, id: string, name: string, kind: string): DiagramCatalogEntry => ({ id, name, frame: { type, element_kind: kind, context: "", name } })

/** The catalog from the server, plus the two table entries when the model has the content for them. */
function withViews(cat: DiagramCatalog, hasTree: boolean): DiagramCatalog {
  return {
    types: cat.types.map((t) => {
      if (t.type === "req" && t.diagrams.length) return { ...t, diagrams: [...t.diagrams, extra("req", REQ_TABLE, "Requirements table", "Table")] }
      if (t.type === "pkg" && hasTree) return { ...t, diagrams: [...t.diagrams, extra("pkg", PKG_TREE, "Containment tree", "Tree")] }
      return t
    }),
  }
}

/** The diagram to open first: the first IBD of the system of interest, else the first IBD, else the first block diagram, else the first diagram. */
function defaultDiagram(cat: DiagramCatalog, soi: string | null): string | null {
  const all = cat.types.flatMap((t) => t.diagrams.map((d) => ({ type: t.type, id: d.id })))
  const ibd = all.filter((d) => d.type === "ibd")
  return (soi ? ibd.find((d) => d.id === `ibd:${soi}`)?.id : undefined)
    ?? ibd[0]?.id
    ?? all.find((d) => d.type === "bdd")?.id
    ?? all[0]?.id
    ?? null
}

/** The first diagram of a type (a report link asks for one): for IBD the system of interest first; the table entries are not diagrams. */
function firstOfType(cat: DiagramCatalog, type: string, soi: string | null): string | null {
  const list = (cat.types.find((t) => t.type === type)?.diagrams ?? []).filter((d) => !d.id.startsWith("view:"))
  return (type === "ibd" && soi ? list.find((d) => d.id === `ibd:${soi}`)?.id : undefined) ?? list[0]?.id ?? null
}

export function DiagramsView() {
  const { final, selected, select, diagramRequest } = useApp()
  const key = final.key
  const [catalog, setCatalog] = useState<Load<DiagramCatalog>>(() => {
    const c = catalogs.get(key)
    return c ? { state: "ready", value: c } : { state: "loading" }
  })
  const [chosen, setChosen] = useState<string | null>(null)

  const loadCatalog = useCallback(() => {
    setCatalog({ state: "loading" })
    api<DiagramCatalog>(`/api/diagrams/${key}`)
      .then((c) => { catalogs.set(key, c); setCatalog({ state: "ready", value: c }) })
      .catch((e: unknown) => setCatalog({ state: "error", message: e instanceof Error ? e.message : String(e) }))
  }, [key])
  useEffect(() => { if (!catalogs.has(key)) loadCatalog() }, [key, loadCatalog])

  // the diagram shown: the one chosen, else the type a report link asked for, else the last opened for this model, else the default
  const hasTree = final.views.packages.tree.length > 0
  const cat = useMemo(() => (catalog.state === "ready" ? withViews(catalog.value, hasTree) : null), [catalog, hasTree])
  const entries = useMemo(() => (cat?.types ?? []).flatMap((t) => t.diagrams.map((d) => ({ ...d, type: t.type }))), [cat])
  const [wantType] = useState(diagramRequest?.type ?? null)     // the tab is remounted for each request (App.tsx), so this is read once
  const soi = final.views.soi_guess
  let current: string | null = null
  if (cat) {
    const wanted = wantType ? firstOfType(cat, wantType, soi) : null
    const last = store(`diagram:${key}`)
    current = (chosen && entries.some((d) => d.id === chosen) ? chosen : null)
      ?? wanted
      ?? (last && entries.some((d) => d.id === last) ? last : null)
      ?? defaultDiagram(cat, soi)
  }
  useEffect(() => { if (current) store(`diagram:${key}`, current) }, [current, key])
  const open = useCallback((id: string) => { if (entries.some((d) => d.id === id)) setChosen(id) }, [entries])
  const entry = entries.find((d) => d.id === current) ?? null

  if (catalog.state === "loading") return <ListSkeleton />
  if (catalog.state === "error") {
    return (
      <Alert variant="destructive">
        <AlertTitle>The diagram list could not be loaded</AlertTitle>
        <AlertDescription>
          <p>{catalog.message}</p>
          <Button type="button" variant="outline" size="sm" className="mt-2" onClick={loadCatalog}>Retry</Button>
        </AlertDescription>
      </Alert>
    )
  }
  const types = cat?.types ?? []
  return (
    <div className="grid gap-4 md:grid-cols-[15.5rem_minmax(0,1fr)]">
      <DiagramList types={types} current={current} onPick={open} />
      <div className="min-w-0">
        {entry ? (
          entry.id === REQ_TABLE ? <RequirementsTable />
            : entry.id === PKG_TREE ? <PackageTree />
              : <DiagramPane key={`${key}|${entry.id}`} modelKey={key} entry={entry} selectedRef={selected} onSelect={select} onOpen={open} />
        ) : <p className="text-sm text-muted-foreground">This model has no diagrams.</p>}
      </div>
    </div>
  )
}

function DiagramList({ types, current, onPick }: { types: DiagramCatalog["types"]; current: string | null; onPick: (id: string) => void }) {
  return (
    <>
      {/* narrow screens: a menu above the diagram */}
      <div className="md:hidden">
        <label htmlFor="diagram-menu" className="mb-1 block text-xs font-semibold uppercase tracking-wider text-muted-foreground">Diagram</label>
        <select id="diagram-menu" value={current ?? ""} onChange={(e) => onPick(e.target.value)}
          className="h-9 w-full border border-input bg-background px-2 text-sm dark:bg-input/30">
          {types.map((t) => t.diagrams.length ? (
            <optgroup key={t.type} label={`${t.label} (${t.diagrams.length})`}>
              {t.diagrams.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </optgroup>
          ) : <option key={t.type} disabled value={`none:${t.type}`}>{t.label}: {t.empty_reason || "not in this model"}</option>)}
        </select>
      </div>
      <nav aria-label="Diagrams in this model" className="hidden md:block md:sticky md:top-16 md:max-h-[calc(100svh-6rem)] md:self-start md:overflow-y-auto">
        <ul className="flex flex-col gap-3">
          {types.map((t) => {
            const empty = t.diagrams.length === 0
            return (
              <li key={t.type}>
                <div className={cn("flex items-baseline justify-between gap-2 border-b pb-1", empty && "text-muted-foreground")}>
                  <h3 className="text-xs font-semibold uppercase tracking-wider">{t.label}</h3>
                  <span className="font-mono text-[10.5px] text-muted-foreground">{t.diagrams.length}</span>
                </div>
                {empty ? (
                  <p className="px-2 py-1 text-xs italic text-muted-foreground">{t.empty_reason || "not in this model"}</p>
                ) : (
                  <ul className="mt-1 flex flex-col">
                    {t.diagrams.map((d) => (
                      <li key={d.id}>
                        <button type="button" aria-current={d.id === current ? "true" : undefined} onClick={() => onPick(d.id)}
                          className={cn("press block w-full border-l-2 border-transparent px-2 py-1.5 text-left text-sm [overflow-wrap:anywhere] hover:bg-muted/60",
                            d.id === current && "border-highlight bg-highlight/10 font-medium")}>
                          {d.name}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            )
          })}
        </ul>
      </nav>
    </>
  )
}

function ListSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-[15.5rem_minmax(0,1fr)]" aria-busy="true" aria-label="Loading diagrams">
      <div className="flex flex-col gap-2">{Array.from({ length: 9 }, (_, i) => <Skeleton key={i} className="h-6" />)}</div>
      <Skeleton className="h-[420px]" />
    </div>
  )
}

function DiagramPane({ modelKey, entry, selectedRef, onSelect, onOpen }: {
  modelKey: string
  entry: DiagramCatalogEntry
  selectedRef: string | null
  onSelect: (ref: string) => void
  onOpen: (id: string) => void
}) {
  const cacheKey = `${modelKey}|${entry.id}`
  const [spec, setSpec] = useState<Load<DiagramSpec>>(() => {
    const s = specs.get(cacheKey)
    return s ? { state: "ready", value: s } : { state: "loading" }
  })
  const alive = useRef(true)
  useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])
  const load = useCallback(() => {
    setSpec({ state: "loading" })
    api<DiagramSpec>(`/api/diagrams/${modelKey}/${encodeURIComponent(entry.id)}`)
      .then((s) => { specs.set(cacheKey, s); if (alive.current) setSpec({ state: "ready", value: s }) })
      .catch((e: unknown) => { if (alive.current) setSpec({ state: "error", message: e instanceof Error ? e.message : String(e) }) })
  }, [modelKey, entry.id, cacheKey])
  useEffect(() => { if (!specs.has(cacheKey)) load() }, [cacheKey, load])

  if (spec.state === "loading") {
    return (
      <div aria-busy="true" aria-label="Loading the diagram">
        <p className="mb-2 font-mono text-xs text-muted-foreground">{entry.frame.type} [{entry.frame.element_kind}] {entry.frame.name}</p>
        <Skeleton className="h-[420px]" />
      </div>
    )
  }
  if (spec.state === "error") {
    return (
      <Alert variant="destructive">
        <AlertTitle>The diagram could not be loaded</AlertTitle>
        <AlertDescription>
          <p>{spec.message}</p>
          <Button type="button" variant="outline" size="sm" className="mt-2" onClick={load}>Retry</Button>
        </AlertDescription>
      </Alert>
    )
  }
  return <DiagramView spec={spec.value} title={entry.name} selectedRef={selectedRef} onSelect={onSelect} onOpenDiagram={onOpen} />
}

