// A port: a small square on the border of its part (or on the frame). Filled when not conjugated, hollow when conjugated,
// with a tiny chevron for the direction. The name is written outside the box, above the line that leaves the port.
import { TXT, textWidth } from "../measure"
import type { ShapeDef } from "./registry"

export const PORT = 10

export const portShape: ShapeDef = {
  // The layout places a port as a square; this is the room its label needs outside the box.
  measure: (node) => ({ w: PORT + 4 + textWidth(node.label || node.name, "port"), h: PORT, header: 0, footer: 0 }),
  render: ({ node, x, y, side = "EAST" }) => {
    const filled = !node.conjugated
    const dir = node.direction
    const toRight = side === "NORTH" || side === "SOUTH" ? null : dir === "in" ? side === "WEST" : dir === "out" ? side === "EAST" : null
    const cy = y + PORT / 2
    const cx = x + PORT / 2
    const chevron = toRight === null
      ? null
      : toRight
        ? `M${cx - 1.8} ${cy - 2.4} L${cx + 2} ${cy} L${cx - 1.8} ${cy + 2.4} Z`
        : `M${cx + 1.8} ${cy - 2.4} L${cx - 2} ${cy} L${cx + 1.8} ${cy + 2.4} Z`
    // a port on the frame writes its name inside the frame, so the label is never cut off at the edge of the picture
    const toLeft = side === "WEST" ? !node.boundary : side === "EAST" ? !!node.boundary : false
    const vertical = side === "NORTH" || side === "SOUTH"
    const lx = vertical ? x + PORT + 4 : toLeft ? x - 4 : x + PORT + 4
    const ly = side === "SOUTH" ? y + PORT + 2 : side === "NORTH" ? y + 8 : y + 1
    return (
      <>
        <rect className={filled ? "dg-port dg-port-filled" : "dg-port dg-port-hollow"} x={x} y={y} width={PORT} height={PORT} />
        {chevron && <path className={filled ? "dg-port-chev-on" : "dg-port-chev"} d={chevron} />}
        {node.name && (
          <text className="dg-t-port" x={lx} y={ly} textAnchor={toLeft ? "end" : "start"} {...TXT.port}>{node.label || node.name}</text>
        )}
      </>
    )
  },
}
