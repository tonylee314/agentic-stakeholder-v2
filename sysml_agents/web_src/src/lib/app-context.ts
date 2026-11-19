import { createContext, useContext } from "react"
import type { Guide } from "@/hooks/use-guide"
import type { Elem, Final } from "@/types"

export interface AppCtx {
  final: Final
  elements: Record<string, Elem>
  selected: string | null
  select: (id: string) => void
  setMainTab: (t: string) => void
  /** Open the Diagrams tab on the first diagram of a type (`ibd`, `req`, ...). */
  openDiagram: (type: string) => void
  /** The last request made with `openDiagram`; the Diagrams tab acts on each one once. */
  diagramRequest: { type: string; n: number } | null
  setSideTab: (t: string) => void
  /** The side panel is hidden by the researcher; nothing may open it or ask the guide for the user. */
  sideHidden: boolean
  guide: Guide
}
export const AppContext = createContext<AppCtx | null>(null)

export function useApp(): AppCtx {
  const c = useContext(AppContext)
  if (!c) throw new Error("useApp outside the analysis view")
  return c
}
