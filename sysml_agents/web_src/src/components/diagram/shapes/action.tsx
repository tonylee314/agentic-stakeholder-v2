// Behavior shapes: action and state (a rounded box), the initial and final nodes, the decision diamond and the fork or join bar.
import type { ReactNode } from "react"
import type { DiagramNode } from "@/types"
import { Compartments, TitleBlock, measureBox, titleOf } from "./box"
import type { ShapeDef } from "./registry"

const R = 12
const MIN_W = 120

/** A rounded box with the name on top and compartments below. The accent line runs along the straight part of the top edge. */
function rounded(showStereo: (n: DiagramNode) => boolean): ShapeDef {
  return {
    measure: (node) => {
      const m = measureBox(node, titleOf(node, showStereo(node)))
      return { ...m, w: Math.max(m.w, MIN_W), h: Math.max(m.h, 44) }
    },
    render: ({ node, x, y, w, h, footer }) => (
      <>
        <rect className="dg-box" x={x} y={y} width={w} height={h} rx={R} ry={R} />
        <line className="dg-accent-line" x1={x + R} x2={x + w - R} y1={y + 1.5} y2={y + 1.5} />
        <TitleBlock t={titleOf(node, showStereo(node))} x={x} y={y} w={w} />
        <Compartments comps={node.compartments} x={x} y={y + h - footer} w={w} />
      </>
    ),
    legend: (x, y) => <rect className="dg-box" x={x + 1} y={y - 6} width={22} height={12} rx={5} />,
  }
}

/** The stereotype «action» only repeats the shape; others (a perform, an accept) stay. */
export const actionShape = rounded((n) => !!n.stereotype && n.stereotype !== "action")
export const stateShape = rounded((n) => !!n.stereotype && n.stereotype !== "state")

const pseudo = (node: DiagramNode, name: string): ReactNode => <title>{`${name} ${node.name}`}</title>

/** The filled start circle. */
export const initialShape: ShapeDef = {
  measure: () => ({ w: 20, h: 20, header: 0, footer: 0 }),
  render: ({ node, x, y, w, h }) => (
    <>
      {pseudo(node, "start")}
      <circle className="dg-box dg-solid" cx={x + w / 2} cy={y + h / 2} r={9} />
    </>
  ),
  legend: (x, y) => <circle className="dg-box dg-solid" cx={x + 12} cy={y} r={6} />,
}

/** The bullseye end node. */
export const finalShape: ShapeDef = {
  measure: () => ({ w: 26, h: 26, header: 0, footer: 0 }),
  render: ({ node, x, y, w, h }) => (
    <>
      {pseudo(node, "end")}
      <circle className="dg-box" cx={x + w / 2} cy={y + h / 2} r={12} />
      <circle className="dg-inner" cx={x + w / 2} cy={y + h / 2} r={7} />
    </>
  ),
  legend: (x, y) => (
    <>
      <circle className="dg-box" cx={x + 12} cy={y} r={8} />
      <circle className="dg-inner" cx={x + 12} cy={y} r={4.5} />
    </>
  ),
}

/** The diamond of a decision or a merge. */
export const decisionShape: ShapeDef = {
  measure: () => ({ w: 34, h: 34, header: 0, footer: 0 }),
  render: ({ node, x, y, w, h }) => (
    <>
      <title>{node.variant ? `${node.variant}` : "decision"}</title>
      <path className="dg-box" d={`M${x + w / 2} ${y} L${x + w} ${y + h / 2} L${x + w / 2} ${y + h} L${x} ${y + h / 2} Z`} />
    </>
  ),
  legend: (x, y) => <path className="dg-box" d={`M${x + 12} ${y - 8} L${x + 22} ${y} L${x + 12} ${y + 8} L${x + 2} ${y} Z`} />,
}

/** The thick bar of a fork or a join. It is wide, because the branches leave it side by side. */
export const forkShape: ShapeDef = {
  measure: () => ({ w: 84, h: 8, header: 0, footer: 0 }),
  render: ({ node, x, y, w, h }) => (
    <>
      <title>{node.variant ? `${node.variant}` : "fork"}</title>
      <rect className="dg-box dg-solid" x={x} y={y} width={w} height={h} />
    </>
  ),
  legend: (x, y) => <rect className="dg-box dg-solid" x={x + 1} y={y - 3} width={22} height={6} />,
}
