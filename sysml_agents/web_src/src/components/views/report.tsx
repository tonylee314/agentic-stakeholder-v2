import { useEffect, useState, type CSSProperties } from "react"
import { ArrowUp, ChevronDown, ChevronRight, FileText, Loader2, Printer, Upload, ZoomIn, ZoomOut } from "lucide-react"
import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Skeleton } from "@/components/ui/skeleton"
import { Notice } from "@/components/bits"
import { ReportFigureView, SHEET_TARGET, drawFigure } from "@/components/report-figure"
import vtLogo from "@/assets/vt_logo.png"
import type { ReportState } from "@/hooks/use-report"
import { renderInline, store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import katex from "katex"
import "katex/dist/katex.min.css"
import type { EquationBlock, KeyPointsBlock, ListBlock, Report, ReportBlock, ReportSection, TableBlock, TextBlock } from "@/types"

const secId = (id: string) => `report-sec-${id}`

/** Inline Markdown from the report (emphasis, code) as safe HTML; raw HTML in the text shows as text. */
const Md = ({ text }: { text: string }) => <span className="md-inline" dangerouslySetInnerHTML={{ __html: renderInline(text) }} />

/** Text the model wrote carries this label, as in the Markdown export. Template and static text carry none. */
const WrittenBy = () => <> <span className="whitespace-nowrap font-mono text-xs not-italic text-muted-foreground">(written by the model)</span></>

// ---------------------------------------------------------------- blocks

function TextView({ b }: { b: TextBlock }) {
  const model = b.prov === "model"
  // The backend writes a model heading such as "Questions for the model author:" plain, and its list items in italics.
  const italic = model && b.field !== "questions"
  return <p className={italic ? "italic" : undefined}><Md text={b.text} />{model && <WrittenBy />}</p>
}

function ListView({ b, before }: { b: ListBlock; before?: ReportBlock }) {
  const model = b.prov === "model"
  const labelled = model && !(before?.type === "text" && before.prov === "model")   // a model heading just before it already says so
  return (
    <ul className={model ? "italic" : undefined}>
      {b.items.map((it, i) => (
        <li key={i}><Md text={it} />{labelled && i === b.items.length - 1 && <WrittenBy />}</li>
      ))}
    </ul>
  )
}

/** A display equation, set apart and numbered at the right as in a paper, then what each symbol and number stands for. */
function EquationView({ b }: { b: EquationBlock }) {
  const html = b.latex ? katex.renderToString(b.latex, { displayMode: true, throwOnError: false, output: "htmlAndMathml" }) : ""
  const sym = (s: string) => /^[\d.]+$/.test(s) ? s : katex.renderToString(`\\mathit{${s.replace(/_/g, "\\_")}}`, { throwOnError: false })
  return (
    <div className="report-equation" role="group" aria-label={`Equation ${b.n}: ${b.unicode || b.source}`}>
      <div className="report-equation-row">
        {html ? <div className="report-equation-math" dangerouslySetInnerHTML={{ __html: html }} />
          : <code className="report-equation-math">{b.source}</code>}
        <span className="report-equation-n">({b.n})</span>
      </div>
      {b.where.length > 0 && (
        <div className="report-equation-where">
          <p>where</p>
          <ul>
            {b.where.map((w, i) => (
              <li key={i}><span dangerouslySetInnerHTML={{ __html: sym(w.symbol) }} />: {w.meaning}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

/** The shaded "Key points" box: the few facts a reader skims for before the prose. */
function KeyPointsView({ b }: { b: KeyPointsBlock }) {
  return (
    <aside className="report-keypoints" aria-label="Key points">
      <p className="report-keypoints-label">Key points</p>
      <ul>{b.items.map((it, i) => <li key={i}><Md text={it} /></li>)}</ul>
    </aside>
  )
}

function SheetTable({ b, title }: { b: TableBlock; title: string }) {
  return (
    <>
      {b.tables.map((t, ti) => (
        <div key={ti} data-slot="table-container" className="sheet-table-scroll">
          <table aria-label={b.tables.length > 1 ? `${title}, part ${ti + 1}` : title}>
            <thead>
              <tr>{t.columns.map((c, i) => <th key={i} scope="col">{c}</th>)}</tr>
            </thead>
            <tbody>
              {t.rows.map((r, ri) => (
                <tr key={ri}>{t.columns.map((_, ci) => <td key={ci}>{r[ci] ?? ""}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </>
  )
}

/** A table inside a body section (the Terms table of the executive summary): always open, so a reader sees it at once. */
function InlineTable({ b }: { b: TableBlock }) {
  return (
    <div className="report-panel">
      <h4>{b.title}</h4>
      <SheetTable b={b} title={b.title} />
    </div>
  )
}

function TablePanel({ b }: { b: TableBlock }) {
  const [open, setOpen] = useState(false)
  const title = b.letter ? `Table ${b.letter}. ${b.title}` : b.title
  return (
    <Collapsible open={open} onOpenChange={setOpen} className="report-panel">
      <h4>
        <CollapsibleTrigger className="group flex w-full items-center gap-2 py-1.5 text-left font-[inherit] hover:opacity-80">
          <ChevronRight aria-hidden className="size-4 shrink-0 transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90 print:hidden" />
          <span className="min-w-0 [overflow-wrap:anywhere]">{title}</span>
        </CollapsibleTrigger>
      </h4>
      <CollapsibleContent keepMounted className="report-fold">
        <SheetTable b={b} title={title} />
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
        if (b.type === "keypoints") return <KeyPointsView key={i} b={b} />
        if (b.type === "equation") return <EquationView key={i} b={b} />
        if (b.type === "table") return <InlineTable key={i} b={b} />
        if (b.type === "figure") {
          const f = report.figures[b.kind]
          return f?.available && f.spec ? <ReportFigureView key={i} block={b} figure={f} /> : null
        }
        return null
      })}
    </>
  )
}

function Appendix({ section }: { section: ReportSection }) {
  return (
    <section id={secId(section.id)} tabIndex={-1} aria-labelledby={`${secId(section.id)}-h`} className="report-section report-appendix scroll-mt-20">
      <h3 id={`${secId(section.id)}-h`}>Reference appendix</h3>
      {section.blocks.map((b, i) => b.type === "table" ? <TablePanel key={i} b={b} /> : null)}
    </section>
  )
}

// ---------------------------------------------------------------- toolbar and contents

const fileBase = (report: Report) => report.header.file.replace(/\.[^.]+$/, "").replace(/[^A-Za-z0-9._-]+/g, "_") || "model"

function save(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

/** The file name the server gave in Content-Disposition (plain or RFC 5987 form), or null. */
function dispositionName(h: string | null): string | null {
  if (!h) return null
  const star = /filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)/.exec(h)
  if (star) { try { return decodeURIComponent(star[1].trim()) } catch { /* fall through */ } }
  const plain = /filename\s*=\s*"?([^";]+)"?/.exec(h)
  return plain ? plain[1].trim() : null
}

/** The Word file: the server builds it, the browser supplies the same light PNGs the print view uses. */
async function downloadWord(report: Report) {
  const figures: Record<string, string> = {}
  for (const [kind, f] of Object.entries(report.figures)) {
    if (!f.available || !f.spec || f.n == null) continue
    figures[kind] = (await drawFigure(f, SHEET_TARGET)).light
  }
  const r = await fetch("/api/report/docx", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ key: report.header.analysis_key, role: report.role, figures }),
  })
  if (!r.ok) {
    let msg = r.statusText || `HTTP ${r.status}`
    try { msg = (await r.json()).detail || msg } catch { /* body was not JSON */ }
    throw new Error(msg)
  }
  const blob = await r.blob()
  save(blob, dispositionName(r.headers.get("Content-Disposition")) ?? `${fileBase(report)}_${report.role}.docx`)
}

function jump(id: string) {
  const el = document.getElementById(secId(id))
  if (!el) return
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
  el.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" })
  el.focus({ preventScroll: true })
}

interface TocItem { id: string; title: string }
const tocOf = (r: Report): TocItem[] => r.sections.map((s) => ({ id: s.id, title: s.appendix ? "Reference appendix" : `${s.number}. ${s.title}` }))

/** The page opens at 120% and the user can zoom from there. */
const ZOOM_DEFAULT = 1.2
const ZOOM_MIN = 0.6, ZOOM_MAX = 3, ZOOM_STEP = 0.1
const clampZoom = (z: number) => Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, Math.round(z * 100) / 100))

interface Zoom { value: number; step: (delta: number) => void; reset: () => void }

/** The zoom of the page: 120% until the user picks one (remembered in the browser); clicking the percentage goes back to 120%. */
function useZoom(): Zoom {
  const saved = Number(store("report-zoom"))
  const [value, setValue] = useState(saved >= ZOOM_MIN && saved <= ZOOM_MAX ? saved : ZOOM_DEFAULT)
  useEffect(() => { store("report-zoom", String(value)) }, [value])
  return { value, step: (d) => setValue((v) => clampZoom(v + d)), reset: () => setValue(ZOOM_DEFAULT) }
}

function ZoomControls({ zoom }: { zoom: Zoom }) {
  return (
    <div role="group" aria-label="Zoom the report page" className="flex items-center gap-1">
      <Button type="button" variant="outline" size="icon-sm" aria-label="Zoom out" disabled={zoom.value <= ZOOM_MIN} onClick={() => zoom.step(-ZOOM_STEP)}><ZoomOut /></Button>
      <Button type="button" variant="outline" size="sm" className="min-w-[4.5rem] font-mono text-xs"
        title="Back to 120%" onClick={zoom.reset}>
        {Math.round(zoom.value * 100)}%
      </Button>
      <Button type="button" variant="outline" size="icon-sm" aria-label="Zoom in" disabled={zoom.value >= ZOOM_MAX} onClick={() => zoom.step(ZOOM_STEP)}><ZoomIn /></Button>
    </div>
  )
}

function Toolbar({ report, toc, zoom }: { report: Report | null; toc: TocItem[]; zoom: Zoom }) {
  const [busy, setBusy] = useState(false)
  const [wordError, setWordError] = useState("")
  const word = async () => {
    if (!report || busy) return
    setBusy(true)
    setWordError("")
    try { await downloadWord(report) }
    catch (e) { setWordError((e as Error).message || "Unknown error.") }
    finally { setBusy(false) }
  }
  return (
    <div data-no-print className="mb-6 flex flex-wrap items-center gap-2">
      <DropdownMenu>
        <DropdownMenuTrigger render={<Button type="button" variant="outline" size="sm" disabled={!report || busy} aria-busy={busy} />}>
          {busy ? <Loader2 data-icon="inline-start" className="animate-spin" /> : <Upload data-icon="inline-start" />}
          {busy ? "Building Word file" : "Export"}
          {!busy && <ChevronDown data-icon="inline-end" />}
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          <DropdownMenuItem onClick={word}><FileText />Download as Word</DropdownMenuItem>
          <DropdownMenuItem onClick={() => window.print()}><Printer />Print / save as PDF</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      {wordError && <p role="alert" className="basis-full text-sm text-destructive">The Word file could not be built. {wordError}</p>}
      <div className="ml-auto"><ZoomControls zoom={zoom} /></div>
      {report && toc.length > 0 && (
        <label className="relative flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground @3xl:hidden">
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
  const noteLine = report.trust?.notes_present ? h.line : ""
  const title = h.title || `${h.model_name} System Model`
  return (
    <>
      <PrintHeader title={title} role={h.role} />
      {typeof err === "string" && err && <Notice tone="warning">{err}</Notice>}
      <div className="sheet">
        <header className="sheet-title">
          <img src={vtLogo} alt="Virginia Tech" width={148} height={28} className="sheet-logo" />
          <h2>{title}</h2>
          {h.subtitle && <p className="sheet-subtitle">{h.subtitle}</p>}
          {h.role_line && <p>{h.role_line}</p>}
          {h.meta_line && <p>{h.meta_line}</p>}
          {noteLine && <p>{noteLine}</p>}
        </header>
        {report.sections.map((s) => s.appendix ? <Appendix key={s.id} section={s} /> : (
          <section key={s.id} id={secId(s.id)} tabIndex={-1} aria-labelledby={`${secId(s.id)}-h`} className="report-section scroll-mt-20">
            <h3 id={`${secId(s.id)}-h`}>{s.number}. {s.title}</h3>
            <Blocks section={s} report={report} />
          </section>
        ))}
      </div>
    </>
  )
}

/** The running page header and the page numbers are CSS page margin boxes. They cannot read the page, so the text goes into an
 *  @page rule here. Page 1 has no running header (the logo is in the title block). The rule only exists while a report is shown. */
function PrintHeader({ title, role }: { title: string; role: string }) {
  const q = (t: string) => JSON.stringify(t.replace(/[\r\n]+/g, " "))
  const css = `@page { @top-left { content: ""; background: url("${vtLogo}") no-repeat left center / 1.54in 0.29in; width: 1.54in; }
    @top-right { content: ${q(title)} "\\A" ${q(role)}; white-space: pre; text-align: right; font: 10pt "Times New Roman", Times, serif; color: #000; line-height: 1.15; vertical-align: middle; }
    @bottom-right { content: "Page " counter(page) " of " counter(pages); font: bold 10pt "Times New Roman", Times, serif; color: #000; } }
@page :first { @top-left { content: none; background: none; } @top-right { content: none; } }`
  return <style data-no-print>{css}</style>
}

/** The report scrolls the whole page, so this button follows the window scroll (the side panel has its own). */
function BackToTop() {
  const [shown, setShown] = useState(false)
  useEffect(() => {
    const onScroll = () => setShown(window.scrollY > 480)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])
  if (!shown) return null
  return (
    <div data-no-print className="pointer-events-none fixed bottom-5 right-5 z-20">
      <Button type="button" size="sm" className="pointer-events-auto shadow-md" aria-label="Back to the top of the report"
        onClick={() => window.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" })}>
        <ArrowUp data-icon="inline-start" />Back to top
      </Button>
    </div>
  )
}

export function ReportView({ state, audience, onRetry }: { state: ReportState; audience: string; onRetry: () => void }) {
  const report = state.status === "ready" ? state.report : null
  const toc = report ? tocOf(report) : []
  const zoom = useZoom()
  return (
    <div className="@container">
      <BackToTop />
      <Toolbar report={report} toc={toc} zoom={zoom} />
      <div className="report-grid grid gap-6 @3xl:grid-cols-[11rem_minmax(0,1fr)]">
        {report && <Contents toc={toc} />}
        <article id="report-print" style={{ "--sheet-zoom": zoom.value } as CSSProperties}
          className={cn("min-w-0 pb-8", !report && "@3xl:col-span-2")} aria-label="Final report">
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
