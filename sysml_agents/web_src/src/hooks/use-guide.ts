import { useCallback, useEffect, useRef, useState } from "react"
import { recordSeconds } from "@/lib/eta"
import { api, forget, short, store } from "@/lib/sysml"
import type { ExplainResult, Persona } from "@/types"

export interface Answer {
  id: number
  label: string
  role: string
  pending: boolean
  focus?: string
  res?: ExplainResult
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

  useEffect(() => {
    api<{ personas?: Persona[] }>("/api/personas")
      .then((r) => { if (r.personas?.length) setPersonas(r.personas) })
      .catch(() => { /* the built-in fallback keeps the guide usable */ })
  }, [])
  useEffect(() => { forget("level") }, [])                  // the experience level is gone; drop any saved choice
  useEffect(() => { setThread([]); setInspectThread([]) }, [key])

  const role = personas.some((p) => p.id === roleRaw) ? roleRaw : personas[0].id
  const persona = personas.find((p) => p.id === role) ?? personas[0]
  const setRole = (r: string) => { setRoleRaw(r); store("role", r) }

  const ask = useCallback(async ({ question, focus, to = "guide" }: { question?: string; focus?: string; to?: Scope }) => {
    if (busy || !key) return
    const id = ++counter.current
    const label = question || (focus ? `Explain ${short(focus)}` : "Orient me in this system")
    const setT = to === "inspect" ? setInspectThread : setThread
    setT((t) => [{ id, label, role, focus, pending: true }, ...t])
    setBusy(true)
    const done = (p: Partial<Answer>) => setT((t) => t.map((a) => (a.id === id ? { ...a, ...p, pending: false } : a)))
    const t0 = Date.now()
    try {
      const res = await api<ExplainResult>("/api/explain", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key, role, focus_id: focus ?? null, question: question ?? null }),
      })
      if (!res.cached) recordSeconds("answer", (Date.now() - t0) / 1000)       // feeds the progress bar's estimate
      done({ res })
    } catch (e) {
      done({ error: (e as Error).message })
    }
    setBusy(false)
  }, [busy, key, role])

  return { personas, role, persona, setRole, thread, inspectThread, busy, ask }
}
export type Guide = ReturnType<typeof useGuide>
