// What a layout produces (positioned nodes and lines, the frame and the legend) and the step every layout ends with.
// ELK (layout.ts) and the fixed layouts (fixed.ts) both build a Laid with `finish`.
import type { DiagramEdge, DiagramLegendItem, DiagramNode, DiagramSpec } from "@/types"
import type { Pt } from "./edges"
import { textWidth } from "./measure"
import { isPortShape, type Side } from "./shapes"

export interface PlacedNode {
  node: DiagramNode
  x: number
  y: number
  w: number
  h: number
  header: number
  footer: number
  container: boolean
  depth: number
  side?: Side
}
export interface PlacedEdge {
  edge: DiagramEdge
  points: Pt[]
  center?: { text: string; x: number; y: number }
  /** Position among the lines that end on the same node, so their end labels can be stacked instead of overprinted. */
  stack: number
}
export interface LegendEntry { item: DiagramLegendItem; x: number; y: number }
export interface Laid {
  nodes: PlacedNode[]
  edges: PlacedEdge[]
  frame: { x: number; y: number; w: number; h: number; title: string; tabW: number; tabH: number }
  legend: LegendEntry[]
  width: number
  height: number
  /** Set when ELK failed and the grid was used. */
  error?: string
}

export const MARGIN = 20
export const TAB_H = 26

/** The frame, its name tab, the legend strip and the overall size. */
export function finish(spec: DiagramSpec, title: string, nodes: PlacedNode[], edges: PlacedEdge[], fr: { x: number; y: number; w: number; h: number }, error?: string): Laid {
  const tabW = Math.ceil(textWidth(title, "tab") + 30)
  const legendItems = spec.legend
  let w = Math.max(fr.w, tabW + 24)
  const itemW = (i: DiagramLegendItem) => 32 + textWidth(i.label, "legend") + 16
  if (legendItems.length) w = Math.max(w, Math.max(...legendItems.map(itemW)) + 24)
  // wrap the legend into rows that fit the frame width, right aligned
  const rows: DiagramLegendItem[][] = []
  let cur: DiagramLegendItem[] = [], curW = 0
  for (const i of legendItems) {
    if (cur.length && curW + itemW(i) > w - 24) { rows.push(cur); cur = []; curW = 0 }
    cur.push(i); curW += itemW(i)
  }
  if (cur.length) rows.push(cur)
  const legendH = rows.length ? rows.length * 18 + 14 : 0
  const h = fr.h + legendH
  const dx = MARGIN - fr.x, dy = MARGIN - fr.y
  const legend: LegendEntry[] = []
  rows.forEach((row, r) => {
    const rowW = row.reduce((s, i) => s + itemW(i), 0)
    let x = MARGIN + w - 12 - rowW
    row.forEach((item) => {
      legend.push({ item, x, y: MARGIN + fr.h + 14 + r * 18 })
      x += itemW(item)
    })
  })
  const seen = new Map<string, number>()
  for (const e of edges) {
    const k = `${e.edge.kind}|${e.edge.dst}`
    e.stack = seen.get(k) ?? 0
    seen.set(k, e.stack + 1)
  }
  for (const n of nodes) { n.x += dx; n.y += dy }
  for (const e of edges) {
    e.points = e.points.map((p) => ({ x: p.x + dx, y: p.y + dy }))
    if (e.center) e.center = { ...e.center, x: e.center.x + dx, y: e.center.y + dy }
  }
  // containers first, ports last, so a box never hides what is drawn on it
  nodes.sort((a, b) => (isPortShape(a.node.shape) ? 1 : 0) - (isPortShape(b.node.shape) ? 1 : 0) || a.depth - b.depth)
  return {
    nodes, edges, legend, error,
    frame: { x: MARGIN, y: MARGIN, w, h, title, tabW, tabH: TAB_H },
    width: w + 2 * MARGIN, height: h + 2 * MARGIN,
  }
}

