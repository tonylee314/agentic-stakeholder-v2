// Layout: a diagram spec in, positioned geometry out. The Eclipse Layout Kernel (elkjs) places the nodes, the ports and the
// orthogonal lines; if it throws, a plain grid is used and the result carries a message.
// ELK is loaded with a dynamic import, so it is its own chunk and loads only when the Diagrams tab first opens.
import type { ElkExtendedEdge, ElkNode, ElkPort } from "elkjs/lib/elk-api"
import type { DiagramEdge, DiagramNode, DiagramSpec } from "@/types"
import { centerText, type Pt } from "./edges"
import { finish, TAB_H, type Laid, type PlacedEdge, type PlacedNode } from "./laid"
import { fixedLayout } from "./fixed"
import { fontsReady, textWidth } from "./measure"
import { getShape, isPortShape, type Measured, type Side } from "./shapes"
import "./shapes"

export type { Laid, LegendEntry, PlacedEdge, PlacedNode } from "./laid"

// ---- profiles: how each diagram type is laid out. A later type registers its own. ----
export interface Profile {
  direction: "RIGHT" | "DOWN"
  /** Lay out nested nodes together with the lines that cross their borders. */
  hierarchy: boolean
  /** Edges drawn from the other end in the layout, so the parent of a generalization is above. */
  reverse?: (e: DiagramEdge) => boolean
  /** "direction": in ports west and out ports east. "facing": a second pass turns each port to the part it is connected to. "free": ELK picks. */
  ports?: "direction" | "facing" | "free"
  /** Also set the flow options on the root. With hierarchy, ELK takes the direction from the root, which is RIGHT unless this is set. */
  flowOnRoot?: boolean
  options?: Record<string, string>
}
/** For flows that start somewhere and may loop back: the loop is the line that goes backwards, found by walking from the start in the order written. */
const FLOW = { "elk.layered.cycleBreaking.strategy": "DEPTH_FIRST" }
export const PROFILES: Record<string, Profile> = {
  ibd: { direction: "RIGHT", hierarchy: true, ports: "facing" },
  bdd: {
    direction: "DOWN", hierarchy: false, reverse: (e) => e.kind === "generalization",
    options: { "elk.separateConnectedComponents": "true", "elk.aspectRatio": "1.1", "elk.spacing.componentComponent": "36" },
  },
  pkg: { direction: "DOWN", hierarchy: true },
  // activity: top to bottom, the flow reads like the steps of a procedure
  act: { direction: "DOWN", hierarchy: false, options: { ...FLOW, "elk.layered.spacing.nodeNodeBetweenLayers": "40", "elk.spacing.nodeNode": "40" } },
  // state machine: states may hold states; labels sit on the transitions, so the layers are far apart
  stm: { direction: "DOWN", hierarchy: true, flowOnRoot: true, options: { ...FLOW, "elk.layered.spacing.nodeNodeBetweenLayers": "64", "elk.spacing.nodeNode": "52" } },
  // requirement: the requirement above what satisfies or verifies it (the arrow points up)
  req: { direction: "DOWN", hierarchy: false, reverse: () => true, options: { "elk.separateConnectedComponents": "true", "elk.aspectRatio": "1.6", "elk.layered.spacing.nodeNodeBetweenLayers": "64" } },
  // parametric: constraint blocks with their parameters on the border, inputs left and outputs right
  par: { direction: "RIGHT", hierarchy: true, ports: "direction", options: { "elk.layered.spacing.nodeNodeBetweenLayers": "90", "elk.spacing.nodeNode": "40" } },
}
const DEFAULT_PROFILE: Profile = { direction: "RIGHT", hierarchy: true }

const PORT = 10
const PORT_PITCH = 26
const CONTAINER_PAD = 16

interface Info {
  node: DiagramNode
  m: Measured
  kids: string[]
  ports: string[]
}

