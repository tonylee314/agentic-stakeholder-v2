import type cytoscape from "cytoscape"
import { cytoscape as makeCy, LAYOUTS } from "@/lib/cy"
import { DARK, LIGHT, graphStyle, type Palette } from "@/lib/graph-style"
import type { Json } from "@/types"

/** A report figure drawn once with Cytoscape and turned into two PNG images (light palette on white for the paper and the light theme,
 *  dark palette for the dark theme). `width` and `height` are the CSS size the picture is meant to be shown at. `layout` is the layout
 *  that was kept and `issues` counts what is still wrong with it (labels on top of other labels or boxes, lines through boxes). */
export interface FigureIssues { labels: number; hits: number; crossings: number; bend: number }
export interface FigureImages { light: string; dark: string; width: number; height: number; fontPx: number; layout: string; issues: FigureIssues }

/** The tallest a figure is shown, in CSS pixels. */
export const MAX_FIGURE_HEIGHT = 560
const BASE_FONT = 12
const PAD = 12
const FONT_FAMILY = '"Geist Variable", system-ui, sans-serif'

/** The graph style plus a font floor, so labels (also ports and edges) stay near 12 px at the size the figure is shown. */
function staticStyle(p: Palette, s: number): cytoscape.StylesheetJson {
  const base = graphStyle(p) as unknown as object[]
  const px = (n: number) => Math.round(n * s * 10) / 10
  return [
    ...base,
    { selector: "node", style: { "font-size": px(BASE_FONT), "text-max-width": px(150) } },
    { selector: "node[kind = 'port']", style: { "font-size": px(BASE_FONT - 1) } },
    { selector: "edge", style: { "font-size": px(BASE_FONT - 1), "control-point-step-size": 70, "text-wrap": "wrap", "text-max-width": px(EDGE_WRAP),
      "text-background-padding": px(EDGE_LABEL_PAD) } },
  ] as unknown as cytoscape.StylesheetJson
}
const EDGE_WRAP = 120
const EDGE_LABEL_PAD = 2

/** fcose starts from random positions. A fixed seed (taken from the element ids) makes a figure the same every time it is drawn,
 *  so two readers of one report see the same picture. */
function seeded<T>(elements: Json[], salt: number, run: () => T): T {
  let h = 2166136261 + salt * 7919
  for (const e of elements) for (const ch of String(e?.data?.id ?? "")) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) }
  const real = Math.random
  Math.random = () => { h = (h + 0x6d2b79f5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
  try { return run() } finally { Math.random = real }
}

/** A figure is read at a fixed width, so the force layout is drawn closer together than in the explorable graphs. */
const TIGHT = { nodeRepulsion: 14000, idealEdgeLength: 70, nodeSeparation: 60, gravity: 0.3, gravityCompound: 1.5 }
const SEEDS = 10

// ---- geometry -------------------------------------------------------------------------------------------------------------------

interface Pt { x: number; y: number }
interface Rect { x1: number; y1: number; x2: number; y2: number }

const overlap = (a: Rect, b: Rect, shrink = 1) => a.x1 + shrink < b.x2 && b.x1 + shrink < a.x2 && a.y1 + shrink < b.y2 && b.y1 + shrink < a.y2
const inside = (p: Pt, r: Rect, shrink = 2) => p.x > r.x1 + shrink && p.x < r.x2 - shrink && p.y > r.y1 + shrink && p.y < r.y2 - shrink
const ccw = (p: Pt, q: Pt, r: Pt) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)
const cross = (a: Pt, b: Pt, c: Pt, d: Pt) => ccw(a, b, c) * ccw(a, b, d) < 0 && ccw(c, d, a) * ccw(c, d, b) < 0

let measureCtx: CanvasRenderingContext2D | null = null
/** Width in px of one line of text at a font size (the same font the figure is drawn with). */
function textWidth(text: string, size: number, weight = 400): number {
  measureCtx ??= document.createElement("canvas").getContext("2d")
  if (!measureCtx) return text.length * size * 0.55
  measureCtx.font = `${weight} ${size}px ${FONT_FAMILY}`
  return measureCtx.measureText(text).width
}

