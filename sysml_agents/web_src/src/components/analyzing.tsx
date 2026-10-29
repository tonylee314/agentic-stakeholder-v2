import { Check, Circle, Loader2 } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import type { AgentStates } from "@/lib/agent-state"
import { PILLARS } from "@/lib/sysml"
import { cn } from "@/lib/utils"

type Step = "done" | "active" | "todo"

const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`

/** What the user sees during the 1 to 3 minute run: a stage checklist, elapsed time and a plain-language activity log. */
export function Analyzing({ filename, parsed, states, log, elapsed }: { filename: string; parsed: string; states: AgentStates; log: string[]; elapsed: number }) {
  const pillarStates = PILLARS.map((p) => states.pillars[p.key].state)
  const working = pillarStates.some((s) => s === "running" || s === "failed")
  const pillarsDone = pillarStates.every((s) => s !== "waiting" && s !== "running" && s !== "failed")
  const vs = states.validator.state, ss = states.synth.state
  const steps: { label: string; detail: string; state: Step }[] = [
    { label: "Read the file", detail: parsed || "parsing", state: parsed ? "done" : "active" },
    { label: "Four pillar agents, in parallel", detail: "Requirements, Structure, Behavior, Packages",
      state: pillarsDone ? "done" : working || parsed ? "active" : "todo" },
    { label: "Validator checks the claims against your file", detail: states.validator.sub ?? "starts when the pillars finish",
      state: vs === "waiting" ? "todo" : vs === "running" || vs === "failed" ? "active" : "done" },
    { label: "Synthesizer collects the validated pillars", detail: "builds the overview, story and learning path",
      state: ss === "waiting" ? "todo" : ss === "running" ? "active" : "done" },
  ]
  return (
    <Card className="py-5">
      <CardContent className="flex flex-col gap-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-xl font-semibold tracking-tight">Analyzing {filename}</h2>
            <p className="text-sm text-muted-foreground">A first analysis usually takes 1 to 3 minutes. The same file opens instantly next time.</p>
          </div>
          <span className="font-mono text-2xl tabular-nums" aria-label={`${elapsed} seconds elapsed`}>{mmss(elapsed)}</span>
        </div>
        <ol className="flex flex-col gap-3">
          {steps.map((s) => (
            <li key={s.label} className="flex items-start gap-3">
              <span className="mt-0.5">
                {s.state === "done" ? <Check className="size-4 text-success" /> : s.state === "active" ? <Loader2 className="size-4 animate-spin text-primary" /> : <Circle className="size-4 text-muted-foreground/50" />}
              </span>
              <div className={cn(s.state === "todo" && "text-muted-foreground")}>
                <div className="text-sm font-medium">{s.label}</div>
                <div className="text-xs text-muted-foreground">{s.detail}</div>
              </div>
            </li>
          ))}
        </ol>
        <div>
          <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Activity</h3>
          <div role="log" className="max-h-64 overflow-y-auto font-mono text-xs text-muted-foreground">
            {log.map((l, i) => <div key={i} className="py-0.5"><span className="text-primary">›</span> {l}</div>)}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
