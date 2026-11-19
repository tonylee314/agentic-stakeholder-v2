// Lifeline (sequence diagram): a head box with the name, and a dashed line that runs down under it. The layout gives the node
// the full height, so the whole lifeline can be clicked; `header` is the height of the head.
import { TXT, textWidth } from "../measure"
import type { ShapeDef } from "./registry"

export const HEAD_H = 36

const label = (n: { name: string; type: string | null }) => (n.type && n.type.toLowerCase() !== n.name.toLowerCase() ? `${n.name} : ${n.type}` : n.name)

export const lifelineShape: ShapeDef = {
  measure: (node) => ({ w: Math.ceil(Math.max(110, textWidth(label(node), "name") + 28)), h: HEAD_H + 60, header: HEAD_H, footer: 0 }),
  render: ({ node, x, y, w, h, header }) => {
    const cx = x + w / 2
    return (
      <>
        <rect className="dg-hit-rect" x={cx - 8} y={y + header} width={16} height={Math.max(0, h - header)} />
        <line className="dg-lifeline" x1={cx} x2={cx} y1={y + header} y2={y + h} />
        <rect className="dg-box" x={x} y={y} width={w} height={header} />
        <rect className="dg-accent-bar" x={x} y={y} width={w} height={3} />
        <text className="dg-t-name" x={cx} y={y + header / 2 + 6} textAnchor="middle" {...TXT.name}>{label(node)}</text>
      </>
    )
  },
  legend: (x, y) => (
    <>
      <rect className="dg-box" x={x + 4} y={y - 8} width={16} height={7} />
      <line className="dg-lifeline" x1={x + 12} x2={x + 12} y1={y - 1} y2={y + 8} />
    </>
  ),
}
