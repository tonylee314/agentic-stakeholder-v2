import { useCallback, useEffect, useRef, useState } from "react"
import { ALLOWED_EXT, MAX_UPLOAD, PILLARS, api, pct } from "@/lib/sysml"
import type { Final } from "@/types"

export type AgentState =
  | "waiting" | "running" | "checked" | "validating" | "passed" | "failed" | "unvalidated" | "unchecked"
export interface Live { state: AgentState; attempt?: number; score?: number; sub?: string; pct?: number }
export type Phase = "idle" | "running" | "done" | "error"

const pillarName = (k: string) => PILLARS.find((p) => p.key === k)?.name ?? k

/** One analysis from upload to result: starts the job, follows its server-sent events, loads final.json. */
export function useAnalysis() {
  const [phase, setPhase] = useState<Phase>("idle")
  const [filename, setFilename] = useState("")
  const [live, setLive] = useState<Record<string, Live>>({})
  const [validator, setValidator] = useState<Live | null>(null)
  const [synth, setSynth] = useState<Live | null>(null)
  const [parsed, setParsed] = useState("")
  const [log, setLog] = useState<string[]>([])
  const [final, setFinal] = useState<Final | null>(null)
  const [error, setError] = useState("")
  const [elapsed, setElapsed] = useState(0)
  const es = useRef<EventSource | null>(null)
  const cleared = useRef(new Set<string>())      // pillars the validator has accepted so far

  const say = (t: string) => setLog((l) => [...l, t])
  const patch = (p: string, v: Partial<Live>) => setLive((l) => ({ ...l, [p]: { ...(l[p] ?? { state: "waiting" }), ...v } }))

  const load = useCallback(async (key: string) => {
    try {
      const f = await api<Final>(`/api/results/${encodeURIComponent(key)}`)
      setFinal(f); setFilename(f.filename); setPhase("done")
      history.replaceState(null, "", `#k=${key}`)
    } catch (e) {
      setError((e as Error).message); setPhase("error")
    }
  }, [])

  const reset = useCallback(() => {
    es.current?.close()
    cleared.current = new Set()
    setPhase("idle"); setFinal(null); setLive({}); setValidator(null); setSynth(null); setLog([]); setParsed("")
    setError(""); setElapsed(0); setFilename("")
    history.replaceState(null, "", location.pathname)
  }, [])

  /** Returns a message when the file is rejected before upload (shown on the landing page). */
  const start = useCallback(async (src: { file?: File; example?: string }): Promise<string | null> => {
    const f = src.file
    if (f) {
      if (!ALLOWED_EXT.some((e) => f.name.toLowerCase().endsWith(e)))
        return `"${f.name}" is not a SysML text file. Choose a .sysml, .kerml or .txt file in the textual notation (not XMI or JSON).`
      if (f.size === 0) return `"${f.name}" is empty.`
      if (f.size > MAX_UPLOAD)
        return `"${f.name}" is ${(f.size / 1048576).toFixed(1)} MB and the limit is 2 MB. Remove generated sections or split the model, then try again.`
    }
    es.current?.close()
    cleared.current = new Set()
    setLive({}); setValidator(null); setSynth(null); setLog([]); setParsed(""); setFinal(null); setError(""); setElapsed(0)
    setFilename(f ? f.name : src.example!)
    setPhase("running")                           // instant feedback; the job id arrives a moment later

    const fd = new FormData()
    if (f) fd.append("file", f); else fd.append("example", src.example!)
    let jobId: string
    try {
      jobId = (await api<{ job_id: string }>("/api/analyze", { method: "POST", body: fd })).job_id
    } catch (e) {
      setError((e as Error).message); setPhase("error")
      return null
    }
    const source = new EventSource(`/api/jobs/${jobId}/events`)
    es.current = source
    // the browser also fires a data-less native "error" on connection trouble; only our own events carry data
    const on = (name: string, fn: (d: any) => void) =>   // eslint-disable-line @typescript-eslint/no-explicit-any
      source.addEventListener(name, (m) => { const d = (m as MessageEvent).data; if (d) fn(JSON.parse(d)) })

    on("parsed", (d) => { setParsed(`${d.stats.elements} elements, ${d.stats.relations} relations`); say(`Read the file: ${d.stats.elements} elements, ${d.stats.relations} relations${d.warnings.length ? `, ${d.warnings.length} parser notes` : ""}`) })
    on("cached", () => say("Same file analyzed before: loading the saved result (no model calls)."))
    on("pillar_started", (d) => { patch(d.pillar, { state: "running", attempt: d.attempt }); say(`${pillarName(d.pillar)}: try ${d.attempt}${d.reason === "validator" ? ", redo after the validator" : ""}`) })
    on("pillar_passed", (d) => { patch(d.pillar, { state: "checked", attempt: d.attempt, score: d.score }); say(`${pillarName(d.pillar)}: automatic score ${pct(d.score)}, passed`) })
    on("pillar_failed", (d) => { patch(d.pillar, { state: d.will_retry ? "failed" : "unvalidated", attempt: d.attempt, score: d.score }); say(`${pillarName(d.pillar)}: automatic score ${pct(d.score)}, ${d.will_retry ? "below the threshold, redoing this pillar only" : "kept as unvalidated"}`) })
    on("validator_started", (d) => {
      setValidator({ state: "running", sub: `${d.model} · round ${d.round}`, pct: (cleared.current.size / PILLARS.length) * 100 })
      for (const p of d.pillars as string[]) patch(p, { state: "validating" })
      say(`Validator (${d.model}), round ${d.round}: checking ${d.pillars.map(pillarName).join(", ")} against the file`)
    })
    on("validator_verdicts", (d) => {
      if (d.error) {
        setValidator({ state: "unchecked", sub: "validator unavailable", pct: 0 })
        setLive((l) => Object.fromEntries(Object.entries(l).map(([k, v]) => [k, v.state === "validating" ? { ...v, state: "checked" as const } : v])))
        say(`Validator failed, keeping the automatic results only: ${d.error}`)
        return
      }
      let redo = 0
      for (const [p, v] of Object.entries(d.verdicts as Record<string, { verdict: string; issues: number; will_redo?: boolean }>)) {
        const rejected = v.verdict === "revise"
        if (!rejected) cleared.current.add(p)
        if (rejected && v.will_redo) redo++
        patch(p, { state: rejected ? (v.will_redo ? "failed" : "unvalidated") : "passed" })
        say(`Validator: ${pillarName(p)} ${rejected ? "rejected" : "accepted"}${v.issues ? ` (${v.issues} issue${v.issues === 1 ? "" : "s"})` : ""}${rejected && v.will_redo ? ", redoing this pillar only" : ""}`)
      }
      setValidator((v) => ({ state: redo ? "failed" : "passed", sub: v?.sub, pct: (cleared.current.size / PILLARS.length) * 100 }))
    })
    on("synth_started", () => { setSynth({ state: "running" }); say("Synthesizer: collecting the validated pillars") })
    on("synth_scored", (d) => setSynth({ state: d.passed ? "passed" : "failed", attempt: d.attempt, score: d.score }))
    on("done", (d) => { source.close(); void load(d.key) })
    on("error", (d) => { source.close(); setError(d.message); setPhase("error") })
    return null
  }, [load])

  useEffect(() => {                               // keep time visible while the job runs
    if (phase !== "running") return
    const t = setInterval(() => setElapsed((e) => e + 1), 1000)
    return () => clearInterval(t)
  }, [phase])

  useEffect(() => {
    document.title = phase === "running" ? "Analyzing… · SysML Lens"
      : phase === "done" ? `${filename} · SysML Lens` : "SysML Lens"
  }, [phase, filename])

  useEffect(() => {                               // reopen a result from the URL hash
    const m = location.hash.match(/k=([0-9a-f]{8,32})/)
    if (m) { setPhase("running"); void load(m[1]) }
  }, [load])

  useEffect(() => () => es.current?.close(), [])

  return { phase, filename, live, validator, synth, parsed, log, final, error, elapsed, start, reset, load }
}
