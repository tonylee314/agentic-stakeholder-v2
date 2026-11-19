import { useId, useMemo, useState } from "react"
import { ArrowRight, ChevronDown, ChevronRight, Compass, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Notice, Ref, Refs, SectionTitle, Severity } from "@/components/bits"
import { useApp } from "@/lib/app-context"
import { PILLARS, plain, plural, short } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { Finding, Json } from "@/types"

interface Step { summary: string; detail?: string; ids?: string[] }

/** A single row of small cards joined by arrows. Each card shows a short summary; clicking one opens its detail
 *  in a panel under the row (click again to close), so the row never reflows and never needs a second line. */
function StepRow({ steps, label, empty }: { steps: Step[]; label: string; empty: string }) {
  const [open, setOpen] = useState<number | null>(null)
  const panel = useId()
  if (!steps.length) return <p className="text-sm text-muted-foreground">{empty}</p>
  const cur = open === null ? null : steps[open]
  return (
    <div>
      <ol className="flex flex-wrap items-stretch gap-y-2">
        {steps.map((s, i) => (
          <li key={i} className="flex min-w-[8.5rem] flex-1 items-stretch">
            <button type="button" aria-expanded={open === i} aria-controls={panel} onClick={() => setOpen(open === i ? null : i)}
              className="press flex min-w-0 flex-1 flex-col gap-1 border border-input bg-card px-2.5 py-2 text-left hover:bg-muted/50 aria-expanded:border-highlight aria-expanded:bg-highlight/10">
              <span className="flex items-center justify-between font-mono text-[10.5px] font-semibold uppercase tracking-wider text-primary">
                {label} {i + 1}
                <ChevronDown aria-hidden className={cn("size-3.5 text-muted-foreground transition-transform duration-150 ease-out", open === i && "rotate-180")} />
              </span>
              <span className="line-clamp-2 text-[13px] leading-snug [overflow-wrap:anywhere]">{plain(s.summary)}</span>
            </button>
            {i < steps.length - 1 && <ArrowRight aria-hidden className="mx-1 size-4 shrink-0 self-center text-muted-foreground" />}
          </li>
        ))}
      </ol>
      <div id={panel} role="region" aria-label={cur ? `${label} ${open! + 1} detail` : undefined} hidden={!cur}>
        {cur && (
          <div className="rise mt-2 border bg-muted/30 p-3 text-sm">
            <div className="mb-1 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-primary">{label} {open! + 1}</div>
            <p>{plain(cur.summary)}</p>
            {cur.detail && <p className="mt-1 text-muted-foreground">{plain(cur.detail)}</p>}
            {!!cur.ids?.length && <div className="mt-1"><Refs ids={cur.ids} /></div>}
          </div>
        )}
      </div>
    </div>
  )
}


function FindingRow({ f }: { f: Finding }) {
  return (
    <div className="flex gap-3 border-b py-2.5 last:border-b-0">
      <Severity level={f.severity} />
      <div className="min-w-0 text-sm">
        {plain(f.text)}
        <span className="ml-2 font-mono text-[10.5px] text-muted-foreground">{f.source}</span>
        <div><Refs ids={f.ids} /></div>
      </div>
    </div>
  )
}

