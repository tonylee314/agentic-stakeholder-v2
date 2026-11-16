import { useState } from "react"
import { ChevronDown, ChevronRight, Download, Loader2, Printer } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Notice } from "@/components/bits"
import { ReportFigureView } from "@/components/report-figure"
import type { ReportState } from "@/hooks/use-report"
import { renderInline } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { ListBlock, Report, ReportBlock, ReportSection, TableBlock, TextBlock } from "@/types"

const secId = (id: string) => `report-sec-${id}`
/** The reading column: about 75 characters to a line at the document's text size. */
const COLUMN = "max-w-[40rem]"
const PARA = cn(COLUMN, "my-4 text-base leading-[1.7] [overflow-wrap:anywhere]")

/** Inline Markdown from the report (emphasis, code) as safe HTML; raw HTML in the text shows as text. */
const Md = ({ text }: { text: string }) => <span className="md-inline" dangerouslySetInnerHTML={{ __html: renderInline(text) }} />

/** Text the model wrote carries this label, as in the Markdown export. Template and static text carry none. */
const WrittenBy = () => <> <span className="whitespace-nowrap font-mono text-xs not-italic text-muted-foreground">(written by the model)</span></>

// ---------------------------------------------------------------- blocks

function TextView({ b }: { b: TextBlock }) {
  const model = b.prov === "model"
  // The backend writes a model heading such as "Questions for the model author:" plain, and its list items in italics.
  const italic = model && b.field !== "questions"
  return <p className={cn(PARA, italic && "italic")}><Md text={b.text} />{model && <WrittenBy />}</p>
}

function ListView({ b, before }: { b: ListBlock; before?: ReportBlock }) {
  const model = b.prov === "model"
  const labelled = model && !(before?.type === "text" && before.prov === "model")   // a model heading just before it already says so
  return (
    <ul className={cn(COLUMN, "my-4 list-disc space-y-2 pl-6 text-base leading-[1.7] marker:text-muted-foreground [overflow-wrap:anywhere]", model && "italic")}>
      {b.items.map((it, i) => (
        <li key={i}><Md text={it} />{labelled && i === b.items.length - 1 && <WrittenBy />}</li>
      ))}
    </ul>
  )
}

const CELL = "min-w-[6.5rem] max-w-[26rem] whitespace-normal px-2 py-1.5 align-top text-[13px] leading-snug [overflow-wrap:anywhere]"

