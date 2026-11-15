import { Fragment, useState, type ReactNode } from "react"
import { Check, ChevronDown, ChevronRight, CircleHelp, Download, Loader2, Printer, TriangleAlert, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Notice, Ref, Refs } from "@/components/bits"
import type { ReportState } from "@/hooks/use-report"
import { plural } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { EmptyBlock, FactSummary, Prov, Report, ReportBlock, ReportSection, TableBlock, TextBlock } from "@/types"

const LABEL: Partial<Record<Prov, string>> = { model: "written by the model", synthesis: "from the model summary" }
const NEXT_SOURCES = new Set(["gap_list", "narrative.gap_note", "narrative.question"])
const secId = (id: string) => `report-sec-${id}`

/** Shown after the text of a block the model or the model summary wrote. Parser and static text carry no label. */
const ProvLabel = ({ prov }: { prov: Prov }) =>
  LABEL[prov] ? <> <span className="whitespace-nowrap font-mono text-[11px] not-italic text-muted-foreground">({LABEL[prov]})</span></> : null

// ---------------------------------------------------------------- header and trust block

type Tone = "ok" | "warn" | "bad" | "none" | "plain"
const TONE_ICON: Record<Tone, ReactNode> = {
  ok: <Check aria-hidden className="size-3.5 shrink-0 text-success" />,
  warn: <TriangleAlert aria-hidden className="size-3.5 shrink-0 text-warning" />,
  bad: <X aria-hidden className="size-3.5 shrink-0 text-destructive" />,
  none: <CircleHelp aria-hidden className="size-3.5 shrink-0 text-muted-foreground" />,
  plain: null,
}

/** "N of M claims supported", or "unavailable". Same rule as the Markdown export. */
function factPhrase(f: FactSummary | undefined): { tone: Tone; text: string } {
  if (!f || f.error || (f.fact_score == null && !Object.values(f.counts ?? {}).reduce((a, b) => a + b, 0))) return { tone: "none", text: "unavailable" }
  const c = f.counts
  const judged = (c.supported ?? 0) + (c.contradicted ?? 0) + (c.unsupported ?? 0)
  if (!judged) return { tone: "none", text: "no claims to check" }
  return { tone: (c.supported ?? 0) === judged ? "ok" : "warn", text: `${c.supported ?? 0} of ${judged} ${judged === 1 ? "claim" : "claims"} supported` }
}

function Fact({ label, tone, children }: { label: string; tone: Tone; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="font-mono text-[10.5px] uppercase tracking-wider text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 flex items-start gap-1.5 text-sm [overflow-wrap:anywhere]">
        {tone !== "plain" && <span className="mt-0.5">{TONE_ICON[tone]}</span>}
        <span className="min-w-0">{children}</span>
      </dd>
    </div>
  )
}