function portSides(nodes: Map<string, Info>, ports: string[], owner: (id: string) => string): Map<string, Side> {
  const count = new Map<string, { WEST: number; EAST: number }>()
  const bump = (o: string, s: "WEST" | "EAST") => {
    const c = count.get(o) ?? { WEST: 0, EAST: 0 }
    c[s]++
    count.set(o, c)
  }
  const out = new Map<string, Side>()
  for (const id of ports) {   // the ones with a direction first, so the others can balance them
    const d = nodes.get(id)!.node.direction
    if (d === "in" || d === "out") {
      const s = d === "in" ? "WEST" : "EAST"
      out.set(id, s)
      bump(owner(id), s)
    }
  }
  for (const id of ports) {
    if (out.has(id)) continue
    const o = owner(id)
    const c = count.get(o) ?? { WEST: 0, EAST: 0 }
    const s = c.WEST <= c.EAST ? "WEST" : "EAST"
    out.set(id, s)
    bump(o, s)
  }
  return out
}

/** Sides for a second pass: a port faces the part at the other end of its connectors (the majority when it has several). */
function facingSides(spec: DiagramSpec, cx: (id: string) => number | null, nodes: Map<string, Info>, owner: (id: string) => string): Map<string, Side> {
  const votes = new Map<string, { WEST: number; EAST: number }>()
  const vote = (port: string, other: string) => {
    const a = cx(owner(port)), b = cx(owner(other))
    if (a === null || b === null || Math.abs(a - b) < 8) return
    const v = votes.get(port) ?? { WEST: 0, EAST: 0 }
    v[b > a ? "EAST" : "WEST"]++
    votes.set(port, v)
  }
  for (const e of spec.edges) {
    if (isPortShape(nodes.get(e.src)?.node.shape ?? "") && isPortShape(nodes.get(e.dst)?.node.shape ?? "")) { vote(e.src, e.dst); vote(e.dst, e.src) }
  }
  const allPorts = [...nodes.values()].filter((i) => isPortShape(i.node.shape)).map((i) => i.node.id)
  const out = portSides(nodes, allPorts, owner)
  for (const [port, v] of votes) if (v.WEST !== v.EAST) out.set(port, v.WEST > v.EAST ? "WEST" : "EAST")
  return out
}

