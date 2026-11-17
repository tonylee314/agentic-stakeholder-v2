import { marked } from "marked"
import DOMPurify from "dompurify"

/** The four pillar agents, in display order. Class names are written out in full so Tailwind can see them. */
export const PILLARS = [
  { key: "requirements", name: "Requirements" },
  { key: "structure", name: "Structure" },
  { key: "behavior", name: "Behavior" },
  { key: "packages", name: "Packages" },
] as const

export const AGENT_STYLE: Record<string, { text: string; bg: string; top: string }> = {
  requirements: { text: "text-pillar-requirements", bg: "bg-pillar-requirements", top: "border-t-pillar-requirements" },
  structure: { text: "text-pillar-structure", bg: "bg-pillar-structure", top: "border-t-pillar-structure" },
  behavior: { text: "text-pillar-behavior", bg: "bg-pillar-behavior", top: "border-t-pillar-behavior" },
  packages: { text: "text-pillar-packages", bg: "bg-pillar-packages", top: "border-t-pillar-packages" },
  validator: { text: "text-pillar-validator", bg: "bg-pillar-validator", top: "border-t-pillar-validator" },
  synth: { text: "text-pillar-synth", bg: "bg-pillar-synth", top: "border-t-pillar-synth" },
}

export const MAX_UPLOAD = 2 * 1024 * 1024
export const ALLOWED_EXT = [".sysml", ".kerml", ".txt"]

export const short = (id: string | null | undefined) => String(id ?? "").split("::").pop() ?? ""

/** Prose for a reader: drops a qualified name in parentheses ("MilkFrother (Model::Structure::MilkFrother)") and shortens any other
 *  qualified name to its last part. The full id stays in the element's tooltip and in the Inspector. */
export const plain = (text: string | null | undefined) =>
  String(text ?? "").replace(/\s*\((?:\w+::)+\w+\)/g, "").replace(/(?:\w+::)+(\w+)/g, "$1")

const escapeHtml =(t: string) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")

/** Markdown from the model, sanitized. Raw HTML in the text (such as a literal <controller>) is shown as text, not parsed as markup. */
marked.use({ renderer: { html: ({ text }) => escapeHtml(text) } })
export function renderMarkdown(text: string): string {
  return DOMPurify.sanitize(marked.parse(String(text ?? ""), { async: false }) as string)
}

/** One line of Markdown (emphasis, code) as inline HTML with no paragraph around it. Same escaping and sanitizing as `renderMarkdown`. */
export function renderInline(text: string): string {
  return DOMPurify.sanitize(marked.parseInline(String(text ?? ""), { async: false }) as string)
}

/** "1 finding", "2 findings": the count with its noun in the right number. */
export const plural = (n: number, one: string, many = one + "s") => `${n} ${n === 1 ? one : many}`

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init)
  if (!r.ok) {
    let msg = r.statusText || `HTTP ${r.status}`
    try {
      msg = (await r.json()).detail || msg
    } catch {
      /* body was not JSON */
    }
    throw new Error(msg)
  }
  return r.json() as Promise<T>
}

/** A 0-1 score as a whole percent. Never rounds a score below 100% up to 100%, so a near miss is not shown as perfect. */
export function pct(x: number): string {
  const p = Math.round(x * 100)
  return `${x < 1 && p >= 100 ? 99 : p}%`
}

/** Remove a saved preference that no longer exists. */
export function forget(key: string): void {
  try {
    localStorage.removeItem("sysml-lens:" + key)
  } catch {
    /* storage can be blocked */
  }
}

export function store(key: string, value?: string): string | null {
  try {
    if (value === undefined) return localStorage.getItem("sysml-lens:" + key)
    localStorage.setItem("sysml-lens:" + key, value)
  } catch {
    /* storage can be blocked; every use must work without it */
  }
  return null
}
