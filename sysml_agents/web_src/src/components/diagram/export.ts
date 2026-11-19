// Download a diagram as SVG or PNG. The file stands alone: every colour is written out in the light palette on white,
// the Geist font is embedded, and no class or CSS variable is left in it.

const XMLNS = "http://www.w3.org/2000/svg"
let colorCtx: CanvasRenderingContext2D | null | undefined
const colorCache = new Map<string, string>()

/** Any CSS colour (oklch, color-mix, a variable already resolved) as #rrggbb or rgba(), by drawing one pixel. */
function toRgb(css: string): string {
  const hit = colorCache.get(css)
  if (hit) return hit
  if (colorCtx === undefined) {
    const c = document.createElement("canvas")
    c.width = c.height = 1
    colorCtx = c.getContext("2d", { willReadFrequently: true })
  }
  let out = css
  if (colorCtx) {
    colorCtx.clearRect(0, 0, 1, 1)
    colorCtx.fillStyle = "#000"
    colorCtx.fillStyle = css
    colorCtx.fillRect(0, 0, 1, 1)
    const [r, g, b, a] = colorCtx.getImageData(0, 0, 1, 1).data
    out = a === 255 ? `#${[r, g, b].map((v) => v.toString(16).padStart(2, "0")).join("")}` : `rgba(${r},${g},${b},${(a / 255).toFixed(2)})`
  }
  colorCache.set(css, out)
  return out
}

/** The Geist latin font as a data: URL for @font-face, read from the page's own stylesheet. Empty when it cannot be found. */
async function fontFace(): Promise<string> {
  try {
    for (const sheet of Array.from(document.styleSheets)) {
      let rules: CSSRuleList
      try { rules = sheet.cssRules } catch { continue }
      for (const r of Array.from(rules)) {
        if (!(r instanceof CSSFontFaceRule) || !/Geist Variable/.test(r.style.getPropertyValue("font-family"))) continue
        if (!/^U\+0*-FF(,|$)/i.test(r.style.getPropertyValue("unicode-range").split(" ")[0])) continue   // the latin subset (browsers write U+0-FF)
        const m = /url\(["']?([^"')]+\.woff2)["']?\)/.exec(r.style.getPropertyValue("src"))
        if (!m) continue
        const buf = await (await fetch(new URL(m[1], sheet.href ?? document.baseURI))).arrayBuffer()
        let bin = ""
        const bytes = new Uint8Array(buf)
        for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
        return `@font-face{font-family:'Geist Variable';font-weight:100 900;src:url(data:font/woff2;base64,${btoa(bin)}) format('woff2');}`
      }
    }
  } catch {
    /* the file then uses the reader's own sans-serif */
  }
  return ""
}

const PAINT = ["fill", "stroke"] as const

/** Build the standalone SVG text of the diagram drawn in `svg` (the live element, inside a `.dg` box). */
export type Theme = "light" | "dark"
/** The dark page colour (the dark `--card` token). */
const DARK_BG = "#171717"

