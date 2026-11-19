// Fixed layouts, for the two diagram types where the notation says where things go, so ELK is not used:
//   use case: the subject boundary in the middle with the use cases stacked inside it, actors on both sides;
//   sequence: lifeline heads in columns, dashed lifelines down, messages in rows in the order they are written.
import type { DiagramEdge, DiagramNode, DiagramSpec } from "@/types"
import { centerText, type Pt } from "./edges"
import { finish, TAB_H, type Laid, type PlacedEdge, type PlacedNode } from "./laid"
import { textWidth } from "./measure"
import { getShape } from "./shapes"
import { PORT } from "./shapes/port"
import "./shapes"

type Fixed = (spec: DiagramSpec, title: string) => Laid

export function fixedLayout(type: string): Fixed | null {
  return type === "uc" ? useCaseLayout : type === "sd" ? sequenceLayout : null
}

const TOP = TAB_H + 28

const node = (n: DiagramNode, x: number, y: number, w: number, h: number, depth: number, extra: Partial<PlacedNode> = {}): PlacedNode => {
  const m = getShape(n.shape).measure(n)
  return { node: n, x, y, w, h, header: m.header, footer: m.footer, container: false, depth, ...extra }
}

/** Where a line from p towards the middle of an ellipse first meets the ellipse. */
function onEllipse(c: Pt, a: number, b: number, from: Pt): Pt {
  const dx = from.x - c.x, dy = from.y - c.y
  const t = 1 / Math.sqrt((dx / a) ** 2 + (dy / b) ** 2 || 1)
  return { x: c.x + dx * t, y: c.y + dy * t }
}

// ---------------------------------------------------------------- use case

const UC_GAP = 36
const COL_PAD = 40
const ACTOR_GAP = 100
const PORT_ROW = 22

