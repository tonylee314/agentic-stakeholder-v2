// Parametric shapes: the constraint block (the equation in a compartment, the parameters on its border) and the parameter.
import type { DiagramNode } from "@/types"
import { Compartments, TitleBlock, measureBox, titleOf, wrapText } from "./box"
import { portShape } from "./port"
import type { ShapeDef } from "./registry"

const EQ_WRAP = 300

/** The equation as lines: one per statement, wrapped. */
const equation = (node: DiagramNode): string[] => {
  const expr = node.expression
  if (!expr) return []
  return expr.split(/;\s*/).filter(Boolean).flatMap((s) => wrapText(s, "line", EQ_WRAP))
}
const withEquation = (node: DiagramNode): DiagramNode => {
  const lines = equation(node)
  return { ...node, compartments: [...(lines.length ? [{ title: "constraint", lines }] : []), ...node.compartments] }
}
/** The stereotype «constraint» stays; a calc says «calc». */
const head = (node: DiagramNode) => titleOf(node, true)

export const constraintShape: ShapeDef = {
  measure: (node) => measureBox(withEquation(node), head(node)),
  render: ({ node, x, y, w, h, footer }) => {
    const n = withEquation(node)
    return (
      <>
        <rect className="dg-box" x={x} y={y} width={w} height={h} />
        <rect className="dg-accent-bar" x={x} y={y} width={w} height={3} />
        <TitleBlock t={head(node)} x={x} y={y} w={w} />
        <Compartments comps={n.compartments} x={x} y={y + h - footer} w={w} />
        {node.doc && <title>{node.doc}</title>}
      </>
    )
  },
  legend: (x, y) => (
    <>
      <rect className="dg-box" x={x + 3} y={y - 7} width={18} height={14} />
      <rect className="dg-port dg-port-hollow" x={x} y={y - 3} width={5} height={5} />
      <rect className="dg-port dg-port-hollow" x={x + 19} y={y - 3} width={5} height={5} />
    </>
  ),
}

/** A parameter of a constraint block: a small hollow square on the border, the name outside, an arrow for in or out. */
export const parameterShape: ShapeDef = {
  measure: portShape.measure,
  render: (p) => (
    <>
      {portShape.render({ ...p, node: { ...p.node, conjugated: !p.node.bound, boundary: false } })}
      <title>{`${p.node.name}${p.node.type ? ` : ${p.node.type}` : ""}${p.node.direction ? ` (${p.node.direction})` : ""}`}</title>
    </>
  ),
  legend: (x, y) => <rect className="dg-port dg-port-hollow" x={x + 7} y={y - 5} width={10} height={10} />,
}

