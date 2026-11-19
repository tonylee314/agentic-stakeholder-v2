// The diagram canvas: a Cameo-style frame with a name tab, pan with drag, zoom with the wheel, Fit and zoom buttons,
// selection that lights an element and its lines, a legend inside the frame, and PNG and SVG download.
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react"
import { Download, FileText, ImageDown, Maximize2, ZoomIn, ZoomOut } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { DiagramSpec } from "@/types"
import { fileSafe, pngBlob, saveBlob, svgBlob } from "./export"
import { layoutDiagram, type Laid, type PlacedNode } from "./layout"
import { ACCENT, Scene, frameHeader, type Sel } from "./Scene"

interface Props {
  spec: DiagramSpec
  /** The diagram name shown in the second bracket of the frame header. */
  title: string
  /** The element id the Inspector shows, so a selection made elsewhere is lit here too. */
  selectedRef: string | null
  onSelect: (ref: string) => void
  /** Open another diagram (a part's marker). */
  onOpenDiagram: (id: string) => void
}

interface View { x: number; y: number; k: number }
const MIN_K = 0.04
const MAX_K = 4
const clamp = (k: number) => Math.min(MAX_K, Math.max(MIN_K, k))

/** The spec without its documentation: the compartments of kind "doc" and the documentation notes. */
function withoutDoc(spec: DiagramSpec): DiagramSpec {
  const notes = new Set(spec.nodes.filter((n) => n.shape === "note" && n.id.startsWith("doc:")).map((n) => n.id))
  return {
    ...spec,
    nodes: spec.nodes.filter((n) => !notes.has(n.id)).map((n) => (n.compartments.some((c) => c.kind === "doc")
      ? { ...n, compartments: n.compartments.filter((c) => c.kind !== "doc") } : n)),
    edges: spec.edges.filter((e) => !notes.has(e.src) && !notes.has(e.dst)),
  }
}
const hasDoc = (spec: DiagramSpec) => spec.nodes.some((n) => n.compartments.some((c) => c.kind === "doc") || (n.shape === "note" && n.id.startsWith("doc:")))

