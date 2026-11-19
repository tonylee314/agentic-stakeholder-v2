// Use case diagram shapes: the use case (an ellipse), the actor (a stick figure) and the subject (the system boundary).
import type { DiagramNode } from "@/types"
import { TXT, textWidth } from "../measure"
import type { ShapeDef } from "./registry"

export const UC_H = 56
export const ACTOR_W = 48
export const ACTOR_FIG = 58
export const SUBJECT_HEAD = 34

/** An ellipse with the name inside. The ellipse is wider than the text, so the text sits inside the curve. */
const DOC_H = 13
/** The documentation lines of a use case, drawn small and italic under its name inside the ellipse. */
const docLines = (node: DiagramNode): string[] => node.compartments.filter((c) => c.kind === "doc").flatMap((c) => c.lines)

export const useCaseShape: ShapeDef = {
  measure: (node) => {
    const doc = docLines(node)
    const text = doc.length ? 20 + doc.length * DOC_H : 0              // the block of text the ellipse must hold
    const docW = Math.max(0, ...doc.map((l) => textWidth(l, "doc")))
    const w = Math.max(140, textWidth(node.name, "name") * 1.3 + 36, docW / 0.72 + 12)
    return { w: Math.ceil(w), h: Math.ceil(Math.max(UC_H, text / 0.7 + 10)), header: 0, footer: 0 }
  },
  render: ({ node, x, y, w, h }) => {
    const doc = docLines(node)
    const block = doc.length ? 20 + doc.length * DOC_H : 0
    const top = y + h / 2 - block / 2
    return (
      <>
        <ellipse className="dg-box" cx={x + w / 2} cy={y + h / 2} rx={w / 2} ry={h / 2} />
        <text className="dg-t-name" x={x + w / 2} y={doc.length ? top + 13 : y + h / 2 + 4.5} textAnchor="middle" {...TXT.name}>{node.name}</text>
        {doc.map((l, i) => (
          <text key={i} className="dg-t-doc" x={x + w / 2} y={top + 20 + i * DOC_H + 9} textAnchor="middle" {...TXT.doc}>{l}</text>
        ))}
      </>
    )
  },
  legend: (x, y) => <ellipse className="dg-box" cx={x + 12} cy={y} rx={11} ry={7} />,
}

/** A stick figure with the name below it. */
export const actorShape: ShapeDef = {
  measure: (node) => ({ w: Math.ceil(Math.max(ACTOR_W, textWidth(node.name, "name") + 8)), h: ACTOR_FIG + 20, header: 0, footer: 0 }),
  render: ({ node, x, y, w }) => {
    const cx = x + w / 2
    return (
      <>
        <rect className="dg-hit-rect" x={x} y={y} width={w} height={ACTOR_FIG + 20} />
        <circle className="dg-fig" cx={cx} cy={y + 8} r={7.5} />
        <path className="dg-fig" d={`M${cx} ${y + 15.5} V${y + 36} M${cx - 13} ${y + 23} H${cx + 13} M${cx} ${y + 36} L${cx - 11} ${y + 54} M${cx} ${y + 36} L${cx + 11} ${y + 54}`} />
        <text className="dg-t-name" x={cx} y={y + ACTOR_FIG + 14} textAnchor="middle" {...TXT.name}>{node.name}</text>
      </>
    )
  },
  legend: (x, y) => (
    <>
      <circle className="dg-fig" cx={x + 12} cy={y - 7} r={3.5} />
      <path className="dg-fig" d={`M${x + 12} ${y - 3.5} V${y + 3} M${x + 6} ${y - 1} H${x + 18} M${x + 12} ${y + 3} L${x + 7} ${y + 9} M${x + 12} ${y + 3} L${x + 17} ${y + 9}`} />
    </>
  ),
}

/** The system boundary: a square frame with the system name at the top. The use cases are drawn inside it. */
export const subjectShape: ShapeDef = {
  measure: (node) => ({ w: Math.ceil(textWidth(node.name, "name") + 40), h: SUBJECT_HEAD + 40, header: SUBJECT_HEAD, footer: 0 }),
  render: ({ node, x, y, w, h }) => (
    <>
      <rect className="dg-box" x={x} y={y} width={w} height={h} />
      <rect className="dg-accent-bar" x={x} y={y} width={w} height={3} />
      <text className="dg-t-stereo" x={x + w / 2} y={y + 15} textAnchor="middle" {...TXT.stereo}>«subject»</text>
      <text className="dg-t-name" x={x + w / 2} y={y + 29} textAnchor="middle" {...TXT.name}>{node.name}</text>
    </>
  ),
  legend: (x, y) => <rect className="dg-box" x={x + 1} y={y - 7} width={22} height={14} />,
}
