// Requirement: a square box with the «requirement» stereotype and the name on top, then an id and text compartment
// (the statement, wrapped), then the limits and the subject.
import type { DiagramNode } from "@/types"
import { Compartments, PAD, TITLE_H, TitleBlock, compartmentHeight, lineFont, measureBox, titleOf, wrapText } from "./box"
import { TXT, textWidth } from "../measure"
import type { ShapeDef } from "./registry"

const WRAP = 250
const SENT_H = 15
const COMP_PAD = 5

/** The name, and `: Definition` after it when the spec gives the type (the Diagrams tab does; the Final Report figures do not). */
const head = (node: DiagramNode) => titleOf(node, true)
/** The statement of the requirement, wrapped, with its id first when the model gives one. */
const statement = (node: DiagramNode): string[] => {
  const t = node.text || node.doc
  return [...(node.req_id ? [`id = ${node.req_id}`] : []), ...(t ? wrapText(t, "sub", WRAP) : [])]
}
const textHeight = (ls: string[], unmet = false) => (ls.length ? COMP_PAD + (unmet ? 0 : TITLE_H) + ls.length * SENT_H + COMP_PAD : 0)

export const requirementShape: ShapeDef = {
  measure: (node) => {
    const base = measureBox({ ...node, compartments: [] }, head(node))
    const ls = statement(node)
    const rest = node.compartments.reduce((h, c) => h + compartmentHeight(c), 0)
    let w = base.w
    for (const l of ls) w = Math.max(w, textWidth(l, "sub") + 2 * PAD)
    for (const c of node.compartments) {
      w = Math.max(w, textWidth(c.title.toUpperCase(), "title") + 2 * PAD)
      for (const l of c.lines) w = Math.max(w, textWidth(l, lineFont(c)) + 2 * PAD)
    }
    const footer = textHeight(ls, node.unmet) + rest
    return { w: Math.ceil(w), h: Math.ceil(base.header + footer), header: base.header, footer }
  },
  render: ({ node, x, y, w, h, header }) => {
    const ls = statement(node)
    const top = y + header
    const th = textHeight(ls, node.unmet)
    return (
      <>
        <rect className={node.unmet ? "dg-box dg-dashed" : "dg-box"} x={x} y={y} width={w} height={h} />
        <rect className="dg-accent-bar" x={x} y={y} width={w} height={3} />
        <TitleBlock t={head(node)} x={x} y={y} w={w} />
        {ls.length > 0 && (
          <g>
            <line className="dg-rule" x1={x} x2={x + w} y1={top} y2={top} />
            {!node.unmet && <text className="dg-t-title" x={x + PAD} y={top + COMP_PAD + 10} letterSpacing="0.06em" {...TXT.title}>TEXT</text>}
            {ls.map((l, i) => (
              <text key={i} className="dg-t-label" x={x + PAD} y={top + COMP_PAD + (node.unmet ? 0 : TITLE_H) + i * SENT_H + 10} {...TXT.sub}>{l}</text>
            ))}
          </g>
        )}
        <Compartments comps={node.compartments} x={x} y={top + th} w={w} />
      </>
    )
  },
  legend: (x, y) => (
    <>
      <rect className="dg-box" x={x + 1} y={y - 7} width={22} height={14} />
      <rect className="dg-accent-bar" x={x + 1} y={y - 7} width={22} height={2.5} />
    </>
  ),
}
