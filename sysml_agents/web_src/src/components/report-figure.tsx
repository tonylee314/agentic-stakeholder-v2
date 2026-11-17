import { useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { useApp } from "@/lib/app-context"
import { store } from "@/lib/sysml"
import { MAX_FIGURE_HEIGHT, renderFigure, type FigureImages } from "@/lib/static-figure"
import type { FigureBlock, ReportFigure } from "@/types"

/** The existing view that shows the same thing as each figure: the tab, the name shown to the reader, and the view inside the tab
 *  (the Structure and Requirements tabs hold several; `store` is the key those tabs read their choice from). */
interface Target { tab: string; name: string; sub?: { key: string; value: string; name: string } }
const STRUCT = (value: string, name: string) => ({ key: "structMode", value, name })
const VIEW: Record<string, Target> = {
  package: { tab: "packages", name: "Packages" },
  context: { tab: "behavior", name: "Behavior" },
  modes: { tab: "behavior", name: "Behavior" },
  steps: { tab: "behavior", name: "Behavior" },
  trace: { tab: "requirements", name: "Requirements", sub: { key: "reqMode", value: "graph", name: "Trace graph" } },
  parts: { tab: "structure", name: "Structure", sub: STRUCT("bdd", "Blocks (BDD)") },           // block definition diagram
  connections: { tab: "structure", name: "Structure", sub: STRUCT("ibd", "Internal structure (IBD)") },
  flows: { tab: "structure", name: "Structure", sub: STRUCT("ibd", "Internal structure (IBD)") },   // item flows are drawn on the IBD
  equations: { tab: "structure", name: "Structure", sub: STRUCT("param", "Parametrics") },
}

/** One finished drawing per figure, graph shape and column width, so switching tabs or the audience back and forth does not draw again. */
const drawn = new WeakMap<object, Map<string, Promise<FigureImages>>>()
export function drawFigure(f: ReportFigure, target: number): Promise<FigureImages> {
  let m = drawn.get(f.elements)
  if (!m) drawn.set(f.elements, (m = new Map()))
  const key = `${f.layout}:${target}`
  let p = m.get(key)
  if (!p) {
    p = renderFigure(f.elements, f.layout, target)
    p.catch(() => m.delete(key))
    m.set(key, p)
  }
  return p
}

/** A column width in 40 px steps, so a small resize does not draw the figure again. */
export const bucket = (w: number) => Math.max(160, Math.min(720, Math.floor(w / 40) * 40))
/** The content width of the sheet (7 in at 96 px) as a column width, used when the Word file draws figures that were never shown. */
export const SHEET_TARGET = bucket(672)

type State = { status: "wait" } | { status: "done"; img: FigureImages } | { status: "fail" }

/** A report figure: the backend's graph drawn once by Cytoscape (no pan, zoom or selection) and shown as a picture. */
export function ReportFigureView({ block, figure }: { block: FigureBlock; figure: ReportFigure }) {
  const { setMainTab } = useApp()
  const box = useRef<HTMLDivElement>(null)
  const [target, setTarget] = useState(0)
  const [state, setState] = useState<State>({ status: "wait" })

  useEffect(() => {                                   // follow the column width
    const el = box.current
    if (!el) return
    let t: ReturnType<typeof setTimeout> | undefined
    const read = () => { const w = el.clientWidth; if (w > 0) setTarget((old) => (old === bucket(w) ? old : bucket(w))) }
    read()
    const ro = new ResizeObserver(() => { clearTimeout(t); t = setTimeout(read, 150) })
    ro.observe(el)
    return () => { clearTimeout(t); ro.disconnect() }
  }, [])

  useEffect(() => {
    if (!target) return
    let live = true
    drawFigure(figure, target).then((img) => { if (live) setState({ status: "done", img }) }).catch(() => { if (live) setState({ status: "fail" }) })
    return () => { live = false }
  }, [figure, target])

  const view = VIEW[block.kind]
  const open = (v: Target) => {
    if (v.sub) store(v.sub.key, v.sub.value)             // the tab reads it when it opens
    setMainTab(v.tab)
    requestAnimationFrame(() => document.querySelector(".report-body")?.scrollIntoView({ block: "start", behavior: "smooth" }))
  }
  const img = state.status === "done" ? state.img : null
  const pic = (src: string, cls: string) => (
    <img src={src} alt={block.alt} data-font-px={img ? img.fontPx.toFixed(1) : undefined} data-layout={img?.layout} data-issues={img ? `${img.issues.labels}/${img.issues.hits}/${img.issues.crossings}/${img.issues.bend}` : undefined} width={img?.width} height={img?.height}
      style={{ width: img?.width, maxWidth: "100%", height: "auto", maxHeight: MAX_FIGURE_HEIGHT }} className={cls} />
  )
  return (
    <figure className="report-figure">
      <div ref={box} className="min-w-0">
        {img && (
          <div className="fig-frame inline-block max-w-full align-top">
            {pic(img.light, "fig-light")}
            {pic(img.dark, "fig-dark")}
          </div>
        )}
        {state.status === "wait" && <div role="status" className="border px-3 py-10 font-sans text-sm text-muted-foreground">Drawing the figure</div>}
        {state.status === "fail" && <div className="border px-3 py-6 font-sans text-sm text-muted-foreground">The figure could not be drawn. {block.alt}</div>}
      </div>
      <figcaption>Figure {block.n}: {block.caption}.</figcaption>
      {view && (
        <div data-no-print className="report-figure-link">
          <Button type="button" variant="link" size="xs" className="h-auto px-0 py-1 text-xs" onClick={() => open(view)}>
            Open this view<span className="sr-only"> of Figure {block.n} in the {view.name} tab{view.sub ? `, ${view.sub.name}` : ""}</span>
          </Button>
        </div>
      )}
    </figure>
  )
}
