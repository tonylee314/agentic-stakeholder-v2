import { useEffect, useRef } from "react"
import cytoscape from "cytoscape"
import dagre from "cytoscape-dagre"
import fcose from "cytoscape-fcose"
import { Maximize2, ZoomIn, ZoomOut } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { Empty } from "@/components/bits"
import { useIsDark } from "@/hooks/use-dark"
import { DARK, LIGHT, graphStyle } from "@/lib/graph-style"
import type { Json } from "@/types"

cytoscape.use(dagre)
cytoscape.use(fcose)

const LAYOUTS: Record<string, cytoscape.LayoutOptions> = {
  dagre: { name: "dagre", rankDir: "TB", nodeSep: 30, rankSep: 60, padding: 20 } as cytoscape.LayoutOptions,
  "dagre-lr": { name: "dagre", rankDir: "LR", nodeSep: 24, rankSep: 70, padding: 20 } as cytoscape.LayoutOptions,
  fcose: { name: "fcose", quality: "proof", animate: false, randomize: true, nodeDimensionsIncludeLabels: true,
    nodeRepulsion: 30000, idealEdgeLength: 110, nodeSeparation: 90, nestingFactor: 0.4, gravity: 0.15,
    gravityCompound: 1.2, numIter: 4000, padding: 24, packComponents: true, tile: true } as cytoscape.LayoutOptions,
}

interface Props { elements: Json[]; layout: keyof typeof LAYOUTS; selected: string | null; onSelect: (id: string) => void }

/** Cytoscape graph: click a node or edge to inspect it, the rest dims; Fit/zoom buttons for navigation. */
export function Graph({ elements, layout, selected, onSelect }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const cy = useRef<cytoscape.Core | null>(null)
  const pick = useRef(onSelect)
  const dark = useIsDark()
  useEffect(() => { pick.current = onSelect }, [onSelect])

  useEffect(() => {
    if (!host.current || !elements.length) return
    const c = cytoscape({ container: host.current, elements, style: graphStyle(dark ? DARK : LIGHT),
      wheelSensitivity: 0.25, minZoom: 0.2, maxZoom: 3 })
    try { c.layout(LAYOUTS[layout]).run() } catch { c.layout({ name: "cose", animate: false, padding: 20 } as cytoscape.LayoutOptions).run() }
    c.on("tap", "node", (e) => { const r = e.target.data("ref"); if (r) pick.current(r) })
    c.on("tap", "edge", (e) => { const r = e.target.data("ref"); if (r) pick.current(r) })
    cy.current = c
    return () => { c.destroy(); cy.current = null }
  }, [elements, layout, dark])

  useEffect(() => {
    const c = cy.current
    if (!c) return
    c.elements().removeClass("sel dim")
    if (!selected) return
    const n = c.nodes().filter((x) => x.data("ref") === selected)
    if (!n.length) return
    n.addClass("sel")
    const hood = n.closedNeighborhood().union(n.ancestors()).union(n.descendants())
    c.elements().not(hood).not(hood.ancestors()).addClass("dim")
  }, [selected, elements, layout, dark])

  if (!elements.length) return <Empty>Nothing of this kind in the model.</Empty>
  const tool = (label: string, icon: React.ReactNode, run: (c: cytoscape.Core) => void) => (
    <Tooltip>
      <TooltipTrigger render={<Button type="button" variant="outline" size="icon-sm" aria-label={label}
        onClick={() => cy.current && run(cy.current)} />}>{icon}</TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  )
  return (
    <div className="relative">
      <div ref={host} className="h-[420px] rounded-lg border bg-card sm:h-[600px]" />
      <div className="absolute right-2 top-2 flex flex-col gap-1">
        {tool("Fit to screen", <Maximize2 />, (c) => c.fit(undefined, 24))}
        {tool("Zoom in", <ZoomIn />, (c) => c.zoom({ level: c.zoom() * 1.25, renderedPosition: { x: c.width() / 2, y: c.height() / 2 } }))}
        {tool("Zoom out", <ZoomOut />, (c) => c.zoom({ level: c.zoom() / 1.25, renderedPosition: { x: c.width() / 2, y: c.height() / 2 } }))}
      </div>
    </div>
  )
}
