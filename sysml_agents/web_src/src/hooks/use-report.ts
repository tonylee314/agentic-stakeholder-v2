import { useCallback, useEffect, useRef, useState } from "react"
import { api } from "@/lib/sysml"
import type { Report } from "@/types"

export type ReportState = { status: "loading" } | { status: "ready"; report: Report } | { status: "error"; error: string }

/** The Final report for one analysis, one entry per audience. A report that is ready is kept, so switching the audience back and
 *  forth does not ask the server again. A report is only requested while its tab is showing (`active`), and a request that is
 *  still running when the user leaves the tab carries on and fills the cache. It does not depend on the Guide or the Quiz. */
export function useReport(key: string, role: string, active: boolean) {
  const [byRole, setByRole] = useState<Record<string, ReportState>>({})
  const inflight = useRef(new Set<string>())
  const alive = useRef(true)
  useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])

  const have = byRole[role]
  useEffect(() => {
    if (!active || have || inflight.current.has(role)) return
    inflight.current.add(role)
    const finish = (s: ReportState) => { inflight.current.delete(role); if (alive.current) setByRole((m) => ({ ...m, [role]: s })) }
    api<Report>("/api/report", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key, role }) })
      .then((report) => finish({ status: "ready", report }))
      .catch((e: Error) => finish({ status: "error", error: e.message || "The report could not be built." }))
  }, [active, have, key, role])

  /** Forget a failed attempt; the effect above asks again. */
  const retry = useCallback((r: string) => setByRole((m) => { const n = { ...m }; delete n[r]; return n }), [])
  return { state: have ?? ({ status: "loading" } as ReportState), retry }
}