/** Build ELK's graph from the spec, run it, and read the geometry back. */
async function elkLayout(spec: DiagramSpec, title: string, profile: Profile): Promise<Laid> {
  const free = profile.ports === "free"
  const portConstraints = free ? "FREE" : "FIXED_SIDE"
  const nodes = new Map<string, Info>()
  for (const n of spec.nodes) {
    nodes.set(n.id, { node: n, m: getShape(n.shape).measure(n), kids: [], ports: [] })
  }
  const frameId = "__frame"
  const topLevel: string[] = []
  const startFirst = (ids: string[]) => ids.sort((a, b) => Number(nodes.get(b)!.node.shape === "initial") - Number(nodes.get(a)!.node.shape === "initial"))
  const boundaryPorts: string[] = []
  for (const info of nodes.values()) {
    const n = info.node
    const owner = n.parent && nodes.has(n.parent) ? n.parent : null
    if (isPortShape(n.shape)) {
      if (owner) nodes.get(owner)!.ports.push(n.id)
      else boundaryPorts.push(n.id)
    } else if (owner) nodes.get(owner)!.kids.push(n.id)
    else topLevel.push(n.id)
  }
  startFirst(topLevel)
  for (const info of nodes.values()) startFirst(info.kids)
  const owner = (portId: string) => nodes.get(portId)!.node.parent && nodes.has(nodes.get(portId)!.node.parent!) ? nodes.get(portId)!.node.parent! : frameId
  const allPorts = [...nodes.values()].filter((i) => isPortShape(i.node.shape)).map((i) => i.node.id)

  // the chain of containers from the frame down to a node (a port counts as part of its owner)
  const parentOf = (id: string): string | null => {
    const n = nodes.get(id)!.node
    const p = n.parent && nodes.has(n.parent) ? n.parent : null
    return p ?? frameId
  }
  const chain = (id: string): string[] => {
    const out: string[] = []
    let cur: string | null = isPortShape(nodes.get(id)!.node.shape) ? parentOf(id) : id
    while (cur && cur !== frameId) {
      out.unshift(cur)
      cur = parentOf(cur)
    }
    out.unshift(frameId)
    return out
  }

  const attempt = async (sides: Map<string, Side>, cxOf?: (id: string) => number | null): Promise<Laid> => {
    const portOf = (id: string): ElkPort => {
      const info = nodes.get(id)!
      const label = info.node.label || info.node.name
      return {
        id,
        width: PORT,
        height: PORT,
        layoutOptions: free ? { "elk.port.borderOffset": "-5" } : { "elk.port.side": sides.get(id)!, "elk.port.borderOffset": "-5" },
        // a port on the frame writes its name inside the frame; the frame padding makes room for it
      labels: label && owner(id) !== frameId ? [{ text: label, width: textWidth(label, "port"), height: 12 }] : [],
      }
    }
    const labelRoom = (side: Side) =>
      Math.max(0, ...boundaryPorts.filter((id) => sides.get(id) === side).map((id) => Math.ceil(textWidth(nodes.get(id)!.node.label || nodes.get(id)!.node.name, "port")) + 8))
  const portsRequired = (ids: string[]) => {
      let w = 0, e = 0
      for (const id of ids) { if (sides.get(id) === "WEST") w++; else e++ }
      return Math.max(w, e) * PORT_PITCH + 12
    }

    const elkNode = (id: string): ElkNode => {
      const info = nodes.get(id)!
      const { m } = info
      const need = portsRequired(info.ports)
      const common: Record<string, string> = { "elk.portConstraints": portConstraints, "elk.portLabels.placement": "OUTSIDE", "elk.spacing.portPort": "14" }
      if (info.kids.length) {
        const sidePad = CONTAINER_PAD
        return {
          id,
          ports: info.ports.map(portOf),
          children: info.kids.map(elkNode),
          layoutOptions: {
            ...common,
            "elk.padding": `[top=${m.header + 6},left=${sidePad},bottom=${m.footer + CONTAINER_PAD},right=${sidePad}]`,
            "elk.nodeSize.constraints": "[PORTS, MINIMUM_SIZE]",
            "elk.nodeSize.minimum": `(${m.w}, ${Math.max(m.h + 30, need)})`,
          },
        }
      }
      return {
        id,
        width: m.w,
        height: Math.max(m.h, need),
        ports: info.ports.map(portOf),
        layoutOptions: common,
      }
    }

    // edges, each in the node that holds both ends
    const containerEdges = new Map<string, ElkExtendedEdge[]>()
    const flipped = new Set<string>()
    const kept: DiagramEdge[] = []
    const loops: DiagramEdge[] = []
    for (const e of spec.edges) {
      if (nodes.has(e.src) && e.src === e.dst && !isPortShape(nodes.get(e.src)!.node.shape)) { loops.push(e); continue }   // a transition from a state to itself
      if (!nodes.has(e.src) || !nodes.has(e.dst) || e.src === e.dst) continue
      kept.push(e)
      // a connector written from an in port to an out port still flows from the out port
      const wrongWay = nodes.get(e.src)?.node.direction === "in" && nodes.get(e.dst)?.node.direction === "out"
      // in the second pass every line runs from the left part to the right one, so none has to loop back
      const endOf = (id: string) => (isPortShape(nodes.get(id)?.node.shape ?? "") ? owner(id) : id)
      const xa = cxOf?.(endOf(e.src)) ?? null, xb = cxOf?.(endOf(e.dst)) ?? null
      const byPlace = xa !== null && xb !== null && Math.abs(xa - xb) >= 8 ? xa > xb : wrongWay
      const rev = !!profile.reverse?.(e) || byPlace
      if (rev) flipped.add(e.id)
      const a = rev ? e.dst : e.src, b = rev ? e.src : e.dst
      const ca = chain(a), cb = chain(b)
      let k = 0
      while (k < ca.length && k < cb.length && ca[k] === cb[k]) k++
      const lca = ca[Math.max(0, k - 1)]
      const text = centerText(e)
      const elkEdge: ElkExtendedEdge = { id: e.id, sources: [a], targets: [b] }
      if (text) {
        elkEdge.labels = [{ text, width: textWidth(text, "label") + 4, height: 14, layoutOptions: { "elk.edgeLabels.placement": "CENTER", "elk.edgeLabels.inline": "true" } }]
      }
      const list = containerEdges.get(lca) ?? []
      list.push(elkEdge)
      containerEdges.set(lca, list)
    }

    const frameTabW = Math.ceil(textWidth(title, "tab") + 30)
    const frameKids = topLevel.map(elkNode)
    // attach edges to their container node
    const attach = (n: ElkNode) => {
      n.edges = containerEdges.get(n.id) ?? []
      n.children?.forEach(attach)
    }
    frameKids.forEach(attach)

    const flowOptions: Record<string, string> = {
      "elk.algorithm": "layered",
      "elk.direction": profile.direction,
      "elk.edgeRouting": "ORTHOGONAL",
      "elk.layered.spacing.nodeNodeBetweenLayers": profile.direction === "DOWN" ? "52" : "70",
      "elk.spacing.nodeNode": "34",
      "elk.spacing.edgeNode": "20",
      "elk.spacing.edgeEdge": "12",
      "elk.layered.spacing.edgeNodeBetweenLayers": "22",
      "elk.layered.spacing.edgeEdgeBetweenLayers": "12",
      "elk.layered.nodePlacement.bk.fixedAlignment": "BALANCED",
      ...profile.options,
    }
    const frame: ElkNode = {
      id: frameId,
      ports: boundaryPorts.map(portOf),
      children: frameKids,
      edges: containerEdges.get(frameId) ?? [],
      layoutOptions: {
        ...flowOptions,
        "elk.portConstraints": portConstraints,
        "elk.portLabels.placement": "OUTSIDE",
        "elk.spacing.portPort": "14",
        "elk.padding": `[top=${TAB_H + 22},left=${CONTAINER_PAD + 28 + labelRoom("WEST")},bottom=${CONTAINER_PAD + 8},right=${CONTAINER_PAD + 28 + labelRoom("EAST")}]`,
        "elk.nodeSize.constraints": "[PORTS, MINIMUM_SIZE]",
        "elk.nodeSize.minimum": `(${frameTabW + 40}, ${TAB_H + 80 + portsRequired(boundaryPorts)})`,
      },
    }
    const root: ElkNode = {
      id: "__root",
      children: [frame],
      layoutOptions: {
        "elk.padding": "[top=0,left=0,bottom=0,right=0]",
        "elk.json.edgeCoords": "ROOT",
        "elk.json.shapeCoords": "PARENT",
        ...(profile.hierarchy ? { "elk.hierarchyHandling": "INCLUDE_CHILDREN" } : {}),
        ...(profile.flowOnRoot ? { "elk.algorithm": "layered", "elk.direction": profile.direction } : {}),
      },
    }

    const mod = await import("elkjs/lib/elk.bundled.js")
    const elk = new mod.default()
    const out = await elk.layout(root)
    const f = out.children![0]

    /** The side a port ended on: the one it is closest to (ELK chose it when the ports are free). */
    const sideOf = (id: string, p: ElkPort, w: number, h: number): Side => {
      if (!free) return sides.get(id)!
      const cx = (p.x ?? 0) + PORT / 2, cy = (p.y ?? 0) + PORT / 2
      const d: [number, Side][] = [[Math.abs(cx), "WEST"], [Math.abs(cx - w), "EAST"], [Math.abs(cy), "NORTH"], [Math.abs(cy - h), "SOUTH"]]
      return d.sort((a, b) => a[0] - b[0])[0][1]
    }
    // read the geometry back, in absolute coordinates
    const placed: PlacedNode[] = []
    const walk = (n: ElkNode, ox: number, oy: number, depth: number) => {
      const info = nodes.get(n.id)
      const x = ox + (n.x ?? 0), y = oy + (n.y ?? 0)
      if (info) {
        placed.push({ node: info.node, x, y, w: n.width ?? info.m.w, h: n.height ?? info.m.h, header: info.m.header, footer: info.m.footer, container: info.kids.length > 0, depth })
      }
      for (const p of n.ports ?? []) {
        const pi = nodes.get(p.id)
        if (pi) placed.push({ node: pi.node, x: x + (p.x ?? 0), y: y + (p.y ?? 0), w: PORT, h: PORT, header: 0, footer: 0, container: false, depth: depth + 1, side: sideOf(p.id, p, n.width ?? 0, n.height ?? 0) })
      }
      for (const c of n.children ?? []) walk(c, x, y, depth + 1)
    }
    for (const p of f.ports ?? []) {
      const pi = nodes.get(p.id)
      if (pi) placed.push({ node: pi.node, x: (f.x ?? 0) + (p.x ?? 0), y: (f.y ?? 0) + (p.y ?? 0), w: PORT, h: PORT, header: 0, footer: 0, container: false, depth: 1, side: sideOf(p.id, p, f.width ?? 0, f.height ?? 0) })
    }
    for (const c of f.children ?? []) walk(c, f.x ?? 0, f.y ?? 0, 1)

    const edgeOut = new Map<string, ElkExtendedEdge>()
    const collect = (n: ElkNode) => {
      n.edges?.forEach((e) => edgeOut.set(e.id, e as ElkExtendedEdge))
      n.children?.forEach(collect)
    }
    collect(f)
    const edges: PlacedEdge[] = []
    for (const e of kept) {
      const o = edgeOut.get(e.id)
      const sec = o?.sections?.[0]
      if (!sec) continue
      let pts: Pt[] = [sec.startPoint, ...(sec.bendPoints ?? []), sec.endPoint].map((p) => ({ x: p.x, y: p.y }))
      if (flipped.has(e.id)) pts = pts.reverse()
      const lab = o?.labels?.[0]
      edges.push({ edge: e, stack: 0, points: pts, center: lab && lab.x !== undefined && lab.y !== undefined ? { text: lab.text ?? "", x: lab.x + (lab.width ?? 0) / 2, y: lab.y + (lab.height ?? 0) / 2 - 2 } : undefined })
    }
    // ELK does not route a line from a node to itself here: draw a small loop on the right side, and make room for it
    let frameW = f.width ?? 300
    for (const e of loops) {
      const n = placed.find((p) => p.node.id === e.src)
      if (!n) continue
      const text = centerText(e)
      const out = 26, y0 = n.y + n.h * 0.3, y1 = n.y + n.h * 0.7
      const lw = text ? textWidth(text, "label") + 8 : 0
      edges.push({ edge: e, stack: 0, points: [{ x: n.x + n.w, y: y0 }, { x: n.x + n.w + out, y: y0 }, { x: n.x + n.w + out, y: y1 }, { x: n.x + n.w, y: y1 }],
        center: text ? { text, x: n.x + n.w + out + lw / 2 + 2, y: (y0 + y1) / 2 - 2 } : undefined })
      frameW = Math.max(frameW, n.x + n.w + out + lw + 8 - (f.x ?? 0))
    }
    return finish(spec, title, placed, edges, { x: f.x ?? 0, y: f.y ?? 0, w: frameW, h: f.height ?? 200 })
  }
  const first = await attempt(portSides(nodes, allPorts, owner))
  if (profile.ports !== "facing") return first
  // second pass: every port faces the part it is connected to, so lines do not loop around the parts
  const at = new Map(first.nodes.map((n) => [n.node.id, n]))
  const cx = (id: string) => { const n = at.get(id); return n ? n.x + n.w / 2 : null }
  return attempt(facingSides(spec, cx, nodes, owner), cx)
}

