import type cytoscape from "cytoscape"

// Cytoscape cannot parse the theme's oklch() tokens, so graphs get their own hex palette per theme.
export interface Palette {
  text: string; muted: string; border: string; surface: string; s2: string; acc: string
  req: string; st: string; beh: string; pk: string; ok: string
}
// Same values as the tokens in index.css (surfaces are the neutral card and muted colours; acc is Burnt Orange).
export const LIGHT: Palette = { text: "#0A0A0A", muted: "#6B6E71", border: "#D9DADB", surface: "#FFFFFF", s2: "#F5F5F5",
  acc: "#E5751F", req: "#B10B69", st: "#007B6D", beh: "#2256BB", pk: "#6F41C1", ok: "#137738" }
export const DARK: Palette = { text: "#FAFAFA", muted: "#A1A1A1", border: "#2E3033", surface: "#171717", s2: "#262626",
  acc: "#E5751F", req: "#FF7EB6", st: "#72DAC9", beh: "#6FA2FF", pk: "#B591FF", ok: "#5FD37F" }

export function graphStyle(c: Palette): cytoscape.StylesheetJson {
  const kindColor = (k: string) =>
    /requirement|verification|concern/.test(k) ? c.req
      : /state|action|use case|actor|start|subject/.test(k) ? c.beh
      : /package/.test(k) ? c.pk : c.st
  const style = [
    { selector: "node", style: { label: "data(label)", "font-size": 11, "font-family": '"Geist Variable", system-ui, sans-serif',
      color: c.text, "text-valign": "center", "text-halign": "center", "text-wrap": "wrap", "text-max-width": 140,
      "background-color": c.surface, "border-width": 1.5, "border-color": (n: cytoscape.NodeSingular) => kindColor(n.data("kind")),
      shape: "rectangle", width: "label", height: "label", padding: 10 } },
    { selector: "node[kind = 'part def'], node[kind = 'requirement def'], node[kind = 'state def'], node[kind = 'action def'], node[kind = 'use case def']",
      style: { "border-width": 2.5 } },
    { selector: ":parent", style: { "text-valign": "top", "text-halign": "center", "background-color": c.s2,
      "background-opacity": 0.55, padding: 18, "font-weight": 600, "text-margin-y": -4 } },
    { selector: "node[kind = 'root']", style: { "border-color": c.acc, "border-width": 2.5, "background-opacity": 0.25 } },
    { selector: "node[kind = 'port']", style: { shape: "rectangle", width: 14, height: 14, padding: 0, "font-size": 9,
      "text-valign": "bottom", "text-margin-y": 3, color: c.muted, "background-color": c.st, "border-color": c.st } },
    { selector: "node[?conjugated]", style: { "background-color": c.surface } },
    { selector: "node[kind = 'start']", style: { shape: "rectangle", width: 14, height: 14, padding: 0,
      "background-color": c.text, "border-color": c.text, label: "" } },
    { selector: "node[kind = 'use case'], node[kind = 'use case def']", style: { "border-style": "dashed", padding: 14 } },
    { selector: "node[kind = 'actor']", style: { "border-style": "double", "border-width": 4 } },
    { selector: "edge", style: { width: 1.5, "line-color": c.muted, "target-arrow-color": c.muted, "target-arrow-shape": "triangle",
      "curve-style": "bezier", label: "data(label)", "font-size": 9.5, color: c.muted, "text-background-color": c.surface,
      "text-background-opacity": 1, "text-background-padding": 2, "arrow-scale": 0.9 } },
    { selector: "edge[kind = 'composition']", style: { "source-arrow-shape": "diamond", "source-arrow-color": c.st,
      "source-arrow-fill": "filled", "target-arrow-shape": "vee", "line-color": c.st } },
    { selector: "edge[kind = 'port']", style: { "line-style": "dotted", "target-arrow-shape": "none" } },
    { selector: "edge[kind = 'specializes']", style: { "target-arrow-shape": "triangle", "target-arrow-fill": "hollow" } },
    { selector: "edge[kind = 'connect']", style: { "target-arrow-shape": "none", "line-color": c.st, width: 2.5 } },
    { selector: "edge[kind = 'flow']", style: { "line-style": "dashed", "line-color": c.acc, "target-arrow-color": c.acc } },
    { selector: "edge[kind = 'bind']", style: { "line-style": "dashed", "target-arrow-shape": "none" } },
    { selector: "edge[kind = 'satisfy']", style: { "line-style": "dashed", "line-color": c.ok, "target-arrow-color": c.ok, color: c.ok } },
    { selector: "edge[kind = 'verify']", style: { "line-style": "dashed", "line-color": c.req, "target-arrow-color": c.req, color: c.req } },
    { selector: "node[?unmet]", style: { "border-style": "dashed" } },
    // flows figure: what passes between parts (solid, labeled in words) and an inlet nothing is connected to (a stub)
    { selector: "edge[kind = 'passes']", style: { width: 2, color: c.text } },
    { selector: "edge[kind = 'open']", style: { "line-style": "dashed", width: 2 } },
    { selector: "node[kind = 'stub']", style: { width: 8, height: 8, padding: 0, "background-color": c.muted, "border-width": 0,
      "text-halign": "left", "text-valign": "center", "text-margin-x": -6, "text-justification": "right", color: c.text } },
    { selector: "edge[kind = 'defined_by']", style: { "line-style": "dotted" } },
    { selector: "edge[kind = 'transition'], edge[kind = 'initial'], edge[kind = 'succession']",
      style: { "line-color": c.beh, "target-arrow-color": c.beh, color: c.text } },
    { selector: ".sel", style: { "border-color": c.acc, "border-width": 3.5, "underlay-color": c.acc, "underlay-opacity": 0.18,
      "underlay-padding": 6, "underlay-shape": "rectangle" } },
    { selector: ".dim", style: { opacity: 0.4 } },
  ]
  return style as unknown as cytoscape.StylesheetJson
}
