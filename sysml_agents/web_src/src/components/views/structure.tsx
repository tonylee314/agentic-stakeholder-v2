import { useMemo, useState } from "react"
import { Card, CardContent } from "@/components/ui/card"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Empty, Legend, Ref, SectionTitle, UnvalidatedBanner } from "@/components/bits"
import { Graph } from "@/components/graph"
import { useApp } from "@/lib/app-context"
import { store } from "@/lib/sysml"
import type { Json } from "@/types"

const MODES = [["ibd", "Internal structure (IBD)"], ["bdd", "Blocks (BDD)"], ["param", "Parametrics"]] as const

export function StructureView() {
  const { final, selected, select } = useApp()
  const [mode, setModeRaw] = useState<string>(store("structMode") || "ibd")
  const setMode = (m: string) => { setModeRaw(m); store("structMode", m) }
  const v = final.views

  const bdd = useMemo(() => v.bdd.map((n: Json) => {
    if (n.data.attrs?.length) return { data: { ...n.data, label: `${n.data.label}\n«${n.data.kind}»\n${n.data.attrs.join("\n")}` } }
    if (n.data.source) return n
    return { data: { ...n.data, label: `${n.data.label}\n«${n.data.kind}»` } }
  }), [v.bdd])
  const meaning = Object.fromEntries(((final.pillars.structure.output.details?.parametrics ?? []) as Json[]).map((d) => [d.id, d.meaning]))

  return (
    <div>
      <UnvalidatedBanner pillar="structure" />
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <ToggleGroup variant="outline" size="sm" className="flex-wrap" value={[mode]} onValueChange={(x) => x[0] && setMode(x[0])} aria-label="Structure view">
          {MODES.map(([k, n]) => <ToggleGroupItem key={k} value={k}>{n}</ToggleGroupItem>)}
        </ToggleGroup>
        <span className="text-xs text-muted-foreground">Click any element to inspect it, then ask about it in the guide.</span>
      </div>
      {mode === "ibd" && (
        <>
          <Graph elements={v.ibd.elements} layout="fcose" selected={selected} onSelect={select} />
          <Legend items={[{ label: "connection", cls: "text-pillar-structure" }, { label: "item flow", cls: "text-primary", dash: true }, { label: "port (hollow = conjugated)", cls: "text-pillar-structure" }]} />
        </>
      )}
      {mode === "bdd" && (
        <>
          <Graph elements={bdd} layout="dagre" selected={selected} onSelect={select} />
          <Legend items={[{ label: "composition (owns)", cls: "text-pillar-structure" }, { label: "port typed by", cls: "text-muted-foreground", dash: true }, { label: "specializes", cls: "text-muted-foreground" }]} />
        </>
      )}
      {mode === "param" && (
        v.parametrics.rows.length ? (
          <div className="flex flex-col gap-3">
            {v.parametrics.rows.map((r) => (
              <Card key={r.id} size="sm" className="py-3">
                <CardContent className="flex flex-col gap-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <b className="min-w-0 text-sm [overflow-wrap:anywhere]">{r.name} <span className="font-mono text-[11px] font-normal text-muted-foreground">{r.kind}{r.type ? ` : ${r.type}` : ""}</span></b>
                    <Ref id={r.id} label="inspect" />
                  </div>
                  {meaning[r.id] && <p className="text-sm text-muted-foreground">{meaning[r.id]}</p>}
                  {r.body && <pre className="overflow-x-auto bg-muted p-3 font-mono text-xs leading-relaxed">{r.body}</pre>}
                </CardContent>
              </Card>
            ))}
            {v.parametrics.binds.length > 0 && (
              <>
                <SectionTitle>Bindings</SectionTitle>
                {v.parametrics.binds.map((b, i) => <div key={i} className="text-sm"><Ref id={b.src} /> = <Ref id={b.dst} /></div>)}
              </>
            )}
          </div>
        ) : <Empty>No constraint or calculation definitions in this model.</Empty>
      )}
    </div>
  )
}