/** A plain grid, used when ELK fails: nodes in rows, children stacked inside their owner, straight lines between the centres. */
function gridLayout(spec: DiagramSpec, title: string, message: string): Laid {
  const info = new Map<string, { n: DiagramNode; node: DiagramNode; m: Measured; kids: DiagramNode[]; ports: DiagramNode[] }>()
  for (const n of spec.nodes) info.set(n.id, { n, node: n, m: getShape(n.shape).measure(n), kids: [], ports: [] })
  const tops: DiagramNode[] = [], bports: DiagramNode[] = []
  for (const { n } of info.values()) {
    const o = n.parent ? info.get(n.parent) : undefined
    if (isPortShape(n.shape)) (o ? o.ports : bports).push(n)
    else if (o) o.kids.push(n)
    else tops.push(n)
  }
  const placed: PlacedNode[] = []
  const rect = new Map<string, { x: number; y: number; w: number; h: number }>()
  const place = (id: string, x: number, y: number, depth: number): { w: number; h: number } => {
    const i = info.get(id)!
    let w = i.m.w, h = i.m.h
    if (i.kids.length) {
      let cx = x + 16, cy = y + i.m.header + 8, rowH = 0, maxX = 0
      for (const k of i.kids) {
        const s = place(k.id, cx, cy, depth + 1)
        cx += s.w + 40; rowH = Math.max(rowH, s.h); maxX = Math.max(maxX, cx)
        if (cx - x > 700) { cx = x + 16; cy += rowH + 40; rowH = 0 }
      }
      w = Math.max(w, maxX - x - 24); h = Math.max(h, cy + rowH - y + i.m.footer + 16)
    }
    h = Math.max(h, i.ports.length * PORT_PITCH + 12)
    placed.push({ node: i.n, x, y, w, h, header: i.m.header, footer: i.m.footer, container: i.kids.length > 0, depth })
    rect.set(id, { x, y, w, h })
    const sides = portSides(info as unknown as Map<string, Info>, i.ports.map((p) => p.id), () => id)
    let west = 0, east = 0
    for (const p of i.ports) {
      const s = sides.get(p.id)!
      const k = s === "WEST" ? west++ : east++
      const py = y + 16 + k * PORT_PITCH
      const px = s === "WEST" ? x - PORT / 2 : x + w - PORT / 2
      placed.push({ node: p, x: px, y: py, w: PORT, h: PORT, header: 0, footer: 0, container: false, depth: depth + 1, side: s })
      rect.set(p.id, { x: px, y: py, w: PORT, h: PORT })
    }
    return { w, h }
  }
  let x = 60, y = TAB_H + 40, rowH = 0, maxX = 0
  for (const t of tops) {
    const s = place(t.id, x, y, 1)
    x += s.w + 60; rowH = Math.max(rowH, s.h); maxX = Math.max(maxX, x)
    if (x > 1100) { x = 60; y += rowH + 60; rowH = 0 }
  }
  bports.forEach((p, k) => {
    placed.push({ node: p, x: 0, y: TAB_H + 40 + k * PORT_PITCH, w: PORT, h: PORT, header: 0, footer: 0, container: false, depth: 1, side: "WEST" })
    rect.set(p.id, { x: 0, y: TAB_H + 40 + k * PORT_PITCH, w: PORT, h: PORT })
  })
  const edges: PlacedEdge[] = []
  for (const e of spec.edges) {
    const a = rect.get(e.src), b = rect.get(e.dst)
    if (!a || !b) continue
    edges.push({ edge: e, stack: 0, points: [{ x: a.x + a.w / 2, y: a.y + a.h / 2 }, { x: b.x + b.w / 2, y: b.y + b.h / 2 }] })
  }
  return finish(spec, title, placed, edges, { x: 0, y: 0, w: maxX, h: y + rowH + 40 }, message)
}