/** The lines a label is drawn on: its own line breaks, and a wrap at `maxW` px (as Cytoscape wraps it). */
function wrapLines(label: string, size: number, maxW: number, weight = 400): string[] {
  const out: string[] = []
  for (const raw of String(label).split("\n")) {
    let line = ""
    for (const word of raw.split(/\s+/).filter(Boolean)) {
      const next = line ? `${line} ${word}` : word
      if (line && textWidth(next, size, weight) > maxW) { out.push(line); line = word } else line = next
    }
    out.push(line)
  }
  return out
}

/** The box an edge label takes up when centred on `at`. */
function edgeLabelRect(e: cytoscape.EdgeSingular, at: Pt): Rect | null {
  const label = String(e.data("label") ?? "")
  if (!label) return null
  const size = parseFloat(String(e.style("font-size"))) || BASE_FONT
  const maxW = parseFloat(String(e.style("text-max-width"))) || EDGE_WRAP
  const pad = parseFloat(String(e.style("text-background-padding"))) || EDGE_LABEL_PAD
  const lines = wrapLines(label, size, maxW)
  const w = Math.max(...lines.map((l) => textWidth(l, size))) + 2 * pad + 2
  const h = lines.length * size * 1.2 + 2 * pad
  return { x1: at.x - w / 2, y1: at.y - h / 2, x2: at.x + w / 2, y2: at.y + h / 2 }
}

// ---- edge routing and quality ---------------------------------------------------------------------------------------------------

interface Box { id: string; node: cytoscape.NodeSingular; parent: boolean; body: Rect; full: Rect; text: Rect | null; out: Rect | null }
interface Curve { pts: Pt[]; mid: Pt }
const STEPS = 14

function rectOf(bb: { x1: number; y1: number; x2: number; y2: number }): Rect { return { x1: bb.x1, y1: bb.y1, x2: bb.x2, y2: bb.y2 } }

/** Every node's box, the box of its label where that sits outside it, and the ids of its ancestors and descendants. */
function boxes(cy: cytoscape.Core): Box[] {
  return cy.nodes().map((node) => {
    const body = rectOf(node.boundingBox({ includeLabels: false, includeOverlays: false } as cytoscape.BoundingBoxOptions))
    const full = rectOf(node.boundingBox({ includeLabels: true, includeOverlays: false } as cytoscape.BoundingBoxOptions))
    const parent = node.isParent()
    let text: Rect | null = null
    if (parent) {
      const size = parseFloat(String(node.style("font-size"))) || BASE_FONT
      const w = textWidth(String(node.data("label") ?? ""), size, 600)
      const cx = (body.x1 + body.x2) / 2
      text = { x1: cx - w / 2, x2: cx + w / 2, y1: Math.min(full.y1, body.y1 - size * 1.3), y2: body.y1 }
    }
    // the part of a label that sits outside its box (a port's name below it), which a line joining that box must not run over either
    const out: Rect | null = parent ? null : full.y2 > body.y2 + 2 ? { x1: full.x1, y1: body.y2, x2: full.x2, y2: full.y2 }
      : full.x1 < body.x1 - 2 ? { x1: full.x1, y1: full.y1, x2: body.x1, y2: full.y2 } : null
    return { id: node.id(), node, parent, body, full, text, out }
  })
}

/** How far the middle of an edge moves per unit of `control-point-distances`, signed, found by trying it on one edge. Null if it
 *  cannot be measured, in which case edges are left as the layout drew them. */
function calibrate(cy: cytoscape.Core): number | null {
  const e = cy.edges().filter((x) => x.source().position("x") !== x.target().position("x") || x.source().position("y") !== x.target().position("y")).first() as cytoscape.EdgeSingular
  if (!e.length) return null
  const a = e.source().position(), b = e.target().position()
  const len = Math.hypot(b.x - a.x, b.y - a.y)
  e.style({ "curve-style": "unbundled-bezier", "control-point-distances": [100], "control-point-weights": [0.5] })
  const m = e.midpoint()
  e.removeStyle("curve-style control-point-distances control-point-weights")
  const k = (m.x - (a.x + b.x) / 2) * (-(b.y - a.y) / len) + (m.y - (a.y + b.y) / 2) * ((b.x - a.x) / len)
  return Number.isFinite(k) && Math.abs(k) > 5 ? k / 100 : null
}

