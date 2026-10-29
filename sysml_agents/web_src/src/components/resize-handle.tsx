import { useRef } from "react"

const STEP = 24

/** A draggable divider between the views and the side panel. Drag it, or focus it and use the arrow keys;
 *  double-click (or Home) resets the width. Hidden on narrow screens, where the panel sits below the views. */
export function ResizeHandle({ width, min, max, onChange, onReset }: {
  width: number
  min: number
  max: number
  onChange: (w: number) => void
  onReset: () => void
}) {
  const drag = useRef<{ x: number; w: number } | null>(null)
  return (
    <div
      role="separator" aria-orientation="vertical" aria-label="Resize the side panel" tabIndex={0}
      aria-valuenow={Math.round(width)} aria-valuemin={min} aria-valuemax={max}
      title="Drag to resize. Double-click to reset."
      className="group hidden cursor-col-resize touch-none select-none items-stretch justify-center outline-none lg:flex"
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); drag.current = { x: e.clientX, w: width } }}
      onPointerMove={(e) => { if (drag.current) onChange(drag.current.w + (drag.current.x - e.clientX)) }}
      onPointerUp={(e) => { drag.current = null; e.currentTarget.releasePointerCapture(e.pointerId) }}
      onPointerCancel={() => { drag.current = null }}
      onDoubleClick={onReset}
      onKeyDown={(e) => {
        if (e.key === "ArrowLeft") { e.preventDefault(); onChange(width + STEP) }
        else if (e.key === "ArrowRight") { e.preventDefault(); onChange(width - STEP) }
        else if (e.key === "Home") { e.preventDefault(); onReset() }
      }}
    >
      <span className="my-1 flex w-3 items-center justify-center rounded-full transition-colors group-hover:bg-muted group-focus-visible:bg-muted group-focus-visible:ring-2 group-focus-visible:ring-ring">
        <span className="h-10 w-1 rounded-full bg-border transition-colors group-hover:bg-primary group-focus-visible:bg-primary" />
      </span>
    </div>
  )
}