function useCaseLayout(spec: DiagramSpec, title: string): Laid {
  const byId = new Map(spec.nodes.map((n) => [n.id, n]))
  const ucs = spec.nodes.filter((n) => n.shape === "usecase")
  const actors = spec.nodes.filter((n) => n.shape === "actor")
  const subjects = spec.nodes.filter((n) => n.shape === "subject")
  const groups: { subject: DiagramNode | null; ucs: DiagramNode[] }[] = subjects.map((s) => ({ subject: s, ucs: ucs.filter((u) => u.parent === s.id) }))
  const loose = ucs.filter((u) => !u.parent || !byId.has(u.parent))
  if (loose.length) groups.push({ subject: null, ucs: loose })

  const placed: PlacedNode[] = []
  const box = new Map<string, { x: number; y: number; w: number; h: number }>()
  const sizeOf = (n: DiagramNode) => getShape(n.shape).measure(n)

  // the columns: each group is one column, left to right, after the actors on the left
  const leftActors: DiagramNode[] = [], rightActors: DiagramNode[] = []
  actors.forEach((a, i) => (i % 2 === 0 ? leftActors : rightActors).push(a))
  // ports on the boundary (a Final Report figure shows the ports of the system nothing is connected to): one row each at the bottom of the
  // subject, the square on its right border and the name inside it
  const portsOf = (g: { subject: DiagramNode | null }) => (g.subject ? spec.nodes.filter((n) => n.shape === "port" && n.parent === g.subject!.id) : [])
  const colW = (g: { subject: DiagramNode | null; ucs: DiagramNode[] }) =>
    Math.max(g.subject ? sizeOf(g.subject).w : 0, Math.max(0, ...g.ucs.map((u) => sizeOf(u).w)) + 2 * COL_PAD,
      ...portsOf(g).map((p) => Math.ceil(textWidth(p.name, "port")) + PORT + 28))
  const colH = (g: { subject: DiagramNode | null; ucs: DiagramNode[] }) =>
    (g.subject ? sizeOf(g.subject).header : 0) + 22 + g.ucs.reduce((h, u, i) => h + sizeOf(u).h + (i ? UC_GAP : 0), 0)
    + (portsOf(g).length ? 14 + portsOf(g).length * PORT_ROW : 0) + 26
  const leftW = leftActors.length ? Math.max(...leftActors.map((a) => sizeOf(a).w)) : 0
  const rightW = rightActors.length ? Math.max(...rightActors.map((a) => sizeOf(a).w)) : 0
  let x = 30 + (leftW ? leftW + ACTOR_GAP : 0)
  const tops = TOP
  let contentH = 0
  for (const g of groups) {
    const w = colW(g), h = colH(g)
    contentH = Math.max(contentH, h)
    if (g.subject) {
      const s = node(g.subject, x, tops, w, h, 1, { container: true })
      placed.push(s)
      box.set(g.subject.id, s)
    }
    let y = tops + (g.subject ? sizeOf(g.subject).header : 0) + 22
    for (const u of g.ucs) {
      const m = sizeOf(u)
      const p = node(u, x + (w - m.w) / 2, y, m.w, m.h, 2)
      placed.push(p)
      box.set(u.id, p)
      y += m.h + UC_GAP
    }
    portsOf(g).forEach((p, k) => {
      placed.push(node(p, x + w - PORT / 2, (g.ucs.length ? y - UC_GAP : y) + 14 + k * PORT_ROW, PORT, PORT, 2, { side: "EAST" }))
    })
    x += w + 36
  }
  const subjectsRight = x - 36

  // actors: level with the use cases they are joined to, kept apart on each side
  const mid = (a: DiagramNode): number => {
    const ys = spec.edges.filter((e) => e.kind === "association" && (e.src === a.id || e.dst === a.id))
      .map((e) => box.get(e.src === a.id ? e.dst : e.src)).filter((b): b is NonNullable<typeof b> => !!b).map((b) => b.y + b.h / 2)
    return ys.length ? ys.reduce((s, v) => s + v, 0) / ys.length : tops + 40
  }
  const place = (list: DiagramNode[], left: boolean) => {
    const sorted = [...list].sort((a, b) => mid(a) - mid(b))
    let floor = tops
    for (const a of sorted) {
      const m = sizeOf(a)
      const y = Math.max(floor, mid(a) - 30)
      const px = left ? 30 + (leftW - m.w) / 2 : subjectsRight + ACTOR_GAP + (rightW - m.w) / 2
      const p = node(a, px, y, m.w, m.h, 1)
      placed.push(p)
      box.set(a.id, p)
      floor = y + m.h + 20
    }
    contentH = Math.max(contentH, floor - tops)
  }
  place(leftActors, true)
  place(rightActors, false)
  const frameW = subjectsRight + (rightW ? ACTOR_GAP + rightW : 0) + 30

  // lines
  const edges: PlacedEdge[] = []
  const ucBox = (id: string) => box.get(id)
  const groupOf = new Map<string, number>()
  groups.forEach((g, i) => g.ucs.forEach((u) => groupOf.set(u.id, i)))
  const channel = new Map<number, number>()
  for (const e of spec.edges) {
    const a = ucBox(e.src), b = ucBox(e.dst)
    if (!a || !b) continue
    const text = centerText(e)
    if (e.kind === "association") {
      const actorFirst = byId.get(e.src)?.shape === "actor"
      const [act, uc] = actorFirst ? [a, b] : [b, a]
      const leftSide = act.x + act.w / 2 < uc.x + uc.w / 2
      const hand: Pt = { x: act.x + act.w / 2 + (leftSide ? 13 : -13), y: act.y + 23 }
      const end = onEllipse({ x: uc.x + uc.w / 2, y: uc.y + uc.h / 2 }, uc.w / 2, uc.h / 2, hand)
      edges.push({ edge: e, stack: 0, points: actorFirst ? [hand, end] : [end, hand] })
      continue
    }
    const ca = { x: a.x + a.w / 2, y: a.y + a.h / 2 }, cb = { x: b.x + b.w / 2, y: b.y + b.h / 2 }
    const ga = groupOf.get(e.src), gb = groupOf.get(e.dst)
    const adjacent = ga === gb && Math.abs(a.y - b.y) <= Math.max(a.h, b.h) + UC_GAP + 1
    if (adjacent || ga !== gb) {
      const s = onEllipse(ca, a.w / 2, a.h / 2, cb), t = onEllipse(cb, b.w / 2, b.h / 2, ca)
      edges.push({ edge: e, stack: 0, points: [s, t], center: text ? { text, x: (s.x + t.x) / 2, y: (s.y + t.y) / 2 } : undefined })
    } else {
      // not next to each other: go round on the right of the column, so the line does not run across the use cases in between
      const k = channel.get(ga ?? 0) ?? 0
      channel.set(ga ?? 0, k + 1)
      const right = Math.max(...groups[ga ?? 0].ucs.map((u) => (ucBox(u.id)?.x ?? 0) + (ucBox(u.id)?.w ?? 0)))
      const rx = right + 18 + k * 12
      const s: Pt = { x: a.x + a.w, y: ca.y }, t: Pt = { x: b.x + b.w, y: cb.y }
      const my = (ca.y + cb.y) / 2
      edges.push({ edge: e, stack: 0, points: [s, { x: rx, y: ca.y }, { x: rx, y: cb.y }, t], center: text ? { text, x: rx, y: my } : undefined })
    }
  }
  return finish(spec, title, placed, edges, { x: 0, y: 0, w: frameW, h: tops + contentH + 24 })
}

