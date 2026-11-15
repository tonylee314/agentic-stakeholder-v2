import { useState } from "react"
import { Check, ChevronRight } from "lucide-react"
import { PipelineStrip } from "@/components/pipeline"
import { ValidationPanel } from "@/components/validation-panel"
import type { AgentStates } from "@/lib/agent-state"
import { PILLARS } from "@/lib/sysml"
import type { Final } from "@/types"

/** A clean run: every pillar validated and the synthesis validated. Anything else (failed, unchecked, validator unavailable) is not clean. */
export function isClean(final: Final): boolean {
  return PILLARS.every((p) => final.pillars[p.key].validated && !final.pillars[p.key].unchecked) && final.synthesis.validated
}

/** The agent strip and the validation panel. After a clean run they fold into one status line that opens on click.
 *  When anything failed or is unchecked, or while the run is still going, they are shown in full as before. */
export function AnalysisStatus({ final, states }: { final: Final | null; states: AgentStates }) {
  const [open, setOpen] = useState(false)
  const full = (
    <>
      <PipelineStrip states={states} />
      <ValidationPanel final={final} states={states} threshold={final?.threshold ?? 0.8} />
    </>
  )
  if (!final || !isClean(final)) return full
  return (
    <div data-no-print>
      <button type="button" aria-expanded={open} aria-controls="analysis-details" onClick={() => setOpen(!open)}
        className="press mx-5 mt-3 flex w-[calc(100%-2.5rem)] flex-wrap items-center gap-x-2 gap-y-1 border bg-card px-4 py-2.5 text-left text-sm hover:bg-muted/50">
        <Check aria-hidden className="size-4 shrink-0 text-success" />
        <span className="font-mono text-xs text-success">{PILLARS.length} of {PILLARS.length} pillars validated · synthesis validated</span>
        <span className="ml-auto flex items-center gap-1 text-xs text-muted-foreground">
          {open ? "Hide details" : "Details"}
          <ChevronRight aria-hidden className={"size-3.5 transition-transform duration-150 ease-out " + (open ? "rotate-90" : "")} />
        </span>
      </button>
      <div id="analysis-details" hidden={!open}>{open && full}</div>
    </div>
  )
}