function TablePanel({ b }: { b: TableBlock }) {
  const [open, setOpen] = useState(false)
  const title = `Table ${b.letter}. ${b.title}`
  return (
    <Collapsible open={open} onOpenChange={setOpen} className="report-panel border">
      <h4 className="m-0 text-base font-medium">
        <CollapsibleTrigger className="group flex w-full items-center gap-2 px-3 py-2.5 text-left hover:bg-muted">
          <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90 print:hidden" />
          <span className="min-w-0 [overflow-wrap:anywhere]">{title}</span>
        </CollapsibleTrigger>
      </h4>
      <CollapsibleContent keepMounted className="report-fold border-t p-3">
        <div className="flex flex-col gap-4">
          {b.tables.map((t, ti) => (
            <Table key={ti} aria-label={b.tables.length > 1 ? `${title}, part ${ti + 1}` : title}>
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  {t.columns.map((c, i) => <TableHead key={i} className="h-auto whitespace-normal px-2 py-1.5 align-bottom text-xs [overflow-wrap:anywhere]">{c}</TableHead>)}
                </TableRow>
              </TableHeader>
              <TableBody>
                {t.rows.map((r, ri) => (
                  <TableRow key={ri} className="align-top">
                    {t.columns.map((_, ci) => <TableCell key={ci} className={CELL}>{r[ci] ?? ""}</TableCell>)}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ))}
        </div>
      </CollapsibleContent>
    </Collapsible>
  )
}

function Blocks({ section, report }: { section: ReportSection; report: Report }) {
  return (
    <>
      {section.blocks.map((b, i) => {
        if (b.type === "text") return <TextView key={i} b={b} />
        if (b.type === "list") return <ListView key={i} b={b} before={section.blocks[i - 1]} />
        if (b.type === "figure") {
          const f = report.figures[b.kind]
          return f?.available && f.elements.length ? <ReportFigureView key={i} block={b} figure={f} /> : null
        }
        return null
      })}
    </>
  )
}

function Appendix({ section }: { section: ReportSection }) {
  return (
    <section id={secId(section.id)} tabIndex={-1} aria-labelledby={`${secId(section.id)}-h`}
      className="report-section scroll-mt-28 border-t pt-8 outline-none lg:scroll-mt-20">
      <h3 id={`${secId(section.id)}-h`} className="mb-4 text-xl font-semibold tracking-tight">Reference appendix</h3>
      <div className="flex flex-col gap-2">
        {section.blocks.map((b, i) => b.type === "table" ? <TablePanel key={i} b={b} /> : null)}
      </div>
    </section>
  )
}

// ---------------------------------------------------------------- toolbar and contents

function download(report: Report) {
  const base = report.header.file.replace(/\.[^.]+$/, "").replace(/[^A-Za-z0-9._-]+/g, "_") || "model"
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
const tocOf = (r: Report): TocItem[] => r.sections.map((s) => ({ id: s.id, title: s.appendix ? "Reference appendix" : `${s.number}. ${s.title}` }))

function Toolbar({ report, toc }: { report: Report | null; toc: TocItem[] }) {
  return (
    <div data-no-print className="mb-6 flex flex-wrap items-center gap-2">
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
          <div className="text-xs text-muted-foreground">The text and tables come straight from the model file. The short written notes can take about a minute. You can use the other tabs meanwhile.</div>
        </div>
      </div>
      <Skeleton className="h-8 w-2/3" />
      <Skeleton className="h-24 w-full max-w-[40rem]" />
      <Skeleton className="h-40 w-full max-w-[46rem]" />
      <Skeleton className="h-24 w-full max-w-[40rem]" />
    </div>
  )
}

function Document({ report }: { report: Report }) {
  const h = report.header
  const err = report.checks.template_error
  return (
    <>
      <header className="mb-10">
        <h2 className="max-w-[46rem] text-2xl font-semibold leading-tight tracking-tight [overflow-wrap:anywhere]">Final report: {h.model_name} for the {h.audience}</h2>
        <p className="mt-2 max-w-[40rem] text-sm leading-relaxed text-muted-foreground [overflow-wrap:anywhere]">{h.line}</p>
      </header>
      {typeof err === "string" && err && <Notice tone="warning">{err}</Notice>}
      <div className="flex flex-col gap-12">
        {report.sections.map((s) => s.appendix ? <Appendix key={s.id} section={s} /> : (
          <section key={s.id} id={secId(s.id)} tabIndex={-1} aria-labelledby={`${secId(s.id)}-h`} className="report-section scroll-mt-28 outline-none lg:scroll-mt-20">
            <h3 id={`${secId(s.id)}-h`} className="max-w-[40rem] text-xl font-semibold leading-snug tracking-tight [overflow-wrap:anywhere]">{s.number}. {s.title}</h3>
            <Blocks section={s} report={report} />
          </section>
        ))}
      </div>
    </>
  )
}

export function ReportView({ state, audience, onRetry }: { state: ReportState; audience: string; onRetry: () => void }) {
  const report = state.status === "ready" ? state.report : null
  const toc = report ? tocOf(report) : []
  return (
    <div className="@container">
      <Toolbar report={report} toc={toc} />
      <div className="report-grid grid gap-8 @3xl:grid-cols-[11rem_minmax(0,1fr)]">
        {report && <Contents toc={toc} />}
        <article id="report-print" className={cn("min-w-0 pb-8", !report && "@3xl:col-span-2")} aria-label="Final report">
          {state.status === "loading" && <Loading audience={audience} />}
          {state.status === "error" && (
            <div role="alert">
              <Notice tone="destructive">The report for the {audience} could not be built. {state.error}</Notice>
              <Button type="button" variant="outline" size="sm" onClick={onRetry}>Retry</Button>
            </div>
          )}
          {report && <Document report={report} />}
        </article>
      </div>
    </div>
  )
}