function ReportHeader({ report }: { report: Report }) {
  const h = report.header, t = h.trust, st = t.statements
  const total = st.parser + st.model + st.synthesis
  const failed = t.pillars_failed.length
  const nPillars = t.pillars_validated.length + failed
  const fact = factPhrase(t.fact_check)
  const hasSynthesisText = report.provenance.some((p) => p.prov === "synthesis")
  const syn = t.synthesis_check?.checked ? factPhrase(t.synthesis_check) : hasSynthesisText ? { tone: "none" as Tone, text: "unavailable" } : null
  return (
    <header className="mb-6 border p-4" aria-label="Report details">
      <h2 className="text-xl font-semibold tracking-tight [overflow-wrap:anywhere]">Final report: {h.model_name} for the {h.audience}</h2>
      <p className="mt-1 font-mono text-xs text-muted-foreground [overflow-wrap:anywhere]">
        source {h.source_sha256} · analysis {h.analysis_key} of {h.analysis_date} · report {h.report_date}
      </p>
      <p className="mt-2 text-sm [overflow-wrap:anywhere]"><span className="text-muted-foreground">Reader: </span>{h.reader_baseline}</p>
      <dl className="mt-4 grid gap-x-6 gap-y-3 border-t pt-4 sm:grid-cols-2 @3xl:grid-cols-3" aria-label="How far to trust this report">
        <Fact label="Pillars validated" tone={failed || !t.pillars_validated.length ? "bad" : "ok"}>
          {t.pillars_validated.length} of {nPillars}
          {t.pillars_validated.length > 0 && <span className="text-muted-foreground"> ({t.pillars_validated.join(", ")})</span>}
          {failed > 0 && <span> not validated: {t.pillars_failed.join(", ")}</span>}
        </Fact>
        <Fact label="Synthesis validated" tone={t.synthesis_validated ? "ok" : "bad"}>{t.synthesis_validated ? "yes" : "no"}</Fact>
        <Fact label="Fact check" tone={fact.tone}>
          {fact.text}{t.fact_check.claims_capped ? " (first 15 claims checked)" : ""}
        </Fact>
        {syn && <Fact label="Summary check" tone={syn.tone}>{syn.text}</Fact>}
        <Fact label="Parser warnings" tone={t.parser_warnings ? "warn" : "ok"}>
          {t.parser_warnings}
          {t.parser_warnings > 0 && <span className="text-muted-foreground"> (constructs the parser could not read are listed in the validation details)</span>}
        </Fact>
        <Fact label="Built from the model file" tone="plain">
          {st.parser} of {total} {total === 1 ? "statement" : "statements"}
        </Fact>
      </dl>
      <p className="mt-4 text-xs text-muted-foreground">Tables and counts come straight from the model file. Text marked <i>written by the model</i> was checked claim by claim.</p>
    </header>
  )
}

// ---------------------------------------------------------------- blocks

/** Ids on a table row, as Inspector buttons. Two show at first; the rest open on request. The column is left out of print. */
function RowRefs({ ids }: { ids: string[] }) {
  const [all, setAll] = useState(false)
  const shown = all ? ids : ids.slice(0, 2)
  return (
    <>
      {shown.map((i) => <Ref key={i} id={i} />)}
      {ids.length > 2 && (
        <Button type="button" variant="ghost" size="xs" aria-expanded={all} onClick={() => setAll(!all)} className="mt-1 h-auto min-h-5 py-0.5 text-[11px]">
          {all ? "show fewer" : `+${ids.length - 2} more`}
        </Button>
      )}
    </>
  )
}

const CELL = "min-w-[6.5rem] max-w-[28rem] whitespace-normal align-top [overflow-wrap:anywhere]"

