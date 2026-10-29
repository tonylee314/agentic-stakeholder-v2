import { createContext, useContext } from "react"
import type { Guide } from "@/hooks/use-guide"
import type { Elem, Final } from "@/types"

export interface AppCtx {
  final: Final
  elements: Record<string, Elem>
  selected: string | null
  select: (id: string) => void
  setMainTab: (t: string) => void
  setSideTab: (t: string) => void
  guide: Guide
}
export const AppContext = createContext<AppCtx | null>(null)

export function useApp(): AppCtx {
  const c = useContext(AppContext)
  if (!c) throw new Error("useApp outside the analysis view")
  return c
}