export interface LayoutOptions {
  /** Turns a layered layout the other way (a Final Report figure tries both and keeps the one that fits the column better). */
  direction?: Profile["direction"]
  /** Closer layers and nodes, so a Final Report figure fits the column with bigger labels. The Diagrams tab never sets it. */
  compact?: boolean
}
const COMPACT = { "elk.layered.spacing.nodeNodeBetweenLayers": "40", "elk.spacing.nodeNode": "24", "elk.layered.spacing.edgeNodeBetweenLayers": "16" }

export async function layoutDiagram(spec: DiagramSpec, title: string, opts: LayoutOptions = {}): Promise<Laid> {
  const { direction, compact } = opts
  await fontsReady()
  const fixed = fixedLayout(spec.frame.type)           // use case and sequence diagrams have a fixed layout, no ELK
  if (fixed) return fixed(spec, title)
  const base = PROFILES[spec.frame.type] ?? DEFAULT_PROFILE
  const profile = { ...base, ...(direction ? { direction, flowOnRoot: true } : {}), ...(compact ? { options: { ...base.options, ...COMPACT } } : {}) }
  try {
    return await elkLayout(spec, title, profile)
  } catch (err) {
    console.error("diagram layout", err)
    const msg = err instanceof Error ? err.message : String(err)
    return gridLayout(spec, title, `The automatic layout failed (${msg}). The elements are placed in a plain grid instead.`)
  }
}