/** The line an edge is drawn along when its middle is pushed `d` px sideways (d = 0: straight), as points. */
function curveOf(a: Pt, b: Pt, d: number, k: number): Curve {
  const len = Math.hypot(b.x - a.x, b.y - a.y) || 1
  const nx = -(b.y - a.y) / len, ny = (b.x - a.x) / len
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2
  const c = { x: mx + nx * 2 * k * d, y: my + ny * 2 * k * d }          // control point of the quadratic that Cytoscape draws
  const pts: Pt[] = []
  for (let i = 0; i <= STEPS; i++) {
    const t = i / STEPS, u = 1 - t
    pts.push({ x: u * u * a.x + 2 * u * t * c.x + t * t * b.x, y: u * u * a.y + 2 * u * t * c.y + t * t * b.y })
  }
  return { pts, mid: pts[STEPS / 2] }
}

interface Edge { e: cytoscape.EdgeSingular; a: Pt; b: Pt; ends: Set<string>; skip: Set<string>; routable: boolean; d: number }

function edgeList(cy: cytoscape.Core): Edge[] {
  return cy.edges().map((e) => {
    const s = e.source(), t = e.target()
    const skip = new Set<string>([s.id(), t.id(), ...s.ancestors().map((x) => x.id()), ...t.ancestors().map((x) => x.id()),
      ...s.descendants().map((x) => x.id()), ...t.descendants().map((x) => x.id())])
    return { e, a: s.position(), b: t.position(), ends: new Set([s.id(), t.id()]), skip, d: 0,
      routable: s.id() !== t.id() }
  })
}

const curveFor = (x: Edge, k: number | null) => curveOf(x.a, x.b, x.d, k ?? 0)

/** Count what is wrong in one picture: labels on labels or boxes, lines through boxes they do not join, lines crossing lines. */
function judge(bx: Box[], list: Edge[], k: number | null, s: number) {
  const curves = list.map((x) => curveFor(x, k))
  const rects = list.map((x, i) => edgeLabelRect(x.e, curves[i].mid))
  let labels = 0, hits = 0, crossings = 0
  for (let i = 0; i < list.length; i++) {
    const x = list[i], c = curves[i]
    for (const o of bx) {
      if (x.skip.has(o.id)) {
        if (x.ends.has(o.id) && o.out && c.pts.some((p) => inside(p, o.out!, 0))) hits++
        continue
      }
      if (c.pts.some((p) => inside(p, o.parent ? o.body : o.full, -5 * s))) hits++        // a line must clear a box by a few px
    }
    const r = rects[i]
    if (r) {
      for (const o of bx) if (overlap(r, o.parent ? (o.text ?? { x1: 0, y1: 0, x2: -1, y2: -1 }) : o.full)) labels++
      for (let j = i + 1; j < list.length; j++) if (rects[j] && overlap(r, rects[j]!)) labels++
    }
    for (let j = i + 1; j < list.length; j++) {
      const y = list[j]
      if (x.ends.size === 2 && [...x.ends].every((id) => y.ends.has(id))) {                    // two lines between the same parts must be apart
        if (Math.hypot(c.mid.x - curves[j].mid.x, c.mid.y - curves[j].mid.y) < 26 * s) crossings++
        continue
      }
      if ([...x.ends].some((id) => y.skip.has(id)) || [...y.ends].some((id) => x.skip.has(id))) continue      // lines that meet at one part do not cross
      const u = c.pts, v = curves[j].pts
      let hit = false
      for (let p = 0; p < u.length - 1 && !hit; p++) for (let q = 0; q < v.length - 1 && !hit; q++) hit = cross(u[p], u[p + 1], v[q], v[q + 1])
      if (hit) crossings++
    }
  }
  const leaves = bx.filter((o) => !o.parent)
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) if (overlap(leaves[i].full, leaves[j].full)) labels++
  const bend = Math.round(list.reduce((n, x) => n + Math.abs(x.d), 0) / s / 40)      // how far lines had to be bent to clear things
  return { labels, hits, crossings, bend }
}

