// Note: a box with a folded corner. Its text is wrapped to a fixed width.
import { LINE_H, PAD } from "./box"
import { TXT, textWidth } from "../measure"
import type { ShapeDef } from "./registry"

const WRAP = 190
const FOLD = 10

function lines(text: string): string[] {
  const out: string[] = []
  for (const para of text.split("\n")) {
    let cur = ""
    for (const word of para.split(/\s+/).filter(Boolean)) {
      const next = cur ? `${cur} ${word}` : word
      if (cur && textWidth(next, "label") > WRAP) { out.push(cur); cur = word } else cur = next
    }
    out.push(cur)
  }
  return out
}
const textOf = (n: { text?: string; doc: string; name: string }) => n.text || n.doc || n.name

export const noteShape: ShapeDef = {
  measure: (node) => {
    const ls = lines(textOf(node))
    const w = Math.max(...ls.map((l) => textWidth(l, "label"))) + 2 * PAD
    return { w: Math.ceil(Math.max(80, w)), h: Math.ceil(ls.length * LINE_H + 2 * PAD - 2), header: 0, footer: 0 }
  },
  render: ({ node, x, y, w, h }) => (
    <>
      <path className="dg-box" d={`M${x} ${y} H${x + w - FOLD} L${x + w} ${y + FOLD} V${y + h} H${x} Z`} />
      <path className="dg-rule" d={`M${x + w - FOLD} ${y} V${y + FOLD} H${x + w}`} fill="none" />
      {lines(textOf(node)).map((l, i) => (
        <text key={i} className="dg-t-sub" x={x + PAD} y={y + PAD + 8 + i * LINE_H} {...TXT.label}>{l}</text>
      ))}
    </>
  ),
}
