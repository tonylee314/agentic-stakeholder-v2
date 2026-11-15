import { useState } from "react"
import { Check, ChevronRight, TriangleAlert, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Refs, Severity } from "@/components/bits"
import { StatusBadge } from "@/components/pipeline"
import type { AgentStates } from "@/lib/agent-state"
import { AGENT_STYLE, PILLARS, pct, plural, store } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { Attempt, Final, Issue } from "@/types"

type Tone = "ok" | "warn" | "bad" | "muted"
const TONE: Record<Tone, string> = {
  ok: "border-success/40 bg-success/10 text-success", warn: "border-warning/40 bg-warning/10 text-warning",
  bad: "border-destructive/40 bg-destructive/10 text-destructive", muted: "text-muted-foreground",
}
const TONE_ICON: Record<Tone, React.ReactNode> = { ok: <Check aria-hidden />, warn: <TriangleAlert aria-hidden />, bad: <X aria-hidden />, muted: null }
const Chip = ({ tone, children, title }: { tone: Tone; children: React.ReactNode; title?: string }) => (
  <Badge variant="outline" title={title} className={cn("font-mono text-[10.5px]", TONE[tone])}>{TONE_ICON[tone]}<span className="truncate">{children}</span></Badge>
)

const REASON: Record<string, string> = {
  initial: "first try", "automatic-check": "redo after the automatic check", validator: "redo after the validator",
}

function gate2(r: Final["pillars"][string]): { tone: Tone; text: string; title: string } {
  const s = r.semantic
  if (!r.auto_passed && !s?.history?.length) return { tone: "muted", text: "skipped", title: "Not judged: it failed the automatic gate" }
  if (!s?.checked) return { tone: "warn", text: "not run", title: s?.error || "The validator returned no verdict for this pillar" }
  if (s.verdict === "pass") return { tone: "ok", text: s.history.length > 1 ? "pass after redo" : "pass", title: "" }
  return { tone: "bad", text: "rejected", title: "The validator found claims the source does not support" }
}

function AttemptLine({ a, i }: { a: Attempt; i: number }) {
  return (
    <li className="flex flex-col gap-0.5 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Chip tone={a.passed ? "ok" : "bad"}>{pct(a.score)}</Chip>
        <b>Try {a.attempt ?? i + 1}</b>
        <span className="text-xs text-muted-foreground">{REASON[a.reason ?? ""] ?? ""}{a.seconds != null ? ` · ${a.seconds}s` : ""}</span>
      </div>
      <div className="font-mono text-[11px] text-muted-foreground">
        grounding {pct(a.grounding)} · coverage {pct(a.coverage)} · completeness {pct(a.completeness)}
      </div>
      {a.error && <div className="text-xs text-muted-foreground">{a.error}</div>}
      {a.invented.length > 0 && <div className="text-xs text-muted-foreground">invented ids: <code>{a.invented.slice(0, 6).join(", ")}</code></div>}
      {a.missing.length > 0 && <div className="text-xs text-muted-foreground">missed {a.missing.length}: <Refs ids={a.missing.slice(0, 5)} /></div>}
      {a.empty_fields.length > 0 && <div className="text-xs text-muted-foreground">empty fields: {a.empty_fields.join(", ")}</div>}
    </li>
  )
}

function IssueLine({ i }: { i: Issue }) {
  return (
    <div className="ml-1 mt-2 min-w-0 border-l-2 pl-3 text-sm">
      <div className="flex flex-wrap items-center gap-2"><Severity level={i.severity} /><b>{i.claim}</b></div>
      {i.problem && <div className="text-muted-foreground">{i.problem}</div>}
      <Refs ids={i.ids} />
    </div>
  )
}

