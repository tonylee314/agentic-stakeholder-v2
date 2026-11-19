// Edge styles: line style, end decorations and labels per edge kind. Decorations are drawn as paths (not SVG markers) so
// they take the line colour in every browser, in the highlight, and in the exported file.
// A later diagram type adds its kinds with `registerEdgeStyle`.
import type { ReactNode } from "react"
import type { DiagramEdge } from "@/types"
import { TXT, textWidth } from "./measure"

export interface Pt { x: number; y: number }

export type Deco = "diamond" | "triangle" | "arrow" | "arrow-filled" | "circle-plus"

export interface EdgeStyle {
  dashed?: boolean
  /** Decoration at the source and destination end. */
  src?: Deco
  dst?: Deco
  /** Text on the middle of the line (the layout keeps room for it). */
  center?: (e: DiagramEdge) => string
  /** Text next to an end of the line (role and multiplicity). */
  end?: (e: DiagramEdge) => { src?: string; dst?: string }
}

const noLabel = () => ""
const withMult = (name: string | null, mult: string | null) => [name, mult ? `[${mult}]` : ""].filter(Boolean).join(" ")

const styles = new Map<string, EdgeStyle>()
export function registerEdgeStyle(kind: string, s: EdgeStyle): void { styles.set(kind, s) }
export const edgeStyle = (kind: string): EdgeStyle => styles.get(kind) ?? {}

registerEdgeStyle("composition", {
  src: "diamond", center: noLabel,
  end: (e) => ({ dst: withMult(e.role ?? e.label, e.dst_mult), src: e.src_mult ? `[${e.src_mult}]` : "" }),
})
registerEdgeStyle("reference", {
  dst: "arrow", center: noLabel,
  end: (e) => ({ dst: withMult(e.role ?? e.label, e.dst_mult), src: e.src_mult ? `[${e.src_mult}]` : "" }),
})
registerEdgeStyle("generalization", { dst: "triangle", center: noLabel })
registerEdgeStyle("variant", { dashed: true, src: "triangle", center: noLabel })
registerEdgeStyle("connector", { center: (e) => e.label })
registerEdgeStyle("item flow", { dst: "arrow-filled", center: (e) => e.label })
registerEdgeStyle("binding", { dashed: true, center: noLabel })
registerEdgeStyle("import", { dashed: true, dst: "arrow", center: () => "«import»" })
registerEdgeStyle("dependency", { dashed: true, dst: "arrow", center: (e) => e.label })
registerEdgeStyle("open", { dashed: true, dst: "arrow", center: (e) => e.label })   // Final Report flow figure: an inlet nothing is connected to
registerEdgeStyle("containment", { src: "circle-plus", center: noLabel })

// requirement, use case, behavior and sequence diagrams
const stereo = (name: string) => () => `«${name}»`
/** A Final Report figure puts plain words on these two lines ("meets", "checks"); the Diagrams tab leaves the label empty and shows the stereotype. */
const stereoOr = (name: string) => (e: DiagramEdge) => e.label || `«${name}»`
registerEdgeStyle("satisfy", { dashed: true, dst: "arrow", center: stereoOr("satisfy") })
registerEdgeStyle("verify", { dashed: true, dst: "arrow", center: stereoOr("verify") })
registerEdgeStyle("derive", { dashed: true, dst: "arrow", center: stereo("deriveReqt") })
registerEdgeStyle("refine", { dashed: true, dst: "arrow", center: stereo("refine") })
registerEdgeStyle("include", { dashed: true, dst: "arrow", center: stereo("include") })
registerEdgeStyle("extend", { dashed: true, dst: "arrow", center: stereo("extend") })
registerEdgeStyle("association", { center: noLabel })
registerEdgeStyle("succession", { dst: "arrow", center: (e) => e.label })
registerEdgeStyle("transition", { dst: "arrow", center: (e) => e.label })
registerEdgeStyle("message", { dst: "arrow", center: (e) => e.label })

export const centerText = (e: DiagramEdge): string => {
  const s = edgeStyle(e.kind)
  return (s.center ? s.center(e) : e.label) || ""
}

/** A unit vector from a to b. */
function unit(a: Pt, b: Pt): Pt {
  const dx = b.x - a.x, dy = b.y - a.y
  const d = Math.hypot(dx, dy) || 1
  return { x: dx / d, y: dy / d }
}

/** The path of a decoration whose tip sits on p, opening along u (the direction of the line, away from p). */
export function decoPath(kind: Deco, p: Pt, u: Pt): { d: string; fill: "none" | "surface" | "ink" } {
  const n = { x: -u.y, y: u.x }
  const at = (a: number, b: number) => `${(p.x + u.x * a + n.x * b).toFixed(1)} ${(p.y + u.y * a + n.y * b).toFixed(1)}`
  switch (kind) {
    case "triangle": return { d: `M${at(0, 0)} L${at(13, 6.5)} L${at(13, -6.5)} Z`, fill: "surface" }
    case "diamond": return { d: `M${at(0, 0)} L${at(9, 5.5)} L${at(18, 0)} L${at(9, -5.5)} Z`, fill: "ink" }
    case "arrow": return { d: `M${at(10, 5)} L${at(0, 0)} L${at(10, -5)}`, fill: "none" }
    case "arrow-filled": return { d: `M${at(0, 0)} L${at(11, 4.5)} L${at(11, -4.5)} Z`, fill: "ink" }
    case "circle-plus": {
      const c = { x: p.x + u.x * 7, y: p.y + u.y * 7 }
      return { d: `M${c.x + 7} ${c.y} A7 7 0 1 0 ${c.x - 7} ${c.y} A7 7 0 1 0 ${c.x + 7} ${c.y} M${c.x - 4} ${c.y} H${c.x + 4} M${c.x} ${c.y - 4} V${c.y + 4}`, fill: "surface" }
    }
  }
}

