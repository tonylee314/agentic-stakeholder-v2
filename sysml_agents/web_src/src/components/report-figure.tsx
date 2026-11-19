import { useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { useApp } from "@/lib/app-context"
import { MAX_FIGURE_HEIGHT, renderFigureSpec, type FigureImages } from "@/components/diagram/figure"
import type { FigureBlock, ReportFigure } from "@/types"

/** The diagram in the Diagrams tab that shows the same thing as each figure: its type and the name shown to the reader. */
interface Target { type: string; name: string }
const VIEW: Record<string, Target> = {
  package: { type: "pkg", name: "Package diagram" },
  context: { type: "uc", name: "Use case diagram" },
  modes: { type: "stm", name: "State machine diagram" },
  steps: { type: "act", name: "Activity diagram" },
  trace: { type: "req", name: "Requirement diagram" },
  parts: { type: "bdd", name: "Block definition diagram" },
  connections: { type: "ibd", name: "Internal block diagram" },
  flows: { type: "ibd", name: "Internal block diagram" },          // item flows are drawn on the IBD
  equations: { type: "par", name: "Parametric diagram" },
}

/** One finished drawing per figure and column width, so switching tabs or the audience back and forth does not draw again. */
const drawn = new WeakMap<object, Map<number, Promise<FigureImages>>>()
export function drawFigure(f: ReportFigure, target: number): Promise<FigureImages> {
  if (!f.spec) return Promise.reject(new Error("no figure to draw"))
  let m = drawn.get(f.spec)
  if (!m) drawn.set(f.spec, (m = new Map()))
  let p = m.get(target)
  if (!p) {
    p = renderFigureSpec(f.spec, target)
    p.catch(() => m.delete(target))
    m.set(target, p)
  }
  return p
}

/** A column width in 40 px steps, so a small resize does not draw the figure again. */
export const bucket = (w: number) => Math.max(160, Math.min(720, Math.floor(w / 40) * 40))
/** The content width of the sheet (7 in at 96 px) as a column width, used when the Word file draws figures that were never shown. */
export const SHEET_TARGET = bucket(672)

type State = { status: "wait" } | { status: "done"; img: FigureImages } | { status: "fail" }

/** A report figure: the backend's diagram spec laid out and drawn once like a Diagrams tab diagram (no pan, zoom or selection) and shown as a picture. */
export function ReportFigureView({ block, figure }: { block: FigureBlock; figure: ReportFigure }) {
  const { openDiagram } = useApp()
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
    openDiagram(v.type)
    requestAnimationFrame(() => document.querySelector(".report-body")?.scrollIntoView({ block: "start", behavior: "smooth" }))
  }
  const img = state.status === "done" ? state.img : null
  const pic = (src: string, cls: string) => (
    <img src={src} alt={block.alt} data-font-px={img ? img.fontPx.toFixed(1) : undefined} data-direction={img?.direction} data-floored={img?.floored ? "true" : undefined} data-tries={img?.tries}
      width={img?.width} height={img?.height}
      style={{ width: img?.width, maxWidth: img?.floored ? "none" : "100%", height: "auto", maxHeight: MAX_FIGURE_HEIGHT }} className={cls} />
  )
  return (
    <figure className="report-figure">
      <div ref={box} className="min-w-0">
        {img && (
          <div className="fig-frame inline-block max-w-full overflow-x-auto align-top">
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
            Open this view<span className="sr-only"> of Figure {block.n} in the Diagrams tab, {view.name}</span>
          </Button>
        </div>
      )}
    </figure>
  )
}