function AgentRow({ id, name, g1, g2, tries, result, children }: {
  id: string; name: string; g1: { tone: Tone; text: string; title?: string }; g2: { tone: Tone; text: string; title?: string }
  tries: number; result: { tone: Tone; text: string }; children: React.ReactNode
}) {
  return (
    <Collapsible className="border">
      <CollapsibleTrigger className="group grid w-full grid-cols-2 items-center gap-x-3 gap-y-2 px-3 py-2.5 text-left hover:bg-muted/50 md:grid-cols-[minmax(130px,1.2fr)_1fr_1.1fr_3.5rem_1fr]">
        <span className="col-span-2 flex items-center gap-2 text-sm font-semibold md:col-span-1">
          <ChevronRight className="size-3.5 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90" />
          <span className={cn("size-2.5", AGENT_STYLE[id].bg)} />{name}
        </span>
        <span><span className="mb-0.5 block text-[10px] text-muted-foreground md:hidden">Gate 1 · automatic</span><Chip tone={g1.tone} title={g1.title}>{g1.text}</Chip></span>
        <span><span className="mb-0.5 block text-[10px] text-muted-foreground md:hidden">Gate 2 · validator</span><Chip tone={g2.tone} title={g2.title}>{g2.text}</Chip></span>
        <span className="text-sm"><span className="mb-0.5 block text-[10px] text-muted-foreground md:hidden">Tries</span>{tries}</span>
        <span><span className="mb-0.5 block text-[10px] text-muted-foreground md:hidden">Result</span><Chip tone={result.tone}>{result.text}</Chip></span>
      </CollapsibleTrigger>
      <CollapsibleContent className="border-t px-4 py-3">{children}</CollapsibleContent>
    </Collapsible>
  )
}

function HowItWorks({ model, threshold }: { model?: string; threshold: number }) {
  return (
    <p className="mb-3 mt-3 max-w-4xl text-sm text-muted-foreground">
      Each pillar must clear two gates before the synthesizer sees it. <b className="text-foreground">Gate 1 · automatic checks</b> (free):
      cited ids exist in the model, key elements are covered, required fields are filled, and the score must reach <b className="text-foreground">{pct(threshold)}</b>.{" "}
      <b className="text-foreground">Gate 2 · validator agent</b>{model ? <> (<b className="text-foreground">{model}</b>)</> : null}: compares each pillar's claims
      with the source file and rejects what the file does not support. A pillar that fails either gate is redone on its own with the
      failure as feedback; pillars that passed are never re-run.
    </p>
  )
}

const NOUN: Record<string, string> = { requirements: "requirement", structure: "structure", behavior: "behavior", packages: "package" }

/** The developer numbers: how big the parsed model is (the model calls are in the summary chips above). */
function RunNumbers({ final }: { final: Final }) {
  const st = final.index.stats
  return (
    <div className="mb-3 flex flex-wrap items-center gap-1.5" aria-label="Model size">
      <Badge variant="secondary" className="font-mono"><b>{st.elements}</b> {st.elements === 1 ? "element" : "elements"}</Badge>
      <Badge variant="secondary" className="font-mono"><b>{st.relations}</b> {st.relations === 1 ? "relation" : "relations"}</Badge>
      {PILLARS.map((p) => (
        <Badge key={p.key} variant="secondary" className="font-mono"><b className={AGENT_STYLE[p.key].text}>{st[p.key]}</b> {st[p.key] === 1 ? NOUN[p.key] : p.name.toLowerCase()}</Badge>
      ))}
    </div>
  )
}

