// Block (BDD) and part (IBD): a square box with the title block on top and compartments below.
import type { ReactNode } from "react"
import type { DiagramNode } from "@/types"
import { Compartments, TitleBlock, measureBox, titleOf } from "./box"
import type { ShapeDef, ShapeRenderProps } from "./registry"

const MARKER_ROOM = 24

function Marker({ node, x, y, onOpen }: { node: DiagramNode; x: number; y: number; onOpen?: (id: string) => void }): ReactNode {
  const target = node.marker?.target
  if (!target) return null
  const open = (e: { stopPropagation: () => void }) => { e.stopPropagation(); onOpen?.(target) }
  return (
    <g className="dg-marker" role="button" tabIndex={0} aria-label={`Open the internal block diagram of ${node.name}`}
      transform={`translate(${x} ${y})`} onClick={open} onDoubleClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(e) } }}>
      <title>Open the internal block diagram</title>
      <rect className="dg-marker-hit" x={-3} y={-3} width={22} height={18} />
      <rect className="dg-marker-box" x={0} y={0} width={16} height={12} />
      <rect className="dg-marker-in" x={2.5} y={3} width={4.5} height={6} />
      <rect className="dg-marker-in" x={9} y={3} width={4.5} height={6} />
      <line className="dg-marker-link" x1={7} y1={6} x2={9} y2={6} />
    </g>
  )
}

function renderBox(p: ShapeRenderProps, showStereo: boolean): ReactNode {
  const { node, x, y, w, h, footer } = p
  const t = titleOf(node, showStereo)
  return (
    <>
      <rect className="dg-box" x={x} y={y} width={w} height={h} />
      <rect className="dg-accent-bar" x={x} y={y} width={w} height={3} />
      <TitleBlock t={t} x={x} y={y} w={w} />
      <Compartments comps={node.compartments} x={x} y={y + h - footer} w={w} />
      <Marker node={node} x={x + w - 20} y={y + 8} onOpen={p.onOpen} />
    </>
  )
}

export const blockShape: ShapeDef = {
  measure: (node) => measureBox(node, titleOf(node)),
  render: (p) => renderBox(p, true),
}

/** An IBD part: the «part» stereotype only repeats the shape, so it is dropped; other stereotypes stay. */
const partStereo = (node: DiagramNode) => node.stereotype !== "part"
export const partShape: ShapeDef = {
  measure: (node) => measureBox(node, titleOf(node, partStereo(node)), 0, node.marker ? MARKER_ROOM : 0),
  render: (p) => renderBox(p, partStereo(p.node)),
}
