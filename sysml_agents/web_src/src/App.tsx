import { Suspense, lazy, useEffect, useRef, useState, type CSSProperties } from "react"
import { ArrowUp, PanelRightClose, PanelRightOpen } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Analyzing } from "@/components/analyzing"
import { AudienceMenu } from "@/components/audience"
import { Landing } from "@/components/landing"
import { Quiz } from "@/components/quiz"
import { ResizeHandle } from "@/components/resize-handle"
import { Guide, Inspector } from "@/components/side"
import { Topbar } from "@/components/topbar"
import { AnalysisStatus } from "@/components/status-line"
import { OverviewView } from "@/components/views/overview"
import { ReportView } from "@/components/views/report"
import { SourceView } from "@/components/views/source"
import { useAnalysis } from "@/hooks/use-analysis"
import { useGuide, type Guide as GuideState } from "@/hooks/use-guide"
import { useReport } from "@/hooks/use-report"
import { AppContext } from "@/lib/app-context"
import { agentStates } from "@/lib/agent-state"
import { store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { Final } from "@/types"

// The Diagrams tab (renderer, shapes and ELK) is its own chunk, fetched when the tab first opens, so the first screen does not grow.
const DiagramsView = lazy(() => import("@/components/views/diagrams").then((m) => ({ default: m.DiagramsView })))

const TABS = [
  { key: "overview", name: "Overview" },
  { key: "diagrams", name: "Diagrams" },
  { key: "source", name: "Source" },
  { key: "report", name: "Final report", final: true },     // last, and set apart: it is the deliverable
]

const SIDE_MIN = 320, SIDE_DEFAULT = 400
/** The side panel may take most of the screen, but the views keep at least 360px. */
const sideMax = () => Math.max(SIDE_MIN, Math.min(960, window.innerWidth - 40 - 12 - 360))
const clampSide = (w: number) => Math.min(sideMax(), Math.max(SIDE_MIN, w))

function Workspace({ final, guide, sideHidden, setSideHidden }: { final: Final; guide: GuideState; sideHidden: boolean; setSideHidden: (v: boolean) => void }) {
  const [mainTab, setMainTab] = useState("overview")
  const report = useReport(final.key, guide.role, mainTab === "report")   // one report per audience, kept while the user looks at other tabs
  const [sideTab, setSideTab] = useState("guide")
  const [selected, setSelected] = useState<string | null>(null)
  const [diagramRequest, setDiagramRequest] = useState<{ type: string; n: number } | null>(null)
  const openDiagram = (type: string) => { setDiagramRequest({ type, n: Date.now() }); setMainTab("diagrams") }
  const goTab = (t: string) => { setDiagramRequest(null); setMainTab(t) }           // a request is for one opening of the Diagrams tab
  const sideScroll = useRef<HTMLDivElement>(null)
  const [sideScrolled, setSideScrolled] = useState(false)
  const [sideW, setSideW] = useState(() => clampSide(Number(store("side-width")) || SIDE_DEFAULT))
  const resize = (w: number) => { const v = clampSide(w); setSideW(v); store("side-width", String(Math.round(v))) }
  useEffect(() => {                       // a smaller window can leave a saved width too wide
    const fit = () => setSideW((w) => clampSide(w))
    window.addEventListener("resize", fit)
    return () => window.removeEventListener("resize", fit)
  }, [])
  const select = (id: string) => {
    setSelected(id)                       // recorded even while the panel is hidden, so the Inspector shows it when the panel comes back
    if (sideHidden) return                // a hidden panel is never opened by a click
    setSideTab("inspect")
    if (matchMedia("(max-width: 1023px)").matches) document.getElementById("side-panel")?.scrollIntoView({ block: "start" })
  }
  const onReport = mainTab === "report"
  const showSide = !onReport && !sideHidden       // the report gets the whole width; the side panel stays mounted (display none) so a quiz or chat in progress is kept
  return (
    <AppContext.Provider value={{ final, elements: final.index.elements, selected, select, setMainTab: goTab, openDiagram, diagramRequest, setSideTab, sideHidden, guide }}>
      <div className={cn("print-flow grid gap-4 px-5 pb-8 pt-3", showSide ? "lg:grid-cols-[minmax(0,1fr)_0.75rem_var(--side-w)] lg:gap-0" : "lg:grid-cols-1")}
        style={{ "--side-w": `${sideW}px` } as CSSProperties}>
        <Card className="print-card min-w-0 gap-0 overflow-visible py-0">
          <Tabs value={mainTab} onValueChange={(v) => goTab(String(v))}>
            <TabsList data-no-print variant="line" className="sticky top-14 z-20 h-auto group-data-horizontal/tabs:h-auto w-full flex-wrap justify-start gap-y-2 rounded-none border-b bg-card/95 px-2 pb-2 pt-2 backdrop-blur" aria-label="Model views">
              {TABS.map((t) => (
                <TabsTrigger key={t.key} value={t.key} className={cn("h-auto flex-none px-4 py-2.5", t.final && "tab-final")}>
                  {t.name}
                </TabsTrigger>
              ))}
            </TabsList>
            <div className="report-body min-h-[560px] p-4">
              <TabsContent value="report">
                <ReportView state={report.state} audience={guide.persona.label} onRetry={() => report.retry(guide.role)} />
              </TabsContent>
              <TabsContent value="overview"><OverviewView /></TabsContent>
              <TabsContent value="diagrams">
                <Suspense fallback={<p className="text-sm text-muted-foreground">Loading the diagrams…</p>}><DiagramsView key={diagramRequest?.n ?? 0} /></Suspense>
              </TabsContent>
              <TabsContent value="source"><SourceView /></TabsContent>
            </div>
          </Tabs>
        </Card>
        <div data-no-print className={showSide ? "contents" : "hidden"}><ResizeHandle width={sideW} min={SIDE_MIN} max={sideMax()} onChange={resize} onReset={() => resize(SIDE_DEFAULT)} /></div>
        {sideHidden && !onReport && (
          <Button type="button" variant="outline" size="icon" data-no-print onClick={() => setSideHidden(false)}
            aria-label="Show side panel" title="Show side panel (Ctrl+\)"
            className="fixed right-0 top-1/2 z-20 h-16 w-6 -translate-y-1/2 border-r-0 !border-brand !bg-brand !text-brand-foreground hover:!bg-brand/85 hover:!text-brand-foreground dark:!bg-brand dark:hover:!bg-brand/85">
            <PanelRightOpen />
          </Button>
        )}
        <Card id="side-panel" data-no-print inert={!showSide} aria-hidden={!showSide || undefined}
          className={cn("min-w-0 gap-0 overflow-hidden py-0 lg:sticky lg:top-16 lg:max-h-[calc(100svh-5rem)]", !showSide && "hidden")}>
          <Tabs value={sideTab} onValueChange={(v) => setSideTab(String(v))} className="min-h-0 flex-1">
            <TabsList variant="line" className="h-auto group-data-horizontal/tabs:h-auto w-full flex-wrap justify-start gap-y-2 border-b px-2 pb-2 pt-2" aria-label="Side panel">
              <TabsTrigger value="guide" className="h-auto px-3 py-2.5">Stakeholder guide</TabsTrigger>
              <TabsTrigger value="inspect" className="h-auto px-3 py-2.5">Inspector</TabsTrigger>
              <TabsTrigger value="quiz" className="h-auto px-3 py-2.5">Quiz</TabsTrigger>
              <Button type="button" variant="outline" size="sm" onClick={() => setSideHidden(true)} aria-label="Hide side panel" title="Hide side panel (Ctrl+\)" className="ml-auto self-center !border-brand !bg-brand !text-brand-foreground hover:!bg-brand/85 hover:!text-brand-foreground dark:!bg-brand dark:hover:!bg-brand/85">
                <PanelRightClose data-icon="inline-start" />Hide panel
              </Button>
            </TabsList>
            <div ref={sideScroll} onScroll={(e) => setSideScrolled(e.currentTarget.scrollTop > 240)}
              className="min-h-0 flex-1 overflow-y-auto overflow-x-hidden p-4 [overflow-wrap:anywhere]">
              <TabsContent value="guide"><Guide /></TabsContent>
              <TabsContent value="inspect"><Inspector /></TabsContent>
              <TabsContent value="quiz"><Quiz /></TabsContent>
              {sideScrolled && (
                <div className="pointer-events-none sticky bottom-0 flex justify-end pt-2">
                  <Button type="button" size="sm" className="pointer-events-auto shadow-md" aria-label="Back to the top of the panel"
                    onClick={() => sideScroll.current?.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" })}>
                    <ArrowUp data-icon="inline-start" />Back to top
                  </Button>
                </div>
              )}
            </div>
          </Tabs>
        </Card>
      </div>
    </AppContext.Provider>
  )
}

export default function App() {
  const a = useAnalysis()
  const states = agentStates(a.final, a.live, a.validator, a.synth)
  const guide = useGuide(a.final?.key ?? null)       // lives here so the top bar can choose the audience
  const [hasAnswers, setHasAnswers] = useState(false)
  const [sideHidden, setSideHiddenState] = useState(() => store("side-hidden") === "1")   // the researcher can hide the whole side panel; remembered
  const setSideHidden = (v: boolean) => { setSideHiddenState(v); store("side-hidden", v ? "1" : "0") }
  const hasFinal = !!a.final
  useEffect(() => {                       // Ctrl+\ toggles the panel, but never while typing
    if (!hasFinal) return
    const on = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || e.key !== "\\") return
      const t = e.target as HTMLElement | null
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return
      e.preventDefault()
      setSideHiddenState((h) => { store("side-hidden", h ? "0" : "1"); return !h })
    }
    window.addEventListener("keydown", on)
    return () => window.removeEventListener("keydown", on)
  }, [hasFinal])
  useEffect(() => { if (!a.final) setHasAnswers(false) }, [a.final])
  const analysing = a.phase === "running" || a.phase === "done"
  return (
    <div className="min-h-svh bg-background text-foreground">
      <Topbar filename={analysing ? a.filename : ""} hasWork={a.phase === "running" || hasAnswers || a.phase === "done"} onNew={a.reset}
        audience={a.final ? <AudienceMenu guide={guide} /> : undefined}
        side={a.final ? { hidden: sideHidden, toggle: () => setSideHidden(!sideHidden) } : undefined} />
      {!analysing ? (
        <Landing onStart={a.start} failure={a.phase === "error" ? a.error : undefined} onDismissFailure={() => { /* cleared when a new analysis starts */ }} />
      ) : (
        <>
          <AnalysisStatus key={a.final?.key ?? "running"} final={a.final} states={states} />
          {a.final ? <Workspace key={a.final.key} final={a.final} guide={guide} sideHidden={sideHidden} setSideHidden={setSideHidden} /> : (
            <div className="px-5 py-4"><Analyzing filename={a.filename} parsed={a.parsed} states={states} log={a.log} elapsed={a.elapsed} /></div>
          )}
        </>
      )}
    </div>
  )
}