function FinalBody({ final }: { final: Final }) {
  const v = final.validator
  return (
    <>
      <HowItWorks model={v.model} threshold={final.threshold} />
      <RunNumbers final={final} />
      <div className="hidden grid-cols-[minmax(130px,1.2fr)_1fr_1.1fr_3.5rem_1fr] gap-x-3 px-3 pb-1.5 pl-9 font-mono text-[10.5px] uppercase tracking-wider text-muted-foreground md:grid">
        <span>Agent</span><span>Gate 1 · automatic</span><span>Gate 2 · validator</span><span>Tries</span><span>Result</span>
      </div>
      <div className="flex flex-col gap-1.5">
        {PILLARS.map((p) => {
          const r = final.pillars[p.key]
          const s = r.semantic
          const g = gate2(r)
          return (
            <AgentRow key={p.key} id={p.key} name={p.name}
              g1={{ tone: r.auto_passed ? "ok" : "bad", text: pct(r.score), title: `Automatic score; threshold ${pct(final.threshold)}` }}
              g2={g} tries={r.attempts.length}
              result={r.validated ? { tone: "ok", text: "validated" } : r.unchecked ? { tone: "warn", text: "unchecked" } : { tone: "bad", text: "not accepted" }}>
              <div className="grid gap-5 md:grid-cols-2">
                <div>
                  <h4 className="mb-2 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-muted-foreground">Gate 1 · automatic checks</h4>
                  <ol className="flex flex-col gap-3">{r.attempts.map((a, i) => <AttemptLine key={i} a={a} i={i} />)}</ol>
                </div>
                <div>
                  <h4 className="mb-2 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-muted-foreground">Gate 2 · validator</h4>
                  {s?.history?.length ? (
                    <ol className="flex flex-col gap-3">
                      {s.history.map((h) => (
                        <li key={h.round} className="text-sm">
                          <div className="flex items-center gap-2"><Chip tone={h.verdict === "pass" ? "ok" : "bad"}>{h.verdict === "pass" ? "pass" : "revise"}</Chip>
                            <b>Round {h.round}</b>{!h.issues.length && <span className="text-xs text-muted-foreground">no issues</span>}</div>
                          {h.issues.map((i, k) => <IssueLine key={k} i={i} />)}
                        </li>
                      ))}
                    </ol>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      {s?.error ? `Validator unavailable: ${s.error}` : r.auto_passed ? "The validator returned no verdict." : "Not judged, because the pillar failed the automatic gate."}
                    </p>
                  )}
                </div>
              </div>
            </AgentRow>
          )
        })}
        <AgentRow id="synth" name="Synthesizer" g1={{ tone: final.synthesis.validated ? "ok" : "bad", text: pct(final.synthesis.score), title: "Automatic score of the synthesis" }}
          g2={{ tone: "muted", text: "n/a", title: "The synthesizer only collects validated pillars; its own output gets the automatic check" }}
          tries={final.synthesis.attempts.length} result={{ tone: final.synthesis.validated ? "ok" : "bad", text: final.synthesis.validated ? "validated" : "not accepted" }}>
          <h4 className="mb-2 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-muted-foreground">Gate 1 · automatic checks</h4>
          <ol className="flex flex-col gap-3">{final.synthesis.attempts.map((a, i) => <AttemptLine key={i} a={a} i={i} />)}</ol>
        </AgentRow>
      </div>
      <p className="mt-3 font-mono text-[11px] text-muted-foreground">
        Click an agent for its attempts.{v.rounds.length ? ` The validator ran ${v.rounds.length} round${v.rounds.length === 1 ? "" : "s"} (${v.rounds.reduce((a, r) => a + r.seconds, 0).toFixed(0)}s).` : ""}
      </p>
    </>
  )
}

