import cytoscape from "cytoscape"
import dagre from "cytoscape-dagre"
import fcose from "cytoscape-fcose"

cytoscape.use(dagre)
cytoscape.use(fcose)

/** The layouts the graphs and the report figures can name (`layout` of a report figure is one of these keys). */
export const LAYOUTS: Record<string, cytoscape.LayoutOptions> = {
  dagre: { name: "dagre", rankDir: "TB", nodeSep: 30, rankSep: 60, padding: 20 } as cytoscape.LayoutOptions,
  "dagre-lr": { name: "dagre", rankDir: "LR", nodeSep: 24, rankSep: 70, padding: 20 } as cytoscape.LayoutOptions,
  fcose: { name: "fcose", quality: "proof", animate: false, randomize: true, nodeDimensionsIncludeLabels: true,
    nodeRepulsion: 30000, idealEdgeLength: 110, nodeSeparation: 90, nestingFactor: 0.4, gravity: 0.15,
    gravityCompound: 1.2, numIter: 4000, padding: 24, packComponents: true, tile: true } as cytoscape.LayoutOptions,
}

export { cytoscape }
