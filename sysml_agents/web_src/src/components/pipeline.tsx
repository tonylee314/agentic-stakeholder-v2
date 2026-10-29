import { Loader2 } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { AgentState, Live } from "@/hooks/use-analysis"
import { STATUS, type AgentStates } from "@/lib/agent-state"
import { AGENT_STYLE, PILLARS, pct } from "@/lib/sysml"
import { cn } from "@/lib/utils"

/** Status word with a plain-language definition on hover or focus. */
export function StatusBadge({ state }: { state: AgentState }) {
  const s = STATUS[state]
  const spin = state === "running" || state === "validating"
  return (
    <Tooltip>
      <TooltipTrigger render={<span tabIndex={0} className="inline-flex rounded-full outline-none focus-visible:ring-2 focus-visible:ring-ring" />}>
        <Badge variant="outline" className={cn("font-mono text-[10px] uppercase", s.cls)}>
          {spin && <Loader2 className="animate-spin" />}
          {s.label}
        </Badge>
      </TooltipTrigger>
      <TooltipContent>{s.help}</TooltipContent>
    </Tooltip>
  )
}

function AgentCard({ id, name, st, className }: { id: string; name: string; st: Live; className?: string }) {
  const sub = st.sub ?? (st.score != null ? `score ${pct(st.score)} · try ${st.attempt}` : st.attempt ? `try ${st.attempt}` : " ")
  return (
    <Card size="sm" className={cn("min-w-0 gap-1 border-t-4 py-3", AGENT_STYLE[id].top, className)}>
      <CardContent className="flex flex-col gap-1">
        <div className="flex items-center justify-between gap-2">
          <span className="truncate text-sm font-semibold">{name}</span>
          <StatusBadge state={st.state} />
        </div>
        <div className="truncate font-mono text-[11px] text-muted-foreground">{sub}</div>
      </CardContent>
    </Card>
  )
}

const Arrow = () => <div aria-hidden className="hidden place-items-center font-mono text-muted-foreground lg:grid">→</div>

/** Four pillar agents, then the validator, then the synthesizer. */
export function PipelineStrip({ states }: { states: AgentStates }) {
  return (
    <div className="grid grid-cols-2 gap-2 px-5 pt-4 lg:grid-cols-[repeat(4,minmax(0,1fr))_1.25rem_minmax(0,1fr)_1.25rem_minmax(0,1.1fr)]" aria-live="polite">
      {PILLARS.map((p) => <AgentCard key={p.key} id={p.key} name={p.name} st={states.pillars[p.key]} />)}
      <Arrow />
      <AgentCard id="validator" name="Validator" st={states.validator} className="col-span-2 lg:col-span-1" />
      <Arrow />
      <AgentCard id="synth" name="Synthesizer" st={states.synth} className="col-span-2 lg:col-span-1" />
    </div>
  )
}
