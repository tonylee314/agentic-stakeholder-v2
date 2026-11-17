/** Marks phrases inside already-rendered (and sanitized) HTML, for the fact check: a fixed phrase, a contradicted phrase, a phrase
 *  the file does not support. The phrase is found in the visible text, so it may cross bold or code: "The **Jug** holds" matches
 *  "The Jug holds". A phrase that is not found is skipped; the claim is still listed in the Fact check panel. */
export interface Mark { text: string; cls: string; title: string }

/** Markdown emphasis and code markers, and runs of white space, do not take part in the match. */
const norm = (t: string) => t.replace(/\*\*|__|`/g, "").replace(/\s+/g, " ").trim()

export function markHtml(html: string, marks: Mark[]): string {
  const todo = marks.filter((m) => norm(m.text).length >= 3)
  if (!todo.length || typeof document === "undefined") return html
  const root = document.createElement("div")
  root.innerHTML = html
  for (const m of todo) wrap(root, norm(m.text), m)
  return root.innerHTML
}

function wrap(root: HTMLElement, needle: string, m: Mark) {
  // The visible text, one character per entry, each with the text node and offset it came from; white space is collapsed.
  const map: { node: Text; i: number }[] = []
  let text = ""
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  for (let n = walker.nextNode() as Text | null; n; n = walker.nextNode() as Text | null) {
    if ((n.parentElement?.closest("[data-mark]"))) continue                 // never mark inside another mark
    const s = n.data
    for (let i = 0; i < s.length; i++) {
      const ch = /\s/.test(s[i]) ? " " : s[i]
      if (ch === " " && text.endsWith(" ")) continue
      text += ch
      map.push({ node: n, i })
    }
  }
  const at = text.indexOf(needle)
  if (at < 0) return
  const first = map[at], last = map[at + needle.length - 1]
  // Wrap each text node's share of the match separately, so the marks never break the element structure.
  const nodes: Text[] = []
  for (let k = at; k < at + needle.length; k++) if (nodes[nodes.length - 1] !== map[k].node) nodes.push(map[k].node)
  for (const node of nodes) {
    const start = node === first.node ? first.i : 0
    const end = node === last.node ? last.i + 1 : node.data.length
    if (end <= start) continue
    const range = document.createRange()
    range.setStart(node, start)
    range.setEnd(node, end)
    const span = document.createElement("span")
    span.className = m.cls
    span.title = m.title
    span.dataset.mark = ""
    range.surroundContents(span)
  }
}
