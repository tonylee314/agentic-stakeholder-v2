// The picture of one laid-out diagram: the Cameo frame with its name tab, the shapes, the lines and the legend. The Diagrams tab draws it
// inside a pan and zoom group; the Final Report draws it once, as is, into PNG files (figure.tsx).
import type { DiagramSpec } from "@/types"
import { EdgeGlyph, EdgeShape } from "./edges"
import type { Laid, PlacedNode } from "./layout"
import { TXT } from "./measure"
import { getShape, isPortShape } from "./shapes"

/** One accent per diagram type, the same pillar colours the rest of the app uses. */
export const ACCENT: Record<string, string> = {
  req: "dg-acc-requirements", uc: "dg-acc-behavior", act: "dg-acc-behavior", sd: "dg-acc-behavior", stm: "dg-acc-behavior",
  bdd: "dg-acc-structure", ibd: "dg-acc-structure", par: "dg-acc-structure", pkg: "dg-acc-packages",
}

/** The Cameo header: `ibd [Part] Manufacturer [ Manufacturer ]`. */
export function frameHeader(spec: DiagramSpec, title: string): string {
  const f = spec.frame
  return `${f.type} [${f.element_kind}] ${f.name} [ ${title || f.name} ]`
}

export interface Sel { kind: "node" | "edge"; id: string; at: string | null }

export interface SceneProps {
  laid: Laid
  lit: { nodes: Set<string>; edges: Set<string> } | null
  effective: Sel | null
  header: string
  onPick: (n: PlacedNode) => void
  onEdge: (id: string, ref: string | null) => void
  onOpen: (id: string) => void
  onReveal: (n: PlacedNode) => void
}

export function Scene({ laid, lit, effective, header, onPick, onEdge, onOpen, onReveal }: SceneProps) {
  const { frame } = laid
  const tabPath = `M${frame.x} ${frame.y} H${frame.x + frame.tabW} V${frame.y + frame.tabH - 9} L${frame.x + frame.tabW - 9} ${frame.y + frame.tabH} H${frame.x} Z`
  const body = laid.nodes.filter((n) => !isPortShape(n.node.shape))
  const ports = laid.nodes.filter((n) => isPortShape(n.node.shape))
  const node = (n: PlacedNode) => {
    const selectable = !!n.node.ref
    const selected = effective?.kind === "node" && effective.id === n.node.id
    const dim = !!lit && !lit.nodes.has(n.node.id)
    const def = getShape(n.node.shape)
    return (
      <g key={n.node.id} data-node={n.node.id}
        className={["dg-node", selectable && "dg-pick", selected && "dg-sel", dim && "dg-dim"].filter(Boolean).join(" ")}
        role={selectable ? "button" : undefined} tabIndex={selectable ? 0 : undefined}
        aria-label={selectable ? `${n.node.shape} ${n.node.name}` : undefined} aria-pressed={selectable ? selected : undefined}
        onClick={selectable ? (e) => { e.stopPropagation(); onPick(n) } : undefined}
        onDoubleClick={n.node.marker ? (e) => { e.stopPropagation(); onOpen(n.node.marker!.target) } : undefined}
        onFocus={() => onReveal(n)}
        onKeyDown={selectable ? (e) => {
          if (e.target !== e.currentTarget) return
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(n) }
        } : undefined}>
        <rect className="dg-ring" x={n.x - 4} y={n.y - 4} width={n.w + 8} height={n.h + 8} />
        {def.render({ node: n.node, x: n.x, y: n.y, w: n.w, h: n.h, header: n.header, footer: n.footer, container: n.container, side: n.side, selected, onOpen })}
      </g>
    )
  }
  return (
    <>
      <rect className="dg-frame" x={frame.x} y={frame.y} width={frame.w} height={frame.h} />
      <path className="dg-tab" d={tabPath} />
      <rect className="dg-accent-bar" x={frame.x} y={frame.y} width={frame.tabW} height={3} />
      <text className="dg-t-tab" x={frame.x + 12} y={frame.y + 17} {...TXT.tab}>{header}</text>
      {body.map(node)}
      {laid.edges.map((e) => (
        <EdgeShape key={e.edge.id} edge={e.edge} points={e.points} center={e.center}
          selected={!!lit?.edges.has(e.edge.id)}
          dim={!!lit && !lit.edges.has(e.edge.id)} focusable={!!e.edge.ref} stack={e.stack}
          onSelect={() => onEdge(e.edge.id, e.edge.ref)} />
      ))}
      {ports.map(node)}
      <g className="dg-legend">
        {laid.legend.map((l, i) => (
          <g key={i}>
            {l.item.kind ? <EdgeGlyph kind={l.item.kind} x={l.x} y={l.y - 4} /> : (l.item.shape && getShape(l.item.shape).legend?.(l.x + 4, l.y - 4)) || <rect className={l.item.shape === "port" ? "dg-port dg-port-filled" : "dg-box"} x={l.x + 10} y={l.y - 9} width={l.item.shape === "port" ? 10 : 12} height={l.item.shape === "port" ? 10 : 9} />}
            <text className="dg-t-legend" x={l.x + 34} y={l.y} {...TXT.legend}>{l.item.label}</text>
          </g>
        ))}
      </g>
    </>
  )
}