function TableView({ b, label }: { b: TableBlock; label: string }) {
  const withIds = b.rows.some((r) => r.ids?.length)
  return (
    <div className="my-3 min-w-0">
      {b.caption && <p className="mb-1 text-xs text-muted-foreground">{b.caption}</p>}
      <Table aria-label={label}>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            {b.columns.map((c, i) => <TableHead key={i} className="h-auto whitespace-normal py-2 align-bottom text-xs [overflow-wrap:anywhere]">{c}</TableHead>)}
            {withIds && <TableHead className="h-auto whitespace-nowrap py-2 align-bottom text-xs print:hidden">Open in Inspector</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {b.rows.map((r, ri) => (
            <TableRow key={ri} className="align-top">
              {b.columns.map((_, ci) => <TableCell key={ci} className={CELL}>{r.cells[ci] ?? ""}</TableCell>)}
              {withIds && <TableCell className="min-w-36 max-w-[14rem] whitespace-normal align-top print:hidden">{r.ids?.length ? <RowRefs ids={r.ids} /> : null}</TableCell>}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

function TextView({ b }: { b: TextBlock }) {
  const written = b.prov === "model" || b.prov === "synthesis"
  return (
    <p className={cn("my-2 max-w-prose text-sm leading-relaxed [overflow-wrap:anywhere]", written && "italic")}>
      {written && b.ref ? `${b.ref}: ` : ""}{b.text}<ProvLabel prov={b.prov} />
    </p>
  )
}

const EmptyView = ({ b }: { b: EmptyBlock }) => <p className="my-2 text-sm text-muted-foreground [overflow-wrap:anywhere]">{b.text}</p>

/** The "next" section as the Markdown export lays it out: numbered actions with their gap notes under them, then bullet questions. */
function NextList({ run }: { run: TextBlock[] }) {
  const segs: { kind: "ol" | "ul"; items: { b: TextBlock; notes: TextBlock[] }[]; start: number }[] = []
  let n = 0
  for (const b of run) {
    const kind = b.source === "narrative.question" ? "ul" : "ol"
    let seg = segs[segs.length - 1]
    if (b.source === "narrative.gap_note" && seg?.kind === "ol" && seg.items.length) { seg.items[seg.items.length - 1].notes.push(b); continue }
    if (!seg || seg.kind !== kind) { seg = { kind, items: [], start: n + 1 }; segs.push(seg) }
    seg.items.push({ b, notes: [] })
    if (kind === "ol") n++
  }
  return (
    <>
      {segs.map((s, si) => {
        const items = s.items.map((it, ii) => (
          <li key={ii} className="my-1.5 text-sm leading-relaxed [overflow-wrap:anywhere]">
            <span className={cn(it.b.prov === "model" && "italic")}>{it.b.text}<ProvLabel prov={it.b.prov} /></span>
            {it.notes.map((nb, k) => <div key={k} className="mt-0.5 italic">{nb.text}<ProvLabel prov={nb.prov} /></div>)}
          </li>
        ))
        return s.kind === "ol"
          ? <ol key={si} start={s.start} className="my-2 max-w-prose list-decimal pl-5">{items}</ol>
          : <ul key={si} className="my-2 max-w-prose list-disc pl-5">{items}</ul>
      })}
    </>
  )
}

function Blocks({ section }: { section: ReportSection }) {
  const out: ReactNode[] = []
  const bs = section.blocks
  for (let i = 0; i < bs.length;) {
    const b = bs[i]
    if (section.id === "next" && b.type === "text" && NEXT_SOURCES.has(b.source ?? "")) {
      const run: TextBlock[] = []
      while (i < bs.length) { const c = bs[i]; if (c.type === "text" && NEXT_SOURCES.has(c.source ?? "")) { run.push(c); i++ } else break }
      out.push(<NextList key={`n${i}`} run={run} />)
      continue
    }
    out.push(<Block key={i} b={b} label={section.title} />)
    i++
  }
  return <>{out}</>
}

function Block({ b, label }: { b: ReportBlock; label: string }) {
  if (b.type === "table") return <TableView b={b} label={label} />
  if (b.type === "empty") return <EmptyView b={b} />
  return <TextView b={b} />
}

// ---------------------------------------------------------------- collapsed appendices

function Fold({ id, title, hint, children }: { id: string; title: string; hint: string; children: ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <section id={secId(id)} tabIndex={-1} className="report-section scroll-mt-28 lg:scroll-mt-20 border-t pt-4 outline-none">
      <Collapsible open={open} onOpenChange={setOpen}>
        <h3 className="m-0">
          <CollapsibleTrigger className="group flex w-full items-center gap-2 py-1 text-left text-lg font-semibold tracking-tight hover:text-primary">
            <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90 print:hidden" />
            {title}
            <span className="ml-1 font-sans text-xs font-normal text-muted-foreground print:hidden">{hint} · {open ? "hide" : "show"}</span>
          </CollapsibleTrigger>
        </h3>
        <CollapsibleContent keepMounted className="report-fold pt-2">{children}</CollapsibleContent>
      </Collapsible>
    </section>
  )
}

/** Claim verdicts as the Markdown export writes them, for example "2 supported". */
function verdicts(claims: Report["provenance"][number]["claims"]): string {
  const parts = ["supported", "contradicted", "unsupported", "irrelevant"].flatMap((v) => {
    const n = claims.filter((c) => c.verdict === v).length
    return n ? [`${n} ${v}`] : []
  })
  const flags = claims.flatMap((c) => c.flags ?? [])
  return (parts.join(", ") || "not checked") + (flags.length ? `; ${flags.join("; ")}` : "")
}

function Provenance({ report }: { report: Report }) {
  const titles = Object.fromEntries(report.sections.map((s) => [s.id, s.title]))
  const rows = report.provenance
  return (
    <Fold id="provenance" title="About this report" hint={plural(rows.length, "written statement")}>
      <p className="mb-2 max-w-prose text-sm text-muted-foreground">
        Every statement the model or the model summary wrote, with the elements it cites and what the claim check found.
      </p>
      {rows.length ? (
        <Table aria-label="About this report">
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              {["Section", "Text", "Elements", "Fact check"].map((c) => <TableHead key={c} className="h-auto whitespace-normal py-2 text-xs">{c}</TableHead>)}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((p, i) => (
              <TableRow key={i} className="align-top">
                <TableCell className={CELL}>{titles[p.section] ?? p.section}</TableCell>
                <TableCell className={cn(CELL, "max-w-[24rem]")}><span className="italic">{p.text}</span><ProvLabel prov={p.prov} /></TableCell>
                <TableCell className={cn(CELL, "max-w-[18rem]")}>{p.ids.length ? <Refs ids={p.ids} /> : "none"}</TableCell>
                <TableCell className={CELL}>{verdicts(p.claims)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <p className="text-sm text-muted-foreground">The model wrote nothing in this report.</p>}
    </Fold>
  )
}

function Glossary({ report }: { report: Report }) {
  if (!report.glossary.length) return null
  return (
    <Fold id="glossary" title="Terms used in this report" hint={plural(report.glossary.length, "term")}>
      <dl className="grid grid-cols-[minmax(0,10rem)_minmax(0,1fr)] gap-x-4 gap-y-2 text-sm [overflow-wrap:anywhere]">
        {report.glossary.map((g) => <Fragment key={g.term}><dt className="font-medium">{g.term}</dt><dd className="text-muted-foreground">{g.definition}</dd></Fragment>)}
      </dl>
    </Fold>
  )
}

// ---------------------------------------------------------------- toolbar and contents

function download(report: Report) {
  const base = report.header.model_name.replace(/\.[^.]+$/, "").replace(/[^A-Za-z0-9._-]+/g, "_") || "model"
  const url = URL.createObjectURL(new Blob([report.markdown], { type: "text/markdown;charset=utf-8" }))
  const a = document.createElement("a")
  a.href = url
  a.download = `${base}_${report.role}_report.md`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function jump(id: string) {
  const el = document.getElementById(secId(id))
  if (!el) return
  el.scrollIntoView({ block: "start" })
  el.focus({ preventScroll: true })
}

interface TocItem { id: string; title: string }

function Toolbar({ report, toc }: { report: Report | null; toc: TocItem[] }) {
  return (
    <div data-no-print className="mb-4 flex flex-wrap items-center gap-2">
      <Button type="button" variant="outline" size="sm" disabled={!report} onClick={() => report && download(report)}>
        <Download data-icon="inline-start" />Download Markdown
      </Button>
      <Button type="button" variant="outline" size="sm" disabled={!report} onClick={() => window.print()}>
        <Printer data-icon="inline-start" />Print / save as PDF
      </Button>
      {report && toc.length > 0 && (
        <label className="relative ml-auto flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground @3xl:hidden">
          <span className="whitespace-nowrap">Jump to</span>
          <span className="relative min-w-0">
            <select value="" onChange={(e) => { if (e.target.value) jump(e.target.value) }} aria-label="Jump to a section of the report"
              className="h-8 w-full max-w-[14rem] cursor-pointer appearance-none truncate border border-input bg-background py-0 pl-2.5 pr-7 text-sm text-foreground hover:bg-muted">
              <option value="" disabled>Choose a section</option>
              {toc.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
            </select>
            <ChevronDown aria-hidden className="pointer-events-none absolute right-2 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          </span>
        </label>
      )}
    </div>
  )
}

function Contents({ toc }: { toc: TocItem[] }) {
  return (
    <nav data-no-print aria-label="Report sections" className="hidden @3xl:block">
      <div className="sticky top-16 max-h-[calc(100svh-5rem)] overflow-y-auto p-1">
        <div className="mb-2 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-muted-foreground">On this page</div>
        <ul className="flex flex-col border-l">
          {toc.map((t) => (
            <li key={t.id}>
              <a href={`#${secId(t.id)}`} onClick={(e) => { e.preventDefault(); jump(t.id) }}
                className="block py-1 pl-3 text-[13px] leading-snug text-muted-foreground [overflow-wrap:anywhere] hover:text-foreground">
                {t.title}
              </a>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  )
}

// ---------------------------------------------------------------- the tab

function Loading({ audience }: { audience: string }) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-4">
      <div className="flex items-start gap-3">
        <Loader2 aria-hidden className="mt-0.5 size-4 shrink-0 animate-spin text-primary" />
        <div>
          <div className="text-sm font-medium">Building the report for the {audience}</div>
          <div className="text-xs text-muted-foreground">The tables come straight from the model file. The short written parts can take about a minute. You can use the other tabs meanwhile.</div>
        </div>
      </div>
      <Skeleton className="h-28 w-full" />
      <Skeleton className="h-5 w-1/3" />
      <Skeleton className="h-40 w-full" />
      <Skeleton className="h-5 w-1/4" />
      <Skeleton className="h-24 w-full" />
    </div>
  )
}

export function ReportView({ state, audience, onRetry }: { state: ReportState; audience: string; onRetry: () => void }) {
  const report = state.status === "ready" ? state.report : null
  const toc: TocItem[] = report ? [
    ...report.sections.map((s) => ({ id: s.id, title: s.title })),
    ...(report.glossary.length ? [{ id: "glossary", title: "Terms used in this report" }] : []),
    { id: "provenance", title: "About this report" },
  ] : []
  return (
    <div className="@container">
      <Toolbar report={report} toc={toc} />
      <div className="report-grid grid gap-6 @3xl:grid-cols-[11rem_minmax(0,1fr)]">
        {report && <Contents toc={toc} />}
        <article id="report-print" className={cn("min-w-0", !report && "@3xl:col-span-2")} aria-label="Final report">
          {state.status === "loading" && <Loading audience={audience} />}
          {state.status === "error" && (
            <div role="alert">
              <Notice tone="destructive">The report for the {audience} could not be built. {state.error}</Notice>
              <Button type="button" variant="outline" size="sm" onClick={onRetry}>Retry</Button>
            </div>
          )}
          {report && (
            <>
              <ReportHeader report={report} />
              <div className="flex flex-col gap-8">
                {report.sections.map((s) => (
                  <section key={s.id} id={secId(s.id)} tabIndex={-1} aria-labelledby={`${secId(s.id)}-h`} className="report-section scroll-mt-28 lg:scroll-mt-20 outline-none">
                    <h3 id={`${secId(s.id)}-h`} className="text-lg font-semibold tracking-tight [overflow-wrap:anywhere]">{s.title}</h3>
                    {s.purpose && <p className="mt-0.5 max-w-prose text-sm text-muted-foreground">{s.purpose}</p>}
                    <Blocks section={s} />
                  </section>
                ))}
                <Glossary report={report} />
                <Provenance report={report} />
              </div>
            </>
          )}
        </article>
      </div>
    </div>
  )
}

