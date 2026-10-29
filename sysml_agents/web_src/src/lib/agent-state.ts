import type { AgentState, Live } from "@/hooks/use-analysis"
import { PILLARS } from "@/lib/sysml"
import type { Final } from "@/types"

export const STATUS: Record<AgentState, { label: string; cls: string; help: string }> = {
  waiting: { label: "waiting", cls: "text-muted-foreground", help: "Not started yet." },
  running: { label: "running", cls: "text-primary", help: "The agent is working." },
  checked: { label: "auto ✓", cls: "text-primary", help: "Passed the automatic checks; waiting for the validator." },
  validating: { label: "validating", cls: "text-primary", help: "The validator is comparing this pillar's claims with your file." },
  passed: { label: "validated", cls: "text-success", help: "Passed both gates: the automatic checks and the validator." },
  failed: { label: "redo", cls: "text-warning", help: "Did not pass a gate. It is being redone on its own, with feedback." },
  unvalidated: { label: "unvalidated", cls: "text-destructive", help: "Still failing after the allowed redos. Shown for reference, not used by the synthesizer." },
  unchecked: { label: "unchecked", cls: "text-warning", help: "Passed the automatic checks, but the validator did not review it. Shown for reference; not used by the synthesizer." },
}

export interface AgentStates { pillars: Record<string, Live>; validator: Live; synth: Live }

/** One view of every agent, from the live event stream while running and from final.json once done. */
export function agentStates(final: Final | null, live: Record<string, Live>, validator: Live | null, synth: Live | null): AgentStates {
  if (!final) {
    return { pillars: Object.fromEntries(PILLARS.map((p) => [p.key, live[p.key] ?? { state: "waiting" as const }])),
      validator: validator ?? { state: "waiting", sub: "after the pillars", pct: 0 }, synth: synth ?? { state: "waiting" } }
  }
  const pillars = Object.fromEntries(PILLARS.map((p) => {
    const r = final.pillars[p.key]
    const state: AgentState = r.validated ? "passed" : r.unchecked ? "unchecked" : "unvalidated"
    return [p.key, { state, attempt: r.attempts.length, score: r.score }]
  }))
  const v = final.validator
  const verdicts = PILLARS.map((p) => final.pillars[p.key].semantic?.verdict)
  const vstate: AgentState = !v.available ? "unchecked" : verdicts.includes("revise") ? "unvalidated" : "passed"
  return {
    pillars,
    validator: { state: vstate, sub: `${v.model} · ${v.rounds.length} round${v.rounds.length === 1 ? "" : "s"}`,
      pct: (verdicts.filter((x) => x === "pass").length / PILLARS.length) * 100 },
    synth: { state: final.synthesis.validated ? "passed" : "unvalidated", attempt: final.synthesis.attempts.length, score: final.synthesis.score },
  }
}
