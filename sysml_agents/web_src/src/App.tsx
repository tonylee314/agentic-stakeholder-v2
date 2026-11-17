import { useEffect, useRef, useState, type CSSProperties } from "react"
import { ArrowUp } from "lucide-react"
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
import { BehaviorView, PackagesView, SourceView } from "@/components/views/behavior-packages-source"
import { OverviewView } from "@/components/views/overview"
import { ReportView } from "@/components/views/report"
import { RequirementsView } from "@/components/views/requirements"
import { StructureView } from "@/components/views/structure"
import { useAnalysis } from "@/hooks/use-analysis"
import { useGuide, type Guide as GuideState } from "@/hooks/use-guide"
import { useReport } from "@/hooks/use-report"
import { AppContext } from "@/lib/app-context"
import { agentStates } from "@/lib/agent-state"
import { AGENT_STYLE, store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { Final } from "@/types"

const TABS = [
  { key: "overview", name: "Overview" },
  { key: "structure", name: "Structure", agent: "structure" },
  { key: "requirements", name: "Requirements", agent: "requirements" },
  { key: "behavior", name: "Behavior", agent: "behavior" },
  { key: "packages", name: "Packages", agent: "packages" },
  { key: "source", name: "Source" },
  { key: "report", name: "Final report", final: true },     // last, and set apart: it is the deliverable
]

const SIDE_MIN = 320, SIDE_DEFAULT = 400
/** The side panel may take most of the screen, but the views keep at least 360px. */
const sideMax = () => Math.max(SIDE_MIN, Math.min(960, window.innerWidth - 40 - 12 - 360))
const clampSide = (w: number) => Math.min(sideMax(), Math.max(SIDE_MIN, w))

function Workspace({ final, guide }: { final: Final; guide: GuideState }) {
  const stats = final.index.stats
  const [mainTab, setMainTab] = useState("overview")
  const report = useReport(final.key, guide.role, mainTab === "report")   // one report per audience, kept while the user looks at other tabs
  const [sideTab, setSideTab] = useState("guide")
  const [selected, setSelected] = useState<string | null>(null)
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
    setSelected(id); setSideTab("inspect")
    if (matchMedia("(max-width: 1023px)").matches) document.getElementById("side-panel")?.scrollIntoView({ block: "start" })
  }
  const showSide = mainTab !== "report"           // the report gets the whole width; the side panel stays mounted so a quiz or chat in progress is kept
  return (
    <AppContext.Provider value={{ final, elements: final.index.elements, selected, select, setMainTab, setSideTab, guide }}>
      <div className={cn("print-flow grid gap-4 px-5 pb-8 pt-3", showSide ? "lg:grid-cols-[minmax(0,1fr)_0.75rem_var(--side-w)] lg:gap-0" : "lg:grid-cols-1")}
        style={{ "--side-w": `${sideW}px` } as CSSProperties}>
        <Card className="print-card min-w-0 gap-0 overflow-visible py-0">
          <Tabs value={mainTab} onValueChange={(v) => setMainTab(String(v))}>
            <TabsList data-no-print variant="line" className="h-auto group-data-horizontal/tabs:h-auto w-full flex-wrap justify-start gap-y-2 border-b px-2 pb-2 pt-2" aria-label="Model views">
              {TABS.map((t) => (
                <TabsTrigger key={t.key} value={t.key} className={cn("h-auto flex-none px-4 py-2.5", t.final && "tab-final")}>
                  {t.agent && <span className={cn("size-2", AGENT_STYLE[t.agent].bg)} />}
                  {t.name}
                  {t.agent && <span className="font-mono text-[10px] text-muted-foreground">{stats[t.agent]}</span>}
                </TabsTrigger>
              ))}
            </TabsList>
            <div className="report-body min-h-[560px] p-4">
              <TabsContent value="report">
                <ReportView state={report.state} audience={guide.persona.label} onRetry={() => report.retry(guide.role)} />
              </TabsContent>
              <TabsContent value="overview"><OverviewView /></TabsContent>
              <TabsContent value="structure"><StructureView /></TabsContent>
              <TabsContent value="requirements"><RequirementsView /></TabsContent>
              <TabsContent value="behavior"><BehaviorView /></TabsContent>
              <TabsContent value="packages"><PackagesView /></TabsContent>
              <TabsContent value="source"><SourceView /></TabsContent>
            </div>
          </Tabs>
        </Card>
        <div data-no-print className={showSide ? "contents" : "hidden"}><ResizeHandle width={sideW} min={SIDE_MIN} max={sideMax()} onChange={resize} onReset={() => resize(SIDE_DEFAULT)} /></div>
        <Card id="side-panel" data-no-print className={cn("min-w-0 gap-0 overflow-hidden py-0 lg:sticky lg:top-16 lg:max-h-[calc(100svh-5rem)]", !showSide && "hidden")}>
          <Tabs value={sideTab} onValueChange={(v) => setSideTab(String(v))} className="min-h-0 flex-1">
            <TabsList variant="line" className="h-auto group-data-horizontal/tabs:h-auto w-full flex-wrap justify-start gap-y-2 border-b px-2 pb-2 pt-2" aria-label="Side panel">
              <TabsTrigger value="guide" className="h-auto px-3 py-2.5">Stakeholder guide</TabsTrigger>
              <TabsTrigger value="inspect" className="h-auto px-3 py-2.5">Inspector</TabsTrigger>
              <TabsTrigger value="quiz" className="h-auto px-3 py-2.5">Quiz</TabsTrigger>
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
  useEffect(() => { if (!a.final) setHasAnswers(false) }, [a.final])
  const analysing = a.phase === "running" || a.phase === "done"
  return (
    <div className="min-h-svh bg-background text-foreground">
      <Topbar filename={analysing ? a.filename : ""} hasWork={a.phase === "running" || hasAnswers || a.phase === "done"} onNew={a.reset}
        audience={a.final ? <AudienceMenu guide={guide} /> : undefined} />
      {!analysing ? (
        <Landing onStart={a.start} failure={a.phase === "error" ? a.error : undefined} onDismissFailure={() => { /* cleared when a new analysis starts */ }} />
      ) : (
        <>
          <AnalysisStatus key={a.final?.key ?? "running"} final={a.final} states={states} />
          {a.final ? <Workspace key={a.final.key} final={a.final} guide={guide} /> : (
            <div className="px-5 py-4"><Analyzing filename={a.filename} parsed={a.parsed} states={states} log={a.log} elapsed={a.elapsed} /></div>
          )}
        </>
      )}
    </div>
  )
}
