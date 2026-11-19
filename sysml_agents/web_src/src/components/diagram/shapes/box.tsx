// Pieces the box-like shapes share: the title block and the compartments.
import type { ReactNode } from "react"
import type { DiagramCompartment, DiagramNode } from "@/types"
import { TXT, textWidth, type FontKey } from "../measure"
import type { Measured } from "./registry"

export const PAD = 12
export const LINE_H = 14
export const TITLE_H = 16
export const NAME_H = 19
export const STEREO_H = 14
export const SUB_H = 14
export const MIN_W = 96
const TOP = 8
const BOTTOM = 7
const COMP_TOP = 5
const COMP_BOTTOM = 5

export interface Title {
  stereo: string | null
  name: string
  sub: string | null
}

/** The text lines above the compartments. `showStereo` lets a shape hide a stereotype that only repeats the shape. */
export function titleOf(node: DiagramNode, showStereo = true): Title {
  const type = node.type && node.type.toLowerCase() !== node.name.toLowerCase() ? `: ${node.type}` : ""
  const mult = node.multiplicity ? `[${node.multiplicity}]` : ""
  return {
    stereo: showStereo && node.stereotype ? `«${node.stereotype}»` : null,
    name: node.name,
    sub: [type, mult].filter(Boolean).join(" ") || null,
  }
}

/** Documentation is written in small italic sans text, everything else in the mono line font. */
export const lineFont = (c: DiagramCompartment): FontKey => (c.kind === "doc" ? "doc" : "line")

export const compartmentHeight = (c: DiagramCompartment) => COMP_TOP + TITLE_H + c.lines.length * LINE_H + COMP_BOTTOM

/** Size of a box with a title block and compartments. `top` is room above the title (a folder tab), `extra` the room each side of it (a marker). */
export function measureBox(node: DiagramNode, t: Title, top = 0, extra = 0): Measured {
  const header = top + TOP + (t.stereo ? STEREO_H : 0) + NAME_H + (t.sub ? SUB_H : 0) + BOTTOM
  const footer = node.compartments.reduce((h, c) => h + compartmentHeight(c), 0)
  let w = Math.max(
    t.stereo ? textWidth(t.stereo, "stereo") : 0,
    textWidth(t.name, "name"),
    t.sub ? textWidth(t.sub, "sub") : 0,
  ) + 2 * Math.max(PAD, extra)
  for (const c of node.compartments) {
    w = Math.max(w, textWidth(c.title.toUpperCase(), "title") + 2 * PAD)
    for (const l of c.lines) w = Math.max(w, textWidth(l, lineFont(c)) + 2 * PAD)
  }
  return { w: Math.ceil(Math.max(MIN_W, w)), h: Math.ceil(header + footer), header, footer }
}

/** The centered title block. `top` is the space above it (a folder tab). */
export function TitleBlock({ t, x, y, w, top = 0 }: { t: Title; x: number; y: number; w: number; top?: number }): ReactNode {
  const cx = x + w / 2
  let by = y + top + TOP
  const out: ReactNode[] = []
  if (t.stereo) {
    out.push(<text key="s" className="dg-t-stereo" x={cx} y={by + 10} textAnchor="middle" {...TXT.stereo}>{t.stereo}</text>)
    by += STEREO_H
  }
  out.push(<text key="n" className="dg-t-name" x={cx} y={by + 14} textAnchor="middle" {...TXT.name}>{t.name}</text>)
  by += NAME_H
  if (t.sub) out.push(<text key="u" className="dg-t-sub" x={cx} y={by + 10} textAnchor="middle" {...TXT.sub}>{t.sub}</text>)
  return <>{out}</>
}

/** The compartments from `y` downward, each under a thin rule with a small uppercase title. */
export function Compartments({ comps, x, y, w }: { comps: DiagramCompartment[]; x: number; y: number; w: number }): ReactNode {
  const tops = comps.map((_, i) => y + comps.slice(0, i).reduce((h, c) => h + compartmentHeight(c), 0))
  return (
    <>
      {comps.map((c, i) => {
        const top = tops[i]
        return (
          <g key={i}>
            <line className="dg-rule" x1={x} x2={x + w} y1={top} y2={top} />
            <text className="dg-t-title" x={x + PAD} y={top + COMP_TOP + 10} letterSpacing="0.06em" {...TXT.title}>{c.title.toUpperCase()}</text>
            {c.lines.map((l, j) => (
              <text key={j} className={c.kind === "doc" ? "dg-t-doc" : "dg-t-line"} x={x + PAD} y={top + COMP_TOP + TITLE_H + j * LINE_H + 10} {...TXT[lineFont(c)]}>{l}</text>
            ))}
          </g>
        )
      })}
    </>
  )
}

/** Break a text into lines no wider than `maxW` in the given font. A word wider than the limit stays on its own line. */
export function wrapText(text: string, font: FontKey, maxW: number): string[] {
  const out: string[] = []
  for (const para of text.split(/\r?\n/)) {
    let cur = ""
    for (const word of para.split(/\s+/).filter(Boolean)) {
      const next = cur ? `${cur} ${word}` : word
      if (cur && textWidth(next, font) > maxW) { out.push(cur); cur = word } else cur = next
    }
    if (cur || !out.length) out.push(cur)
  }
  return out
}