const SIDEWAYS = [0, 36, -36, 72, -72, 120, -120, 180, -180]

/** Bend every edge sideways just far enough to clear boxes and labels, nearest option first. Several passes, since a choice for one
 *  edge changes what is best for the next. Edges left straight are drawn straight. */
function route(cy: cytoscape.Core, bx: Box[], s: number): { k: number | null; list: Edge[] } {
  const list = edgeList(cy)
  const k = calibrate(cy)
  if (k === null) return { k, list }
  const cost = () => { const q = judge(bx, list, k, s); return q.hits * 1000 + q.labels * 300 + q.crossings * 20 }
  for (let pass = 0; pass < 3; pass++) {
    let moved = false
    for (const x of list) {
      if (!x.routable) continue
      let best = x.d, bestCost = Infinity
      for (const side of SIDEWAYS) {
        x.d = side * s
        const c = cost() + Math.abs(side) / 30
        if (c < bestCost - 1e-6) { bestCost = c; best = x.d }
      }
      if (best !== x.d) moved = true
      x.d = best
    }
    if (!moved) break
  }
  return { k, list }
}

/** Put the routes on the drawn edges. */
function applyRoutes(list: Edge[]) {
  for (const x of list) {
    if (x.d) x.e.style({ "curve-style": "unbundled-bezier", "control-point-distances": [x.d], "control-point-weights": [0.5] })
    else x.e.removeStyle("curve-style control-point-distances control-point-weights")
  }
}

// ---- drawing --------------------------------------------------------------------------------------------------------------------

const tick = () => new Promise<void>((r) => setTimeout(r, 0))

interface Drawn { cy: cytoscape.Core; host: HTMLDivElement; w: number; h: number; layout: string; issues: FigureIssues; list: Edge[] }

/** Longest edge label in the figure, so ranks are spaced far enough apart for a label to sit between two boxes. */
function labelRoom(elements: Json[], s: number) {
  let w = 0, h = 0
  for (const e of elements) {
    const d = e?.data
    if (!d || d.source === undefined || !d.label) continue
    const lines = wrapLines(String(d.label), (BASE_FONT - 1) * s, EDGE_WRAP * s)
    w = Math.max(w, ...lines.map((l) => textWidth(l, (BASE_FONT - 1) * s)))
    h = Math.max(h, lines.length * (BASE_FONT - 1) * s * 1.2)
  }
  return { w, h }
}

/** dagre ignores edge labels when it spaces the ranks, so a picture needs more room between ranks and between parallel edges. */
function roomy(layout: string, elements: Json[], s: number) {
  const { w, h } = labelRoom(elements, s)
  const lr = layout === "dagre-lr"
  return { rankSep: Math.max(85, (lr ? w : h) + 56), edgeSep: 40, nodeSep: Math.max(30, lr ? h + 12 : 30) }
}

/** An inlet nothing is connected to is a short stub on the outside of its part, beside its part, not a node of the layout. Try the left,
 *  the top, the bottom and the right of the part and keep the first free place. */
function placeStubs(cy: cytoscape.Core, s: number) {
  const stubs = cy.nodes("[kind = 'stub']")
  const gap = 38 * s
  stubs.forEach((st) => {
    const edge = st.connectedEdges().first()
    const part = edge.length ? (edge.source().id() === st.id() ? edge.target() : edge.source()) : null
    if (!part) return
    const pb = part.boundingBox({ includeLabels: false, includeOverlays: false } as cytoscape.BoundingBoxOptions)
    const c = part.position()
    const outwards = edge.source().id() === part.id()               // an outlet points away from its part
    const spots: Pt[] = outwards
      ? [{ x: pb.x2 + gap, y: c.y }, { x: c.x, y: pb.y1 - gap }, { x: c.x, y: pb.y2 + gap }, { x: pb.x1 - gap, y: c.y }]
      : [{ x: pb.x1 - gap, y: c.y }, { x: c.x, y: pb.y1 - gap }, { x: c.x, y: pb.y2 + gap }, { x: pb.x2 + gap, y: c.y }]
    let chosen = spots[0]
    for (const p of spots) {
      st.position(p)
      const r = rectOf(st.boundingBox({ includeLabels: true, includeOverlays: false } as cytoscape.BoundingBoxOptions))
      if (!cy.nodes().toArray().some((o) => o.id() !== st.id() && !o.isParent() && overlap(r, rectOf(o.boundingBox({ includeLabels: true, includeOverlays: false } as cytoscape.BoundingBoxOptions))))) { chosen = p; break }
    }
    st.position(chosen)
  })
}

