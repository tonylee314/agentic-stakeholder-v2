import { useState } from "react"
import { Check, TriangleAlert, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Empty, Legend, Refs, UnvalidatedBanner } from "@/components/bits"
import { Graph } from "@/components/graph"
import { useApp } from "@/lib/app-context"
import { short, store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { Json, ReqRow } from "@/types"

const STATUS: Record<ReqRow["status"], { label: string; cls: string; icon: React.ReactNode }> = {
  satisfied: { icon: <Check aria-hidden />, label: "satisfied & verified", cls: "border-success/40 bg-success/10 text-success" },
  unverified: { icon: <TriangleAlert aria-hidden />, label: "unverified", cls: "border-warning/40 bg-warning/10 text-warning" },
  unsatisfied: { icon: <X aria-hidden />, label: "unsatisfied", cls: "border-destructive/40 bg-destructive/10 text-destructive" },
}

export function RequirementsView() {
  const { final, selected, select } = useApp()
  const [mode, setModeRaw] = useState(store("reqMode") === "graph" ? "graph" : "table")
  const setMode = (m: string) => { setModeRaw(m); store("reqMode", m) }
  const [filter, setFilter] = useState("all")
  const rows = final.views.requirements
  const counts = rows.reduce<Record<string, number>>((a, r) => ({ ...a, [r.status]: (a[r.status] ?? 0) + 1 }), {})
  const trace: Record<string, Json> = Object.fromEntries(((final.pillars.requirements.output.details?.trace ?? []) as Json[]).map((t) => [t.requirement, t]))
  const shown = rows.filter((r) => filter === "all" || r.status === filter)
  const filters = [["all", `All ${rows.length}`], ["unsatisfied", `Unsatisfied ${counts.unsatisfied ?? 0}`],
    ["unverified", `Unverified ${counts.unverified ?? 0}`], ["satisfied", `Satisfied & verified ${counts.satisfied ?? 0}`]]

  return (
    <div>
      <UnvalidatedBanner pillar="requirements" />
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <ToggleGroup variant="outline" size="sm" className="flex-wrap" value={[mode]} onValueChange={(x) => x[0] && setMode(x[0])} aria-label="Requirements view">
          <ToggleGroupItem value="table">Trace table</ToggleGroupItem>
          <ToggleGroupItem value="graph">Trace graph</ToggleGroupItem>
        </ToggleGroup>
        {mode === "table" && (
          <ToggleGroup variant="outline" size="sm" value={[filter]} onValueChange={(x) => x[0] && setFilter(x[0])} className="flex-wrap" aria-label="Filter requirements by status">
            {filters.map(([k, n]) => <ToggleGroupItem key={k} value={k}>{n}</ToggleGroupItem>)}
          </ToggleGroup>
        )}
      </div>
      {mode === "graph" ? (
        <>
          <Graph elements={final.views.trace} layout="dagre-lr" selected={selected} onSelect={select} />
          <Legend items={[{ label: "satisfies", cls: "text-success", dash: true }, { label: "verifies", cls: "text-pillar-requirements", dash: true }, { label: "defined by", cls: "text-muted-foreground", dash: true }]} />
        </>
      ) : shown.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Requirement</TableHead><TableHead>Statement</TableHead><TableHead>Satisfied by</TableHead><TableHead>Verified by</TableHead><TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {shown.map((r) => (
              <TableRow key={r.id} data-state={selected === r.id ? "selected" : undefined} className="align-top">
                <TableCell className="min-w-32 whitespace-normal [overflow-wrap:anywhere]">
                  <Button type="button" variant="link" className="h-auto whitespace-normal p-0 text-left font-semibold [overflow-wrap:anywhere]" onClick={() => select(r.id)}>{r.name}</Button>
                  <div className="font-mono text-[10.5px] text-muted-foreground">{r.defined_by ? short(r.defined_by) : r.kind}</div>
                </TableCell>
                <TableCell className="whitespace-normal">
                  {r.doc || <span className="text-muted-foreground">no text</span>}
                  {r.limits.length > 0 && <div className="font-mono text-xs text-muted-foreground">{r.limits.join(" · ")}</div>}
                  {trace[r.id]?.limit && <div className="text-xs text-muted-foreground">criterion: {trace[r.id].limit}</div>}
                </TableCell>
                <TableCell className="whitespace-normal">{r.satisfied_by.length ? <Refs ids={r.satisfied_by} /> : "—"}</TableCell>
                <TableCell className="whitespace-normal">{r.verified_by.length ? <Refs ids={r.verified_by} /> : "—"}</TableCell>
                <TableCell><Badge variant="outline" className={cn("font-mono text-[10px] uppercase", STATUS[r.status].cls)}>{STATUS[r.status].icon}{STATUS[r.status].label}</Badge></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <Empty>{rows.length ? "No requirements match this filter." : "No requirements in this model."}</Empty>}
    </div>
  )
}
