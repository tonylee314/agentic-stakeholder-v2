import { useEffect, useRef, useState } from "react"
import { expectedSeconds, type EtaKind } from "@/lib/eta"

/** Feedback while a language model works. The bar is an estimate from earlier calls, not a measurement: it rises quickly, slows down and
 *  never reaches the end, so it cannot claim "done" before the answer arrives. It moves with `transform` only. */
export function LlmProgress({ kind, label }: { kind: EtaKind; label: string }) {
  const expected = useRef(expectedSeconds(kind)).current
  const start = useRef(Date.now())
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setElapsed((Date.now() - start.current) / 1000), 250)
    return () => clearInterval(t)
  }, [])
  const p = 0.92 * (1 - Math.exp((-2 * elapsed) / expected))
  const slow = elapsed > expected * 1.5
  const secs = Math.floor(elapsed)
  return (
    <div role="status" className="flex flex-col gap-1.5">
      <div role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuetext={`${secs} seconds so far, about ${Math.round(expected)} expected`}
        className="h-1.5 w-full overflow-hidden bg-muted">
        <div className="h-full w-full origin-left bg-primary transition-transform duration-300 ease-linear" style={{ transform: `scaleX(${p})` }} />
      </div>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-xs text-muted-foreground">
        <span>{label}</span>
        <span className="font-mono tabular-nums">
          {secs} s · {slow ? "taking longer than usual" : `usually about ${Math.round(expected)} s`}
        </span>
      </div>
    </div>
  )
}
