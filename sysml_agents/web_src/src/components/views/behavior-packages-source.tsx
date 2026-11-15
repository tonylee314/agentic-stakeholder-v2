import { useEffect, useRef } from "react"
import { ChevronRight } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Legend, Ref, Refs, SectionTitle, UnvalidatedBanner } from "@/components/bits"
import { Graph } from "@/components/graph"
import { useApp } from "@/lib/app-context"
import { cn } from "@/lib/utils"
import type { Json, TreeNode } from "@/types"

export function BehaviorView() {
  const { final, selected, select } = useApp()
  const d = final.pillars.behavior.output.details ?? {}
  return (
    <div>
      <UnvalidatedBanner pillar="behavior" />
      {(d.scenario ?? []).length > 0 && (
        <>
          <h3 className="mb-3 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground after:h-px after:flex-1 after:bg-border">Operational scenario</h3>
          <ol className="flex flex-col">
            {(d.scenario as Json[]).map((s, i) => (
              <li key={i} className="relative pb-4 pl-10 text-sm">
                <span className="absolute left-0 top-0 grid size-6 place-items-center bg-primary/10 font-mono text-[11px] font-semibold text-primary">{i + 1}</span>
                {s.text}<div><Refs ids={s.ids} /></div>
              </li>
            ))}
          </ol>
        </>
      )}
      <SectionTitle>States, activities and use cases</SectionTitle>
      <Graph elements={final.views.behavior} layout="dagre" selected={selected} onSelect={select} />
      <Legend items={[{ label: "transition or succession (label = trigger [guard])", cls: "text-pillar-behavior" }]} />
    </div>
  )
}

function Node({ n, purpose }: { n: TreeNode; purpose: Record<string, string> }) {
  const { select } = useApp()
  const label = (
    <>
      <Button type="button" variant="ghost" size="xs" className="h-auto min-h-6 max-w-full whitespace-normal break-all px-1.5 text-left font-medium" onClick={() => select(n.id)}>{n.name}</Button>
      <span className="font-mono text-[10.5px] text-muted-foreground">{n.kind}</span>
      {purpose[n.id] && <span className="text-xs text-muted-foreground"> — {purpose[n.id]}</span>}
    </>
  )
  if (!n.children?.length) return <li className="pl-5">{label}</li>
  return (
    <li>
      <Collapsible defaultOpen={n.kind === "package"}>
        <div className="flex flex-wrap items-center">
          <CollapsibleTrigger className="group grid size-5 place-items-center text-muted-foreground" aria-label={`Expand or collapse ${n.name}`}>
            <ChevronRight className="size-3.5 transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90" />
          </CollapsibleTrigger>
          {label}
        </div>
        <CollapsibleContent>
          <ul className="ml-2.5 border-l pl-2.5">{n.children.map((c) => <Node key={c.id} n={c} purpose={purpose} />)}</ul>
        </CollapsibleContent>
      </Collapsible>
    </li>
  )
}

export function PackagesView() {
  const { final } = useApp()
  const t = final.views.packages
  const d = final.pillars.packages.output.details ?? {}
  const purpose: Record<string, string> = Object.fromEntries(((d.tree ?? []) as Json[]).map((x) => [x.id, x.purpose]))
  return (
    <div>
      <UnvalidatedBanner pillar="packages" />
      <div className="grid gap-8 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Model tree</h3>
          {t.tree.length ? <ul className="text-sm">{t.tree.map((n) => <Node key={n.id} n={n} purpose={purpose} />)}</ul> : <p className="text-sm text-muted-foreground">No packages in this model.</p>}
        </div>
        <div>
          {(d.reading_order ?? []).length > 0 && (
            <>
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Suggested reading order</h3>
              <ol className="list-decimal pl-5 text-sm">{(d.reading_order as string[]).map((i) => <li key={i}><Ref id={i} /></li>)}</ol>
            </>
          )}
          <SectionTitle>Imports and dependencies</SectionTitle>
          {t.imports.length ? t.imports.map((i, k) => (
            <div key={k} className="text-sm"><Ref id={i.from} /> → {i.resolved ? <Ref id={i.to} /> : <><code className="break-all text-xs">{i.to}</code> <span className="text-xs text-muted-foreground">(library)</span></>}</div>
          )) : <p className="text-sm text-muted-foreground">None.</p>}
        </div>
      </div>
    </div>
  )
}

export function SourceView() {
  const { final, elements, selected } = useApp()
  const line = selected ? elements[selected]?.line : undefined
  const hl = useRef<HTMLSpanElement>(null)
  useEffect(() => { hl.current?.scrollIntoView({ block: "center" }) }, [line])
  return (
    <pre className="overflow-x-auto border bg-muted/40 py-2 font-mono text-[12.5px] leading-relaxed">
      {final.source.split("\n").map((l, i) => (
        <span key={i} ref={line === i + 1 ? hl : undefined} className={cn("block whitespace-pre pr-3", line === i + 1 && "bg-highlight/15")}>
          <span className="mr-3 inline-block w-11 select-none border-r pr-3 text-right text-muted-foreground">{i + 1}</span>{l || " "}
        </span>
      ))}
    </pre>
  )
}