function summary(final: Final) {
  const v = final.validator
  const bad = PILLARS.filter((p) => !final.pillars[p.key].validated && !final.pillars[p.key].unchecked).map((p) => p.name)
  const unchecked = PILLARS.filter((p) => final.pillars[p.key].unchecked).map((p) => p.name)
  const redos = Object.values(final.usage.attempts).reduce((a, b) => a + b, 0) - PILLARS.length
  let tone: "ok" | "warn" | "bad" = "ok"
  let text = `${PILLARS.length - bad.length - unchecked.length} of ${PILLARS.length} pillars validated`
  if (bad.length) { tone = "bad"; text += ` · ${bad.join(", ")} not accepted` }
  if (unchecked.length) { if (!bad.length) tone = "warn"; text += ` · ${unchecked.join(", ")} unchecked${v.available ? "" : " (validator unavailable)"}` }
  else if (bad.length) { /* already reported */ }
  else if (!v.available) { tone = "warn"; text += " · validator unavailable" }
  else if (!final.synthesis.validated) { tone = "warn"; text += " · synthesis did not pass" }
  return { tone, text, attention: tone !== "ok", chips: [
    `validator ${v.model}${v.separate_model ? "" : " (same model as pillars)"}`, `threshold ${pct(final.threshold)}`,
    plural(redos, "redo"), plural(final.usage.llm_calls, "model call") + (final.usage.cached_calls ? ` · ${final.usage.cached_calls} cached` : "")] }
}

/** Collapsible panel under the agent cards: one line when closed, per-agent detail when open.
 *  It opens itself when something needs attention, and remembers the user's choice afterwards. */
export function ValidationPanel({ final, states, threshold }: { final: Final | null; states: AgentStates; threshold: number }) {
  const [pref, setPref] = useState<boolean | null>(() => { const s = store("vOpen"); return s === null ? null : s === "1" })
  const sum = final ? summary(final) : null
  const open = pref ?? false                      // closed until the user opens it; the summary line still flags problems
  const cleared = PILLARS.filter((p) => states.pillars[p.key].state === "passed").length
  const finished = PILLARS.filter((p) => ["passed", "unvalidated", "checked", "validating", "unchecked"].includes(states.pillars[p.key].state)).length
  const liveText = states.validator.state === "waiting" ? `Agents working: ${finished} of ${PILLARS.length} pillars finished`
    : `Validator working: ${cleared} of ${PILLARS.length} pillars cleared`
  const toneCls = !sum ? "text-primary" : sum.tone === "ok" ? "text-success" : sum.tone === "warn" ? "text-warning" : "text-destructive"
  return (
    <Collapsible open={open} onOpenChange={(o) => { setPref(o); store("vOpen", o ? "1" : "0") }}
      className="mx-5 mt-3 bg-card ring-1 ring-foreground/10">
      <CollapsibleTrigger className="group flex w-full flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-3 text-left hover:bg-muted/50">
        <ChevronRight className="size-4 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90" />
        <span className="text-sm font-semibold">Validation</span>
        <span className={cn("font-mono text-xs", toneCls)}>{sum?.text ?? liveText}</span>
        <span className="flex flex-wrap gap-1.5">
          {sum?.chips.map((c) => <Badge key={c} variant="secondary" title={c} className="font-mono text-[10.5px]"><span className="truncate">{c}</span></Badge>)}
        </span>
        <span className="ml-auto text-xs text-muted-foreground group-data-[panel-open]:hidden">Show details</span>
        <span className="ml-auto hidden text-xs text-muted-foreground group-data-[panel-open]:inline">Hide details</span>
      </CollapsibleTrigger>
      <CollapsibleContent className="border-t px-4 pb-4">
        {final ? <FinalBody final={final} /> : (
          <>
            <HowItWorks threshold={threshold} />
            <div className="flex flex-col gap-1.5">
              {PILLARS.map((p) => {
                const st = states.pillars[p.key]
                return (
                  <div key={p.key} className="flex flex-wrap items-center gap-3 border px-3 py-2 text-sm">
                    <span className="flex items-center gap-2 font-semibold"><span className={cn("size-2.5", AGENT_STYLE[p.key].bg)} />{p.name}</span>
                    <StatusBadge state={st.state} />
                    <span className="font-mono text-[11px] text-muted-foreground">
                      {st.score != null ? `automatic ${pct(st.score)}` : ""}{st.attempt ? ` · try ${st.attempt}` : ""}
                    </span>
                  </div>
                )
              })}
            </div>
          </>
        )}
      </CollapsibleContent>
    </Collapsible>
  )
}