// ---------------------------------------------------------------- sequence

const ROW = 46
const GAP_MIN = 36

function sequenceLayout(spec: DiagramSpec, title: string): Laid {
  const lifelines = spec.nodes.filter((n) => n.shape === "lifeline").sort((a, b) => (a.order ?? 0) - (b.order ?? 0))
  const col = new Map(lifelines.map((n, i) => [n.id, i]))
  const msgs = spec.edges.filter((e) => col.has(e.src) && col.has(e.dst))
    .map((e, i) => ({ e, i })).sort((a, b) => (a.e.order ?? a.i) - (b.e.order ?? b.i)).map((m) => m.e)
  const widths = lifelines.map((n) => getShape(n.shape).measure(n).w)

  // distance between the centres of neighbouring lifelines: the heads must not touch, and a message label must fit between its ends
  const dist = widths.slice(0, -1).map((w, i) => (w + widths[i + 1]) / 2 + GAP_MIN)
  for (const e of msgs) {
    const a = col.get(e.src)!, b = col.get(e.dst)!
    const lo = Math.min(a, b), hi = Math.max(a, b)
    if (lo === hi) continue
    const need = (textWidth(centerText(e), "label") + 48) / (hi - lo)
    for (let i = lo; i < hi; i++) dist[i] = Math.max(dist[i], need)
  }
  const centers: number[] = []
  let cx = 30 + (widths[0] ?? 0) / 2
  lifelines.forEach((_, i) => { centers.push(cx); if (i < dist.length) cx += dist[i] })
  const selfRoom = Math.max(0, ...msgs.filter((e) => e.src === e.dst).map((e) => 60 + textWidth(centerText(e), "label")))
  const frameW = Math.max(centers.length ? centers[centers.length - 1] + (widths[widths.length - 1] ?? 0) / 2 + 30 : 200, (centers[centers.length - 1] ?? 0) + selfRoom + 20)

  const headH = lifelines.length ? getShape("lifeline").measure(lifelines[0]).header : 36
  const firstY = TOP + headH + 40
  const lifeH = headH + 40 + msgs.length * ROW + 24
  const placed: PlacedNode[] = lifelines.map((n, i) => node(n, centers[i] - widths[i] / 2, TOP, widths[i], lifeH, 1, { header: headH }))

  const edges: PlacedEdge[] = msgs.map((e: DiagramEdge, k) => {
    const y = firstY + k * ROW
    const a = centers[col.get(e.src)!], b = centers[col.get(e.dst)!]
    const text = centerText(e)
    if (e.src === e.dst) {
      return { edge: e, stack: 0, points: [{ x: a, y }, { x: a + 38, y }, { x: a + 38, y: y + 18 }, { x: a, y: y + 18 }],
        center: text ? { text, x: a + 46 + textWidth(text, "label") / 2, y: y + 9 } : undefined }
    }
    return { edge: e, stack: 0, points: [{ x: a, y }, { x: b, y }], center: text ? { text, x: (a + b) / 2, y: y - 11 } : undefined }
  })
  return finish(spec, title, placed, edges, { x: 0, y: 0, w: frameW, h: TOP + lifeH + 24 })
}