/** Lay the graph out at zoom 1 in a hidden box and measure it. The caller destroys `cy` and removes `host`. */
function draw(elements: Json[], layout: string, s: number): Drawn {
  const host = document.createElement("div")
  host.setAttribute("aria-hidden", "true")
  host.style.cssText = "position:fixed;left:-20000px;top:0;width:1400px;height:1000px;pointer-events:none"
  document.body.appendChild(host)
  const cy = makeCy({ container: host, elements, style: staticStyle(LIGHT, s), userZoomingEnabled: false, userPanningEnabled: false,
    boxSelectionEnabled: false, autoungrabify: true, autounselectify: true })
  const opts = { ...LAYOUTS[layout] ?? LAYOUTS.dagre, fit: false, animate: false, ...(layout === "fcose" ? TIGHT : roomy(layout, elements, s)) } as cytoscape.LayoutOptions
  const stubs = cy.nodes("[kind = 'stub']")
  const main = cy.elements().not(stubs.union(stubs.connectedEdges()))
  const lay = () => { try { main.layout(opts).run() } catch { main.layout({ name: "cose", animate: false, fit: false } as cytoscape.LayoutOptions).run() } placeStubs(cy, s) }
  const measure = () => {
    const bx = boxes(cy)
    const r = route(cy, bx, s)
    const bb = cy.elements().boundingBox({ includeLabels: true, includeOverlays: false })
    const q = judge(bx, r.list, r.k, s)
    return { r, q, area: bb.w * bb.h }
  }
  let issues: FigureIssues, list: Edge[]
  if (layout === "fcose") {
    // The force layout is random, so try a few fixed seeds and keep the picture with the fewest faults, then the smallest.
    let best: { pos: Map<string, Pt>; score: number } | null = null
    for (let salt = 0; salt < SEEDS; salt++) {
      seeded(elements, salt, lay)
      const m = measure()
      const score = (m.q.labels + m.q.hits) * 1e9 + m.q.crossings * 1e7 + m.q.bend * 1e6 + m.area
      if (!best || score < best.score) best = { pos: new Map(cy.nodes().map((n) => [n.id(), { ...n.position() }])), score }
    }
    cy.nodes().positions((n) => best!.pos.get(n.id()) ?? n.position())
  } else lay()
  const m = measure()
  applyRoutes(m.r.list)
  issues = m.q; list = m.r.list
  const bb = cy.elements().boundingBox({ includeLabels: true, includeOverlays: false })
  return { cy, host, w: Math.ceil(bb.w + 2 * PAD), h: Math.ceil(bb.h + 2 * PAD), layout, issues, list }
}

/** Export the drawn graph at zoom 1 as a PNG. Cytoscape draws the viewport, so the box is sized to the graph first. */
function snap(d: Drawn, bg: string, scale: number): string {
  const bb = d.cy.elements().boundingBox({ includeLabels: true, includeOverlays: false })
  d.host.style.width = `${d.w}px`
  d.host.style.height = `${d.h}px`
  d.cy.resize()
  d.cy.zoom(1)
  d.cy.pan({ x: PAD - bb.x1, y: PAD - bb.y1 })
  return d.cy.png({ output: "base64uri", full: false, scale, bg })
}

/** The layouts tried for a figure, the one it names first. A figure with boxes inside boxes or ports may also be laid out as layers,
 *  and a layered figure is also tried turned the other way (top to bottom or left to right). */