export async function svgText(svg: SVGSVGElement, width: number, height: number, accentClass: string, theme: Theme = "light"): Promise<string> {
  const clone = svg.cloneNode(true) as SVGSVGElement
  const view = clone.querySelector("g.dg-view")
  view?.removeAttribute("transform")
  clone.querySelectorAll(".dg-hit, .dg-marker-hit, .dg-ring").forEach((n) => n.remove())
  clone.querySelectorAll(".dg-sel, .dg-dim").forEach((n) => n.classList.remove("dg-sel", "dg-dim"))
  clone.removeAttribute("class")
  clone.removeAttribute("style")
  clone.removeAttribute("tabindex")
  clone.setAttribute("xmlns", XMLNS)
  clone.setAttribute("viewBox", `0 0 ${width} ${height}`)
  clone.setAttribute("width", String(width))
  clone.setAttribute("height", String(height))
  // measure the styles in an off-screen box that uses the light tokens (the dark ones for a dark Final Report figure)
  const box = document.createElement("div")
  box.className = `dg ${theme === "dark" ? "dark" : "dg-light"} ${accentClass}`
  box.style.cssText = "position:fixed;left:-100000px;top:0;width:0;height:0;overflow:hidden;pointer-events:none"
  box.appendChild(clone)
  document.body.appendChild(box)
  try {
    const all = [clone, ...Array.from(clone.querySelectorAll<SVGElement>("*"))]
    for (const el of all) {
      const cs = getComputedStyle(el)
      for (const p of PAINT) {
        const v = cs.getPropertyValue(p)
        if (!v) continue
        el.setAttribute(p, v === "none" ? "none" : toRgb(v))
      }
      const sw = cs.getPropertyValue("stroke-width")
      if (sw && el.getAttribute("stroke") !== "none") el.setAttribute("stroke-width", sw.replace("px", ""))
      const da = cs.getPropertyValue("stroke-dasharray")
      if (da && da !== "none") el.setAttribute("stroke-dasharray", da.replace(/px/g, ""))
      for (const p of ["stroke-linecap", "stroke-linejoin"]) {
        const v = cs.getPropertyValue(p)
        if (v && v !== "butt" && v !== "miter") el.setAttribute(p, v)
      }
      const op = cs.getPropertyValue("opacity")
      if (op && op !== "1") el.setAttribute("opacity", op)
      el.removeAttribute("class")
      el.removeAttribute("tabindex")
      el.removeAttribute("role")
      for (const a of Array.from(el.attributes)) if (a.name.startsWith("aria-")) el.removeAttribute(a.name)
      el.removeAttribute("data-edge")
      el.removeAttribute("data-node")
    }
    clone.querySelectorAll("text").forEach((t) => t.setAttribute("font-family", t.getAttribute("font-family") ?? ""))
    const bg = document.createElementNS(XMLNS, "rect")
    for (const [k, v] of Object.entries({ x: "0", y: "0", width: String(width), height: String(height), fill: theme === "dark" ? DARK_BG : "#ffffff", stroke: "none" })) bg.setAttribute(k, v)
    clone.insertBefore(bg, clone.firstChild)
    const face = await fontFace()
    if (face) {
      const style = document.createElementNS(XMLNS, "style")
      style.textContent = face
      clone.insertBefore(style, clone.firstChild)
    }
    return new XMLSerializer().serializeToString(clone)
  } finally {
    box.remove()
  }
}

export async function svgBlob(svg: SVGSVGElement, width: number, height: number, accentClass: string): Promise<Blob> {
  return new Blob([await svgText(svg, width, height, accentClass)], { type: "image/svg+xml;charset=utf-8" })
}

/** The standalone SVG drawn on a canvas `scale` times its size, on white (or the dark page colour). */
async function rasterize(svg: SVGSVGElement, width: number, height: number, accentClass: string, scale: number, theme: Theme): Promise<HTMLCanvasElement> {
  const text = await svgText(svg, width, height, accentClass, theme)
  const url = URL.createObjectURL(new Blob([text], { type: "image/svg+xml;charset=utf-8" }))
  try {
    const img = new Image()
    img.decoding = "sync"
    await new Promise<void>((ok, bad) => { img.onload = () => ok(); img.onerror = () => bad(new Error("the image could not be drawn")); img.src = url })
    const k = Math.min(scale, 8000 / Math.max(width, height))
    const canvas = document.createElement("canvas")
    canvas.width = Math.round(width * k)
    canvas.height = Math.round(height * k)
    const c = canvas.getContext("2d")
    if (!c) throw new Error("no canvas")
    c.fillStyle = theme === "dark" ? DARK_BG : "#fff"
    c.fillRect(0, 0, canvas.width, canvas.height)
    c.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas
  } finally {
    URL.revokeObjectURL(url)
  }
}

/** PNG at 2x, drawn from the standalone SVG. */
export async function pngBlob(svg: SVGSVGElement, width: number, height: number, accentClass: string): Promise<Blob> {
  const canvas = await rasterize(svg, width, height, accentClass, 2, "light")
  return await new Promise<Blob>((ok, bad) => canvas.toBlob((b) => (b ? ok(b) : bad(new Error("the PNG could not be made"))), "image/png"))
}

/** A PNG as a data: URL, for the Final Report figures (`scale` is the pixel density). */
export async function pngDataUrl(svg: SVGSVGElement, width: number, height: number, accentClass: string, theme: Theme, scale: number): Promise<string> {
  return (await rasterize(svg, width, height, accentClass, scale, theme)).toDataURL("image/png")
}

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

export const fileSafe = (s: string) => s.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^_+|_+$/g, "") || "diagram"
