import { useCallback, useEffect, useRef, useState } from "react"
import { api, short, store } from "@/lib/sysml"
import type { ExplainResult, Level, Persona } from "@/types"

export interface Answer {
  id: number
  label: string
  role: string
  level: string
  pending: boolean
  focus?: string
  res?: ExplainResult
  error?: string
}

/** Where an answer is shown: the Guide's chat, or inline in the Inspector (its own history). */
export type Scope = "guide" | "inspect"

const FALLBACK_LEVELS: Level[] = [
  { id: "novice", label: "Novice" }, { id: "practitioner", label: "Practitioner" }, { id: "expert", label: "Expert" },
]

/** Audiences come from sysml_agents/personas/*.md via /api/personas; the choice is remembered in the browser.
 *  The audience and level are chosen in the top bar and apply to every answer, wherever it is shown. */
export function useGuide(key: string | null) {
  const [personas, setPersonas] = useState<Persona[]>([{ id: "se", label: "Systems Engineer", short: "Systems Eng.", starters: [] }])
  const [levels, setLevels] = useState<Level[]>(FALLBACK_LEVELS)
  const [roleRaw, setRoleRaw] = useState(store("role") || "se")
  const [levelRaw, setLevelRaw] = useState(store("level") || "practitioner")
  const [thread, setThread] = useState<Answer[]>([])
  const [inspectThread, setInspectThread] = useState<Answer[]>([])
  const [busy, setBusy] = useState(false)
  const counter = useRef(0)

  useEffect(() => {
    api<{ personas: Persona[]; levels: Level[] }>("/api/personas")
      .then((r) => { if (r.personas.length) setPersonas(r.personas); if (r.levels.length) setLevels(r.levels) })
      .catch(() => { /* the built-in fallback keeps the guide usable */ })
  }, [])
  useEffect(() => { setThread([]); setInspectThread([]) }, [key])

  const role = personas.some((p) => p.id === roleRaw) ? roleRaw : personas[0].id
  const level = levels.some((l) => l.id === levelRaw) ? levelRaw : "practitioner"
  const persona = personas.find((p) => p.id === role) ?? personas[0]
  const setRole = (r: string) => { setRoleRaw(r); store("role", r) }
  const setLevel = (l: string) => { setLevelRaw(l); store("level", l) }

  const ask = useCallback(async ({ question, focus, to = "guide" }: { question?: string; focus?: string; to?: Scope }) => {
    if (busy || !key) return
    const id = ++counter.current
    const label = question || (focus ? `Explain ${short(focus)}` : "Orient me in this system")
    const setT = to === "inspect" ? setInspectThread : setThread
    setT((t) => [{ id, label, role, level, focus, pending: true }, ...t])
    setBusy(true)
    const done = (p: Partial<Answer>) => setT((t) => t.map((a) => (a.id === id ? { ...a, ...p, pending: false } : a)))
    try {
      const res = await api<ExplainResult>("/api/explain", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key, role, level, focus_id: focus ?? null, question: question ?? null }),
      })
      done({ res })
    } catch (e) {
      done({ error: (e as Error).message })
    }
    setBusy(false)
  }, [busy, key, role, level])

  return { personas, levels, role, level, persona, setRole, setLevel, thread, inspectThread, busy, ask }
}
export type Guide = ReturnType<typeof useGuide>