const TRIES: Record<string, string[]> = { fcose: ["fcose", "dagre-lr", "dagre"], dagre: ["dagre", "dagre-lr"], "dagre-lr": ["dagre-lr", "dagre"] }

/** True when the arrows run in a circle (operating modes that return to the start). Layers pull a circle into one long row or column,
 *  so such a figure is also tried as a force layout, which closes the circle up. A figure with boxes inside boxes is tried that way too. */
function hasCycle(elements: Json[]): boolean {
  const next = new Map<string, string[]>()
  for (const e of elements) {
    const d = e?.data
    if (d && d.source !== undefined) next.set(String(d.source), [...(next.get(String(d.source)) ?? []), String(d.target)])
  }
  const state = new Map<string, number>()
  const visit = (n: string): boolean => {
    if (state.get(n) === 1) return true
    if (state.get(n) === 2) return false
    state.set(n, 1)
    for (const m of next.get(n) ?? []) if (visit(m)) return true
    state.set(n, 2)
    return false
  }
  return [...next.keys()].some(visit)
}

/** Draw a figure for a column `target` pixels wide, shown at most MAX_FIGURE_HEIGHT tall. Every layout in TRIES is tried at about 12 px
 *  labels; the one with the fewest faults wins (labels on boxes or labels, lines through boxes, crossing lines), and among equals the one
 *  whose labels are biggest once the picture is scaled to fit. If the figure is wider than the column it is drawn again with bigger
 *  labels so that they are near 12 px after the picture is scaled down (not when the height cap is what limits it). Of up to five
 *  tries the best is kept. */
export async function renderFigure(elements: Json[], layout: string, target: number): Promise<FigureImages> {
  try { await document.fonts.load(`${BASE_FONT}px "Geist Variable"`); await document.fonts.ready } catch { /* fall back to the system font */ }
  const tries = [...(TRIES[layout] ?? [layout])]
  if (!tries.includes("fcose") && (hasCycle(elements) || elements.some((e) => e?.data?.parent))) tries.push("fcose")
  const fault = (i: FigureIssues) => (i.labels + i.hits) * 1000 + i.crossings * 30 + i.bend
  const factors = (d: Drawn) => { const fw = Math.min(1, target / d.w), fh = Math.min(1, MAX_FIGURE_HEIGHT / d.h); return { fw, fh, f: Math.min(fw, fh) } }
  let s = 1
  let best: { lay: string; s: number; e: number; bad: number } | null = null
  for (let i = 0; i < 5; i++) {
    await tick()
    let local: { lay: string; fw: number; fh: number; f: number; bad: number } | null = null
    for (const lay of tries) {
      const d = draw(elements, lay, s)
      d.cy.destroy(); d.host.remove()
      const x = { ...factors(d), bad: fault(d.issues) }
      if (!local || x.bad < local.bad || (x.bad === local.bad && x.f > local.f + 0.02)) local = { lay, ...x }
      if (lay === layout && x.bad === 0 && x.f >= 0.92) break
    }
    const l = local!
    if (!best || l.bad < best.bad || (l.bad === best.bad && s * l.f > best.e + 0.01)) best = { lay: l.lay, s, e: s * l.f, bad: l.bad }
    if (l.f >= 0.92 || l.fh < l.fw) break
    s = Math.min(s / l.fw, 2.5)
  }
  await tick()
  const b = best ?? { lay: layout, s: 1, e: 1, bad: 0 }
  const d = draw(elements, b.lay, b.s)
  try {
    const scale = Math.min(3, Math.max(2, window.devicePixelRatio || 1))
    const { f } = factors(d)
    const light = snap(d, "#FFFFFF", scale)
    d.cy.style(staticStyle(DARK, b.s))
    applyRoutes(d.list)
    const dark = snap(d, DARK.surface, scale)
    return { light, dark, width: Math.max(1, Math.round(d.w * f)), height: Math.max(1, Math.round(d.h * f)), fontPx: BASE_FONT * b.s * f,
      layout: d.layout, issues: d.issues }
  } finally {
    d.cy.destroy(); d.host.remove()
  }
}
