import { useEffect, useRef } from "react"
import { useApp } from "@/lib/app-context"
import { cn } from "@/lib/utils"

export function SourceView() {
  const { final, elements, selected } = useApp()
  const line = selected ? elements[selected]?.line : undefined
  const hl = useRef<HTMLSpanElement>(null)
  useEffect(() => { hl.current?.scrollIntoView({ block: "center" }) }, [line])
  return (
    <pre className="overflow-x-auto border bg-muted/40 py-2 font-mono text-[12.5px] leading-relaxed">
      {final.source.split("\n").map((l, i) => (
        <span key={i} ref={line === i + 1 ? hl : undefined} className={cn("block whitespace-pre pr-3", line === i + 1 && "bg-highlight/15")}>
          <span className="mr-3 inline-block w-11 select-none border-r pr-3 text-right text-muted-foreground">{i + 1}</span>{l || " "}
        </span>
      ))}
    </pre>
  )
}
