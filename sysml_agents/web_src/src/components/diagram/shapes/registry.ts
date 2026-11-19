// The shape registry. A shape says how big a node is and how it is drawn; the layout and the canvas know only this interface.
// A new diagram type adds its shapes with `registerShape` (see shapes/index.ts) and touches nothing else.
import type { ReactNode } from "react"
import type { DiagramNode } from "@/types"

export interface Measured {
  /** Smallest width the content needs. */
  w: number
  /** Height of a leaf node. For a node with children this is only the header and footer (the children fill the rest). */
  h: number
  /** Space above the children (title block). */
  header: number
  /** Space below the children (compartments). */
  footer: number
}

export interface ShapeRenderProps {
  node: DiagramNode
  /** Absolute position and final size on the canvas. */
  x: number
  y: number
  w: number
  h: number
  header: number
  footer: number
  /** The node has children drawn inside it. */
  container: boolean
  /** Which side of its owner a port sits on (ports only). */
  side?: Side
  selected: boolean
  /** Open the diagram a marker points to. */
  onOpen?: (diagramId: string) => void
}

export type Side = "WEST" | "EAST" | "NORTH" | "SOUTH"

export interface ShapeDef {
  /** Content size of a node of this shape. */
  measure(node: DiagramNode): Measured
  render(p: ShapeRenderProps): ReactNode
  /** A small sample of the shape for the legend, drawn in a 24 px wide box whose left edge is x and whose middle is y. */
  legend?(x: number, y: number): ReactNode
}

const shapes = new Map<string, ShapeDef>()
let fallback: ShapeDef | null = null

export function registerShape(name: string, def: ShapeDef, isFallback = false): void {
  shapes.set(name, def)
  if (isFallback) fallback = def
}
export function getShape(name: string): ShapeDef {
  const s = shapes.get(name) ?? fallback
  if (!s) throw new Error(`no shape registered for "${name}"`)
  return s
}
export const hasShape = (name: string) => shapes.has(name)

/** Shapes drawn on the border of their owner and laid out as ELK ports: a port, and a parameter of a constraint block. */
export const isPortShape = (shape: string) => shape === "port" || shape === "parameter"