export function DiagramView({ spec: full, title, selectedRef, onSelect, onOpenDiagram }: Props) {
  const [showDoc, setShowDoc] = useState(() => {
    try { return localStorage.getItem("dg:doc") !== "0" } catch { return true }
  })
  const docs = useMemo(() => hasDoc(full), [full])
  const spec = useMemo(() => (showDoc ? full : withoutDoc(full)), [full, showDoc])
  const toggleDoc = () => setShowDoc((v) => {
    try { localStorage.setItem("dg:doc", v ? "0" : "1") } catch { /* storage may be blocked */ }
    return !v
  })
  const header = frameHeader(spec, title)
  const [laid, setLaid] = useState<Laid | null>(null)
  const [failure, setFailure] = useState<string | null>(null)
  const [size, setSize] = useState({ w: 0, h: 0 })
  const [view, setView] = useState<View>({ x: 0, y: 0, k: 1 })
  const [sel, setSel] = useState<Sel | null>(null)
  const [dismissed, setDismissed] = useState<string | null>(null)
  const [exporting, setExporting] = useState<"svg" | "png" | null>(null)
  const [exportError, setExportError] = useState<string | null>(null)
  const host = useRef<HTMLDivElement>(null)
  const svg = useRef<SVGSVGElement>(null)
  const viewRef = useRef(view)
  const sizeRef = useRef(size)
  const dragged = useRef(false)
  const fittedFor = useRef<Laid | null>(null)
  useEffect(() => { viewRef.current = view }, [view])
  useEffect(() => { sizeRef.current = size }, [size])
  const accent = ACCENT[spec.frame.type] ?? "dg-acc-structure"

  // layout (ELK loads here, the first time any diagram is opened)
  useEffect(() => {
    let alive = true
    layoutDiagram(spec, header).then((l) => { if (alive) { setLaid(l); setFailure(null) } })
      .catch((e: unknown) => { if (alive) setFailure(e instanceof Error ? e.message : String(e)) })
    return () => { alive = false }
  }, [spec, header])

  // size of the canvas
  useEffect(() => {
    const el = host.current
    if (!el) return
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight }))
    ro.observe(el)
    setSize({ w: el.clientWidth, h: el.clientHeight })
    return () => ro.disconnect()
  }, [])

  const laidRef = useRef<Laid | null>(null)
  useEffect(() => { laidRef.current = laid }, [laid])
  /** Fit reads refs, so a button that was rendered before the last resize still fits to the current size. */
  const fit = useCallback(() => {
    const l = laidRef.current, s = sizeRef.current
    if (!l || !s.w) return
    const m = 20
    const k = clamp(Math.min((s.w - 2 * m) / l.width, (s.h - 2 * m) / l.height, 1.4))
    setView({ k, x: (s.w - l.width * k) / 2, y: (s.h - l.height * k) / 2 })
  }, [])
  useEffect(() => {
    if (laid && size.w && fittedFor.current !== laid) { fittedFor.current = laid; fit() }
  }, [laid, size.w, fit])
  // the canvas changed size (a window resize, the side panel): keep the picture centered the way it was
  const lastSize = useRef(size)
  useEffect(() => {
    const prev = lastSize.current
    lastSize.current = size
    if (!prev.w || !size.w || (prev.w === size.w && prev.h === size.h)) return
    setView((v) => ({ ...v, x: v.x + (size.w - prev.w) / 2, y: v.y + (size.h - prev.h) / 2 }))
  }, [size])

  const zoomAt = useCallback((factor: number, cx: number, cy: number) => {
    setView((v) => {
      const k = clamp(v.k * factor)
      const r = k / v.k
      return { k, x: cx - (cx - v.x) * r, y: cy - (cy - v.y) * r }
    })
  }, [])

  // wheel zoom needs a non-passive listener to stop the page from scrolling
  useEffect(() => {
    const el = host.current
    if (!el) return
    const onWheel = (e: WheelEvent) => {
      e.preventDefault()
      const r = el.getBoundingClientRect()
      const delta = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY
      zoomAt(Math.exp(-delta * (e.ctrlKey ? 0.01 : 0.0015)), e.clientX - r.left, e.clientY - r.top)
    }
    el.addEventListener("wheel", onWheel, { passive: false })
    return () => el.removeEventListener("wheel", onWheel)
  }, [zoomAt])

  // drag to pan, two fingers to pinch
  const pointers = useRef(new Map<number, { x: number; y: number }>())
  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0 && e.pointerType === "mouse") return
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY })
    dragged.current = false
    const start = { x: e.clientX, y: e.clientY }
    const move = (ev: PointerEvent) => {
      const prev = pointers.current.get(ev.pointerId)
      if (!prev) return
      const next = { x: ev.clientX, y: ev.clientY }
      if (pointers.current.size >= 2) {
        const [a, b] = [...pointers.current.values()]
        const d0 = Math.hypot(a.x - b.x, a.y - b.y)
        pointers.current.set(ev.pointerId, next)
        const [c, d] = [...pointers.current.values()]
        const d1 = Math.hypot(c.x - d.x, c.y - d.y)
        const r = host.current!.getBoundingClientRect()
        if (d0 > 0) zoomAt(d1 / d0, (c.x + d.x) / 2 - r.left, (c.y + d.y) / 2 - r.top)
        dragged.current = true
        return
      }
      pointers.current.set(ev.pointerId, next)
      if (!dragged.current && Math.hypot(next.x - start.x, next.y - start.y) < 4) return
      dragged.current = true
      setView((v) => ({ ...v, x: v.x + next.x - prev.x, y: v.y + next.y - prev.y }))
    }
    const up = (ev: PointerEvent) => {
      pointers.current.delete(ev.pointerId)
      if (!pointers.current.size) {
        window.removeEventListener("pointermove", move)
        window.removeEventListener("pointerup", up)
        window.removeEventListener("pointercancel", up)
        setTimeout(() => { dragged.current = false }, 0)
      }
    }
    window.addEventListener("pointermove", move)
    window.addEventListener("pointerup", up)
    window.addEventListener("pointercancel", up)
  }
  /** A drag that ends on an element is not a click on it. */
  const swallowClick = (e: React.MouseEvent) => { if (dragged.current) { e.stopPropagation(); e.preventDefault() } }

  // ---- selection ----
  const byId = useMemo(() => new Map((laid?.nodes ?? []).map((n) => [n.node.id, n])), [laid])
  const effective = useMemo<Sel | null>(() => {
    if (!laid) return null
    if (sel) {
      if (sel.kind === "node") {
        const n = byId.get(sel.id)
        if (n && n.node.ref === selectedRef) return sel
      } else {
        const e = laid.edges.find((x) => x.edge.id === sel.id)
        if (e && (e.edge.ref ? e.edge.ref === selectedRef : sel.at === selectedRef)) return sel
      }
    }
    if (!selectedRef || selectedRef === dismissed) return null
    const n = laid.nodes.find((x) => x.node.ref === selectedRef)
    if (n) return { kind: "node", id: n.node.id, at: null }
    const e = laid.edges.find((x) => x.edge.ref === selectedRef)
    return e ? { kind: "edge", id: e.edge.id, at: null } : null
  }, [laid, sel, selectedRef, dismissed, byId])

  const lit = useMemo(() => {
    if (!laid || !effective) return null
    const parent = new Map(laid.nodes.map((n) => [n.node.id, n.node.parent]))
    const ancestors = (id: string | null, into: Set<string>) => {
      for (let g = 0; id && g < 20; g++) { into.add(id); id = parent.get(id) ?? null }
    }
    const core = new Set<string>()
    const edges = new Set<string>()
    if (effective.kind === "node") {
      for (const n of laid.nodes) {   // the node, what is inside it, and its ports
        const chain = new Set<string>()
        ancestors(n.node.id, chain)
        if (chain.has(effective.id)) core.add(n.node.id)
      }
      for (const e of laid.edges) {
        const ends = [e.edge.src, e.edge.dst, e.edge.src_port, e.edge.dst_port, e.edge.src_part, e.edge.dst_part]
        if (ends.some((x) => x && core.has(x))) edges.add(e.edge.id)
      }
    } else edges.add(effective.id)
    const nodes = new Set(core)
    for (const e of laid.edges) {
      if (!edges.has(e.edge.id)) continue
      for (const x of [e.edge.src, e.edge.dst, e.edge.src_port, e.edge.dst_port, e.edge.src_part, e.edge.dst_part]) if (x) ancestors(x, nodes)
    }
    return { nodes, edges }
  }, [laid, effective])

  const pick = (n: PlacedNode) => {
    if (!n.node.ref) return
    setSel({ kind: "node", id: n.node.id, at: null }); setDismissed(null)
    onSelect(n.node.ref)
  }
  const clear = () => { setSel(null); setDismissed(selectedRef) }

  /** Keyboard focus on an element outside the view pans to it. */
  const reveal = (n: PlacedNode) => {
    const { w, h } = sizeRef.current
    const v = viewRef.current
    const x0 = n.x * v.k + v.x, y0 = n.y * v.k + v.y, x1 = (n.x + n.w) * v.k + v.x, y1 = (n.y + n.h) * v.k + v.y
    let dx = 0, dy = 0
    if (x0 < 16) dx = 16 - x0; else if (x1 > w - 16) dx = w - 16 - x1
    if (y0 < 16) dy = 16 - y0; else if (y1 > h - 16) dy = h - 16 - y1
    if (dx || dy) setView({ ...v, x: v.x + dx, y: v.y + dy })
  }

  const onKeyDown = (e: React.KeyboardEvent) => {
    const step = 60
    if (e.key === "+" || e.key === "=") zoomMid(1.25)
    else if (e.key === "-" || e.key === "_") zoomMid(0.8)
    else if (e.key === "0") fit()
    else if (e.key === "Escape") clear()
    else if (e.key === "ArrowLeft") setView((v) => ({ ...v, x: v.x + step }))
    else if (e.key === "ArrowRight") setView((v) => ({ ...v, x: v.x - step }))
    else if (e.key === "ArrowUp") setView((v) => ({ ...v, y: v.y + step }))
    else if (e.key === "ArrowDown") setView((v) => ({ ...v, y: v.y - step }))
    else return
    e.preventDefault()
  }

  const download = async (kind: "svg" | "png") => {
    if (!laid || !svg.current) return
    setExporting(kind); setExportError(null)
    try {
      const make = kind === "svg" ? svgBlob : pngBlob
      saveBlob(await make(svg.current, laid.width, laid.height, accent), `${fileSafe(`${spec.frame.type}-${title || spec.frame.name}`)}.${kind}`)
    } catch (e) {
      setExportError(`The ${kind.toUpperCase()} file could not be made: ${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setExporting(null)
    }
  }

  const zoomMid = useCallback((f: number) => zoomAt(f, sizeRef.current.w / 2, sizeRef.current.h / 2), [zoomAt])
  const tool = (label: string, icon: ReactNode, run: () => void) => (
    <Tooltip>
      <TooltipTrigger render={<Button type="button" variant="outline" size="icon-sm" aria-label={label} onClick={run} />}>{icon}</TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  )

  return (
    <div className={`dg ${accent}`}>
      <div className="relative">
        <div ref={host} tabIndex={0} role="group" aria-label={`${header}. Drag to pan, scroll to zoom, plus and minus to zoom, 0 to fit, Tab to move between elements.`}
          onKeyDown={onKeyDown} onScroll={(e) => { e.currentTarget.scrollLeft = 0; e.currentTarget.scrollTop = 0 }}
          className="dg-canvas h-[68svh] min-h-[380px] max-h-[860px] w-full overflow-hidden border border-input bg-card">
          <svg ref={svg} width="100%" height="100%" className="dg-svg block select-none" role="img" aria-label={header}
            onPointerDown={onPointerDown} onClickCapture={swallowClick} onClick={clear}>
            <g className="dg-view" transform={`translate(${view.x} ${view.y}) scale(${view.k})`}>
              {laid && <Scene laid={laid} lit={lit} effective={effective} header={header} onPick={pick}
                onEdge={(id, ref) => { setSel({ kind: "edge", id, at: ref ? null : selectedRef }); setDismissed(null); if (ref) onSelect(ref) }}
                onOpen={onOpenDiagram} onReveal={reveal} />}
            </g>
          </svg>
        </div>
        {!laid && !failure && <p className="absolute inset-0 grid place-items-center text-sm text-muted-foreground">Laying out the diagram…</p>}
        {failure && <p className="absolute inset-0 grid place-items-center px-6 text-center text-sm text-destructive">The diagram could not be laid out: {failure}</p>}
        <div className="absolute right-2 top-2 flex flex-col gap-1">
          {tool("Fit to screen", <Maximize2 />, fit)}
          {tool("Zoom in", <ZoomIn />, () => zoomMid(1.25))}
          {tool("Zoom out", <ZoomOut />, () => zoomMid(0.8))}
        </div>
        {laid && <span className="pointer-events-none absolute bottom-2 left-2 bg-card/80 px-1.5 font-mono text-[10.5px] text-muted-foreground">{Math.round(view.k * 100)}%</span>}
      </div>
      {laid?.error && <p role="status" className="mt-2 border border-warning/40 bg-warning/10 px-3 py-2 text-sm text-warning">{laid.error}</p>}
      <div className="mt-3 flex flex-wrap items-start justify-between gap-3">
        <p className="max-w-3xl min-w-0 text-sm text-muted-foreground">{spec.about}</p>
        <div className="flex shrink-0 gap-2">
          {docs && (
            <Button type="button" variant="outline" size="sm" aria-pressed={showDoc} onClick={toggleDoc}>
              <FileText data-icon="inline-start" />{showDoc ? "Hide documentation" : "Show documentation"}
            </Button>
          )}
          <Button type="button" variant="outline" size="sm" disabled={!laid || !!exporting} onClick={() => void download("png")}>
            <ImageDown data-icon="inline-start" />{exporting === "png" ? "Making PNG…" : "Download PNG"}
          </Button>
          <Button type="button" variant="outline" size="sm" disabled={!laid || !!exporting} onClick={() => void download("svg")}>
            <Download data-icon="inline-start" />{exporting === "svg" ? "Making SVG…" : "Download SVG"}
          </Button>
        </div>
      </div>
      {exportError && <p role="alert" className="mt-2 text-sm text-destructive">{exportError}</p>}
    </div>
  )
}
