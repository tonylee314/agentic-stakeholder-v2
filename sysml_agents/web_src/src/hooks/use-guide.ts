import { useCallback, useEffect, useRef, useState } from "react"
import { recordSeconds } from "@/lib/eta"
import { api, forget, short, store } from "@/lib/sysml"
import type { ExplainResult, FactCheck, Persona } from "@/types"

export interface Answer {
  id: number
  label: string
  role: string
  pending: boolean
  focus?: string
  res?: ExplainResult
  /** The answer whose "Go deeper" question this one came from. */
  parent?: { id: number; label: string }
  /** The fact check is still running; the answer is already shown. */
  checking?: boolean
  error?: string
}

/** Where an answer is shown: the Guide's chat, or inline in the Inspector (its own history). */
export type Scope = "guide" | "inspect"

/** Audiences come from sysml_agents/personas/*.md via /api/personas; the choice is remembered in the browser.
 *  The audience is chosen in the top bar and applies to every answer, wherever it is shown. */
export function useGuide(key: string | null) {
  const [personas, setPersonas] = useState<Persona[]>([{ id: "se", label: "Systems Engineer", short: "Systems Eng.", starters: [] }])
  const [roleRaw, setRoleRaw] = useState(store("role") || "se")
  const [thread, setThread] = useState<Answer[]>([])
  const [inspectThread, setInspectThread] = useState<Answer[]>([])
  const [busy, setBusy] = useState(false)
  const counter = useRef(0)
  const generation = useRef(0)                             // bumped on every reset; a reply from an older generation is dropped

  useEffect(() => {
    api<{ personas?: Persona[] }>("/api/personas")
      .then((r) => { if (r.personas?.length) setPersonas(r.personas) })
      .catch(() => { /* the built-in fallback keeps the guide usable */ })
  }, [])
  useEffect(() => { forget("level") }, [])                  // the experience level is gone; drop any saved choice
  useEffect(() => { generation.current++; setThread([]); setInspectThread([]); setBusy(false) }, [key])

  const role = personas.some((p) => p.id === roleRaw) ? roleRaw : personas[0].id
  const persona = personas.find((p) => p.id === role) ?? personas[0]
  const setRole = (r: string) => {
    if (r !== roleRaw) {                                   // a new stakeholder starts a fresh history, only about them
      generation.current++
      setThread([]); setInspectThread([]); setBusy(false)
    }
    setRoleRaw(r); store("role", r)
  }

  const ask = useCallback(async ({ question, focus, to = "guide", parent }: { question?: string; focus?: string; to?: Scope; parent?: Answer }) => {
    if (busy || !key) return
    const id = ++counter.current
    const label = question || (focus ? `Explain ${short(focus)}` : "Orient me in this system")
    const setT = to === "inspect" ? setInspectThread : setThread
    // Newest at the bottom, like a conversation; the card scrolls itself into view.
    setT((t) => [...t, { id, label, role, focus, pending: true, ...(parent ? { parent: { id: parent.id, label: parent.label } } : {}) }])
    setBusy(true)
    const gen = generation.current
    const live = () => gen === generation.current
    const patch = (p: Partial<Answer>) => { if (live()) setT((t) => t.map((a) => (a.id === id ? { ...a, ...p } : a))) }
    const release = () => { if (live()) setBusy(false) }
    const t0 = Date.now()
    try {
      const res = await api<ExplainResult>("/api/explain", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key, role, focus_id: focus ?? null, question: question ?? null }),
      })
      if (!res.cached) recordSeconds("answer", (Date.now() - t0) / 1000)       // feeds the progress bar's estimate
      const pending = !!res.fact_check_pending && !res.fact_check
      patch({ res, pending: false, checking: pending })
      release()                                            // the next question can start while the check runs
      if (pending) {
        const c0 = Date.now()
        api<FactCheck>("/api/explain/check", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ key, answer: res.answer, key_points: res.key_points }),
        })
          .then((fact_check) => {
            if (Date.now() - c0 > 1500) recordSeconds("check", (Date.now() - c0) / 1000)
            patch({ res: { ...res, fact_check }, checking: false })
          })
          .catch((e: Error) => patch({ res: { ...res, fact_check: { claims: [], counts: {}, fact_score: null, error: `fact check unavailable: ${e.message}` } }, checking: false }))
      }
    } catch (e) {
      patch({ error: (e as Error).message, pending: false })
      release()
    }
  }, [busy, key, role])

  return { personas, role, persona, setRole, thread, inspectThread, busy, ask }
}
export type Guide = ReturnType<typeof useGuide>
