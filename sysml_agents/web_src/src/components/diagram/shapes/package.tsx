// Package: a folder tab on a square box, with the name and a compartment per kind of member.
import type { DiagramNode } from "@/types"
import { Compartments, TitleBlock, measureBox, titleOf } from "./box"
import type { ShapeDef } from "./registry"

const TAB_H = 15
/** The stereotype "package" only repeats the shape; "model" or "external" say something. */
const titleFor = (node: DiagramNode) => ({ ...titleOf(node, !!node.stereotype && node.stereotype !== "package"), sub: null })

export const packageShape: ShapeDef = {
  measure: (node) => {
    const m = measureBox(node, titleFor(node), TAB_H)
    return { ...m, w: Math.max(m.w, 110) }
  },
  render: (p) => {
    const { node, x, y, w, h, footer } = p
    const tabW = Math.min(64, w * 0.45)
    const by = y + TAB_H
    return (
      <>
        <path className="dg-box" d={`M${x} ${y} H${x + tabW} V${by} H${x + w} V${y + h} H${x} Z`} />
        <rect className="dg-accent-bar" x={x} y={y} width={tabW} height={3} />
        <TitleBlock t={titleFor(node)} x={x} y={y} w={w} top={TAB_H} />
        <Compartments comps={node.compartments} x={x} y={y + h - footer} w={w} />
      </>
    )
  },
}