export function OverviewView() {
  const { final, elements, guide, setSideTab, sideHidden } = useApp()
  const syn: Json = final.synthesis.output ?? {}
  const soi: Json = syn.soi ?? {}
  const findings = useMemo(() => {
    const all: Finding[] = [
      ...((syn.cross_checks ?? []) as Finding[]).map((c) => ({ ...c, source: "synthesizer" })),
      ...final.views.rule_checks,
      ...PILLARS.flatMap((p) => (final.pillars[p.key].validated ? final.pillars[p.key].output.findings.map((f) => ({ ...f, source: p.key })) : [])),
    ]
    const order: Record<string, number> = { issue: 0, warning: 1, info: 2 }
    return all.sort((a, b) => (order[a.severity] ?? 3) - (order[b.severity] ?? 3))
  }, [final, syn.cross_checks])
  const groups = useMemo(() => {                    // one collapsible group per tag, most serious first
    const by = new Map<string, Finding[]>()
    for (const f of findings) by.set(f.severity, [...(by.get(f.severity) ?? []), f])
    return [...by.entries()]
  }, [findings])

  const story: Step[] = (syn.operational_story ?? []).map((s: Json) => ({ summary: s.text, ids: s.ids }))
  const path: Step[] = (syn.learning_path ?? []).map((s: Json) => ({ summary: s.title, detail: s.why, ids: s.ids }))
  return (
    <div className="flex flex-col gap-4">
      {!final.synthesis.validated && <Notice tone="warning">The synthesis did not pass its checks; treat it with care.</Notice>}
      <section className="border p-4" aria-label="Overview, how it operates and findings">
        <div className="flex gap-4">
          <div className="grid size-11 shrink-0 place-items-center bg-primary/10 font-mono text-xs font-semibold text-primary">SOI</div>
          <div className="min-w-0 [overflow-wrap:anywhere]">
            <h2 className="flex flex-wrap items-center gap-2 text-xl font-semibold tracking-tight">
              {soi.name || short(soi.id) || "System of interest"}
              {elements[soi.id] && <Ref id={soi.id} label={elements[soi.id].kind} />}
            </h2>
            <p className="text-sm text-muted-foreground">{plain(soi.purpose)}</p>
            <p className="mt-2 text-sm">{plain(syn.overview)}</p>
          </div>
          <div className="ml-auto flex shrink-0 flex-col items-end gap-1 self-start">
            <Button type="button" variant="outline" size="sm" disabled={guide.busy || sideHidden} title={sideHidden ? "The side panel is hidden" : undefined}
              className="border-highlight bg-highlight font-medium text-black hover:bg-highlight/85 hover:text-black dark:border-highlight dark:bg-highlight dark:hover:bg-highlight/85"
              onClick={() => { setSideTab("guide"); void guide.ask({}) }}>   {/* the answer appears in the Stakeholder guide */}
              {guide.busy ? <Loader2 className="animate-spin" data-icon="inline-start" /> : <Compass data-icon="inline-start" />}Orient me
            </Button>
            <span className="max-w-[9rem] text-right text-[11px] leading-tight text-muted-foreground">for {guide.persona.label}</span>
          </div>
        </div>

        <SectionTitle>How it operates</SectionTitle>
        <StepRow steps={story} label="Step" empty="No story produced." />

        <SectionTitle>Findings ({findings.length})</SectionTitle>
        <div className="flex flex-col gap-2">
          {!findings.length && <p className="text-sm text-muted-foreground">No findings.</p>}
          {groups.map(([level, items]) => (
            <Collapsible key={level} className="border">
              <CollapsibleTrigger className="group flex w-full items-center gap-2 px-3 py-2.5 text-left text-sm hover:bg-muted/50">
                <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90" />
                <Severity level={level} />
                <span className="font-mono text-xs text-muted-foreground">{plural(items.length, "finding")}</span>
              </CollapsibleTrigger>
              <CollapsibleContent className="border-t px-3">
                {items.map((f, i) => <FindingRow key={i} f={f} />)}
              </CollapsibleContent>
            </Collapsible>
          ))}
        </div>
      </section>

      <section className="border p-4 [&>h3:first-child]:mt-0" aria-label="Key elements, learning path and glossary">
        <SectionTitle>Key elements</SectionTitle>
        {(syn.key_elements ?? []).length ? <div><Refs ids={syn.key_elements} /></div> : <p className="text-sm text-muted-foreground">None listed.</p>}

        <SectionTitle>Learning path</SectionTitle>
        <StepRow steps={path} label="Step" empty="No learning path produced." />

        {(syn.glossary ?? []).length > 0 && (
          <>
            <SectionTitle>Glossary</SectionTitle>
            <Collapsible className="border">
              <CollapsibleTrigger className="group w-full px-4 py-2.5 text-left text-sm hover:bg-muted/50">
                {plural(syn.glossary.length, "term")} <span className="text-xs text-muted-foreground group-data-[panel-open]:hidden">· show</span>
              </CollapsibleTrigger>
              <CollapsibleContent className="border-t px-4 py-3">
                <dl className={cn("grid grid-cols-[minmax(0,10rem)_minmax(0,1fr)] gap-x-4 gap-y-2 text-sm [overflow-wrap:anywhere]")}>
                  {syn.glossary.map((g: Json) => (<><dt key={g.term} className="font-medium">{g.term}</dt><dd className="text-muted-foreground">{plain(g.definition)}</dd></>))}
                </dl>
              </CollapsibleContent>
            </Collapsible>
          </>
        )}
      </section>
    </div>
  )
}
