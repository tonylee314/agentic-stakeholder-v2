import { useEffect, useState, type ReactNode } from "react"
import { FileText, Moon, Sun } from "lucide-react"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "@/components/ui/alert-dialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useTheme } from "@/components/theme-provider"
import { useIsDark } from "@/hooks/use-dark"
import { api } from "@/lib/sysml"
import { cn } from "@/lib/utils"

interface Health { ok: boolean; model: string; validator?: string; detail: string }

function HealthDot() {
  const [h, setH] = useState<Health | "offline" | null>(null)
  useEffect(() => { api<Health>("/api/health").then(setH).catch(() => setH("offline")) }, [])
  const ok = h !== null && h !== "offline" && h.ok
  const label = h === null ? "checking…" : h === "offline" ? "server offline" : !h.ok ? "model offline"
    : h.validator && h.validator !== h.model ? `${h.model} · validator ${h.validator}` : h.model
  const detail = h === null ? "Checking the language-model endpoint" : h === "offline" ? "The SysML Lens server is not responding" : h.detail
  return (
    <Tooltip>
      <TooltipTrigger render={<span tabIndex={0} className="inline-flex items-center gap-2 rounded-md px-1 font-mono text-xs text-muted-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring" />}>
        <span className={cn("size-2 rounded-full", h === null ? "bg-muted-foreground" : ok ? "bg-success" : "bg-destructive")} />
        <span className="hidden max-w-56 truncate sm:inline">{label}</span>
      </TooltipTrigger>
      <TooltipContent className="max-w-sm">{detail}</TooltipContent>
    </Tooltip>
  )
}

/** Brand, current file, endpoint health, theme and "New file". Asks before discarding work. */
export function Topbar({ filename, hasWork, onNew, audience }: { filename: string; hasWork: boolean; onNew: () => void; audience?: ReactNode }) {
  const { setTheme } = useTheme()
  const dark = useIsDark()
  return (
    <header className="sticky top-0 z-30 flex flex-wrap items-center gap-x-2 gap-y-2 border-b bg-background/85 px-4 py-2.5 backdrop-blur sm:gap-x-3 sm:px-5">
      <a href="/" className="flex items-center gap-2 whitespace-nowrap text-lg font-semibold tracking-tight" aria-label="SysML Lens home">
        <svg viewBox="0 0 32 32" className="size-6" aria-hidden><rect x="3" y="3" width="26" height="26" rx="6" className="fill-foreground" />
          <circle cx="16" cy="16" r="7" fill="none" strokeWidth="2.5" className="stroke-pillar-requirements" /><path d="M5 22 27 10" strokeWidth="2.5" className="stroke-primary-foreground" /></svg>
        SysML Lens
      </a>
      {filename && <Badge variant="outline" className="hidden max-w-[40vw] gap-1 truncate font-mono sm:inline-flex"><FileText data-icon="inline-start" />{filename}</Badge>}
      <span className="flex-1" />
      {audience && <div className="order-last flex w-full justify-end sm:order-none sm:w-auto">{audience}</div>}
      <HealthDot />
      {filename && (hasWork ? (
        <AlertDialog>
          <AlertDialogTrigger render={<Button variant="outline" size="sm" />}>New file</AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Start over with a new file?</AlertDialogTitle>
              <AlertDialogDescription>The current analysis and your questions and answers in the guide will be closed. The analysis is saved, so you can reopen the same file later without waiting.</AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Keep working</AlertDialogCancel>
              <AlertDialogAction onClick={onNew}>New file</AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      ) : <Button variant="outline" size="sm" onClick={onNew}>New file</Button>)}
      <Tooltip>
        <TooltipTrigger render={<Button variant="outline" size="icon" aria-label={dark ? "Switch to light mode" : "Switch to dark mode"} onClick={() => setTheme(dark ? "light" : "dark")} />}>
          {dark ? <Sun /> : <Moon />}
        </TooltipTrigger>
        <TooltipContent>{dark ? "Light mode" : "Dark mode"}</TooltipContent>
      </Tooltip>
    </header>
  )
}