const FILL = { none: "dg-deco-none", surface: "dg-deco-surface", ink: "dg-deco-ink" } as const

/** A text with a background rectangle in the surface colour, so a line never runs through it. */
export function Label({ text, x, y, anchor = "middle" }: { text: string; x: number; y: number; anchor?: "start" | "middle" | "end" }): ReactNode {
  const w = textWidth(text, "label")
  const left = anchor === "middle" ? x - w / 2 : anchor === "start" ? x : x - w
  return (
    <>
      <rect className="dg-label-bg" x={left - 2} y={y - 10} width={w + 4} height={13} />
      <text className="dg-t-label" x={x} y={y} textAnchor={anchor} {...TXT.label}>{text}</text>
    </>
  )
}

/** Where the text next to a line end goes: beside the last segment, on the side that is clear of the line. */
function endLabelAt(p: Pt, next: Pt, stack = 0): { x: number; y: number; anchor: "start" | "end" } {
  const u = unit(p, next)
  if (Math.abs(u.y) >= Math.abs(u.x)) return { x: p.x + 6, y: p.y + u.y * 16 + 4 + stack * 13, anchor: "start" }   // vertical: beside the line
  return { x: p.x + u.x * 8, y: p.y - 5 - stack * 13, anchor: u.x > 0 ? "start" : "end" }                           // horizontal: above the line
}

export interface EdgeProps {
  edge: DiagramEdge
  points: Pt[]
  center?: { text: string; x: number; y: number }
  selected: boolean
  dim: boolean
  focusable: boolean
  stack?: number
  onSelect?: () => void
}

export function EdgeShape({ edge, points, center, selected, dim, focusable, stack = 0, onSelect }: EdgeProps): ReactNode {
  if (points.length < 2) return null
  const s = edgeStyle(edge.kind)
  const d = "M" + points.map((p) => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" L")
  const first = points[0], last = points[points.length - 1]
  const decos: ReactNode[] = []
  const add = (kind: Deco | undefined, p: Pt, other: Pt, key: string) => {
    if (!kind) return
    const g = decoPath(kind, p, unit(p, other))
    decos.push(<path key={key} className={`dg-deco ${FILL[g.fill]}`} d={g.d} />)
  }
  add(s.src, first, points[1], "s")
  add(s.dst, last, points[points.length - 2], "d")
  const ends = s.end?.(edge)
  const ls = ends?.src ? endLabelAt(first, points[1]) : null
  const ld = ends?.dst ? endLabelAt(last, points[points.length - 2], stack) : null
  const label = `${edge.kind}${edge.label ? " " + edge.label : ""}`
  return (
    <g className={["dg-edge", selected && "dg-sel", dim && "dg-dim", edge.ref && "dg-pick"].filter(Boolean).join(" ")}
      data-edge={edge.id} role={edge.ref ? "button" : undefined} aria-label={edge.ref ? label : undefined}
      tabIndex={focusable ? 0 : undefined}
      onClick={edge.ref ? (e) => { e.stopPropagation(); onSelect?.() } : undefined}
      onKeyDown={edge.ref ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect?.() } } : undefined}>
      <path className="dg-hit" d={d} />
      <path className={s.dashed ? "dg-line dg-dashed" : "dg-line"} d={d} />
      {decos}
      {center && center.text && <Label text={center.text} x={center.x} y={center.y + 4} />}
      {ls && ends?.src && <Label text={ends.src} x={ls.x} y={ls.y} anchor={ls.anchor} />}
      {ld && ends?.dst && <Label text={ends.dst} x={ld.x} y={ld.y} anchor={ld.anchor} />}
    </g>
  )
}

/** A short sample of an edge kind for the legend: a 26 px line with its decorations. */
export function EdgeGlyph({ kind, x, y }: { kind: string; x: number; y: number }): ReactNode {
  const s = edgeStyle(kind)
  const a = { x: x + 3, y }, b = { x: x + 27, y }
  const out: ReactNode[] = []
  if (s.src) { const g = decoPath(s.src, a, { x: 1, y: 0 }); out.push(<path key="s" className={`dg-deco ${FILL[g.fill]}`} d={g.d} />) }
  if (s.dst) { const g = decoPath(s.dst, b, { x: -1, y: 0 }); out.push(<path key="d" className={`dg-deco ${FILL[g.fill]}`} d={g.d} />) }
  return (
    <>
      <line className={s.dashed ? "dg-line dg-dashed" : "dg-line"} x1={a.x} y1={y} x2={b.x} y2={y} />
      {out}
    </>
  )
}
