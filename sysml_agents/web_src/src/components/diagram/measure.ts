// Text measurement for node sizes. The SVG draws with the same fonts, so the boxes fit the text.

export const SANS = "'Geist Variable', ui-sans-serif, system-ui, sans-serif"
export const MONO = 'ui-monospace, "Cascadia Code", "JetBrains Mono", Consolas, monospace'

interface TextSpec { fontFamily: string; fontSize: number; fontWeight: number; fontStyle?: "italic" }
const spec = (fontFamily: string, fontSize: number, fontWeight = 400, fontStyle?: "italic"): TextSpec =>
  fontStyle ? { fontFamily, fontSize, fontWeight, fontStyle } : { fontFamily, fontSize, fontWeight }

/** The fonts of the diagram text, in SVG user units (pixels at zoom 1). The shapes spread these onto <text>, so drawing and measuring agree. */
export const TXT = {
  name: spec(SANS, 13, 600),
  sub: spec(SANS, 11.5),
  stereo: spec(SANS, 11),
  title: spec(SANS, 9.5, 600),
  line: spec(MONO, 11),
  doc: spec(SANS, 10.5, 400, "italic"),
  port: spec(SANS, 11),
  label: spec(SANS, 11),
  legend: spec(SANS, 11),
  tab: spec(SANS, 12, 600),
} as const
export type FontKey = keyof typeof TXT
const css = (t: TextSpec) => `${t.fontStyle ? t.fontStyle + " " : ""}${t.fontWeight} ${t.fontSize}px ${t.fontFamily}`

let ctx: CanvasRenderingContext2D | null | undefined
const cache = new Map<string, number>()

function context(): CanvasRenderingContext2D | null {
  if (ctx === undefined) {
    try {
      ctx = document.createElement("canvas").getContext("2d")
    } catch {
      ctx = null
    }
  }
  return ctx
}

/** Width of a text in a font. Without a canvas it falls back to a per-character estimate. */
export function textWidth(text: string, font: FontKey): number {
  const key = font + "|" + text
  const hit = cache.get(key)
  if (hit !== undefined) return hit
  let w: number
  const c = context()
  if (c) {
    c.font = css(TXT[font])
    w = c.measureText(text).width
    if (font === "title") w += text.length * 0.6   // the letter-spacing the title is drawn with
  } else {
    w = text.length * TXT[font].fontSize * (font === "line" ? 0.6 : 0.55)
  }
  cache.set(key, w)
  return w
}

/** Wait until the diagram fonts are loaded, so the first measurement is the final one. */
export async function fontsReady(): Promise<void> {
  try {
    await Promise.all([document.fonts.load(css(TXT.name), "Aa"), document.fonts.load(css(TXT.sub), "Aa"), document.fonts.ready])
    cache.clear()
  } catch {
    /* no font API: the estimate stands */
  }
}
