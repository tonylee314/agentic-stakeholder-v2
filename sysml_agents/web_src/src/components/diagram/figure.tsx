// A Final Report figure: a diagram spec laid out with the Diagrams tab code (ELK or the fixed layouts), drawn once by the same Scene as an
// SVG in a hidden box (no pan, zoom or selection) and turned into two PNG files: the light palette on white (screen, print and the Word
// file) and the dark palette on the dark page colour. The picture is sized to the column.
import { flushSync } from "react-dom"
import { createRoot } from "react-dom/client"
import type { DiagramSpec } from "@/types"
import { pngDataUrl, type Theme } from "./export"
import { layoutDiagram, PROFILES, type Laid } from "./layout"
import { ACCENT, Scene, frameHeader } from "./Scene"

export interface FigureImages {
  light: string
  dark: string
  /** The CSS size the picture is shown at. */
  width: number
  height: number
  /** The size of a 11 px label as shown. */
  fontPx: number
  /** True when the diagram is wider than the column even at the smallest scale: the picture then scrolls sideways instead of shrinking further. */
  floored: boolean
  direction: string
  /** Every layout tried, as `direction:widthxheight` (the size at 100%), for a check of the drawn figure. */
  tries: string
}

/** The tallest a figure is shown, in CSS pixels. */
export const MAX_FIGURE_HEIGHT = 560
/** Labels are drawn at 11 px; a figure is shown at no less than this share of that (about 9 px) unless the height cap forbids it, and at no more than CEIL (12 px). */
export const FLOOR = 0.8
const CEIL = 1.1
/** A layout that fits the column at 90% or better is taken without trying the other direction. */
const GOOD = 0.9

const nothing = () => {}

async function draw(laid: Laid, header: string, accent: string, f: number): Promise<{ light: string; dark: string }> {
  const host = document.createElement("div")
  host.style.cssText = "position:fixed;left:-100000px;top:0;width:0;height:0;overflow:hidden;pointer-events:none"
  document.body.appendChild(host)
  const root = createRoot(host)
  try {
    flushSync(() => root.render(
      <svg width={laid.width} height={laid.height}>
        <g className="dg-view">
          <Scene laid={laid} lit={null} effective={null} header={header} onPick={nothing} onEdge={nothing} onOpen={nothing} onReveal={nothing} />
        </g>
      </svg>,
    ))
    const svg = host.querySelector("svg")!
    const density = Math.min(3, Math.max(2, window.devicePixelRatio || 1)) * f
    const png = (theme: Theme) => pngDataUrl(svg, laid.width, laid.height, accent, theme, density)
    return { light: await png("light"), dark: await png("dark") }
  } finally {
    root.unmount()
    host.remove()
  }
}

/** Draw a figure for a column `target` px wide. Layered layouts are tried in both directions; the one whose labels come out biggest is kept
 *  (the default direction when it already fits). */
export async function renderFigureSpec(spec: DiagramSpec, target: number): Promise<FigureImages> {
  const header = frameHeader(spec, spec.frame.title ?? "")
  const accent = ACCENT[spec.frame.type] ?? "dg-acc-structure"
  const profile = PROFILES[spec.frame.type]
  const dirs: (undefined | "RIGHT" | "DOWN")[] = [undefined]
  if (profile) dirs.push(profile.direction === "RIGHT" ? "DOWN" : "RIGHT")
  const fits = (l: Laid) => ({ fw: Math.min(CEIL, target / l.width), fh: MAX_FIGURE_HEIGHT / l.height })
  let best: { laid: Laid; dir: string; score: number } | null = null
  const tried: string[] = []
  for (const d of dirs) {
    const laid = await layoutDiagram(spec, header, { direction: d, compact: true })
    const { fw, fh } = fits(laid)
    const score = Math.min(fw, fh)
    tried.push(`${d ?? profile?.direction ?? "fixed"}:${Math.round(laid.width)}x${Math.round(laid.height)}`)
    if (!best || score > best.score + 0.02) best = { laid, dir: d ?? profile?.direction ?? "fixed", score }
    if (best.score >= GOOD) break
  }
  const { laid, dir } = best!
  const { fw, fh } = fits(laid)
  const f = Math.min(Math.max(fw, FLOOR), fh)
  const { light, dark } = await draw(laid, header, accent, f)
  return { light, dark, width: Math.max(1, Math.round(laid.width * f)), height: Math.max(1, Math.round(laid.height * f)),
    fontPx: 11 * f, floored: fw < FLOOR, direction: dir, tries: tried.join(" ") }
}
