import { useEffect, useState, type ReactNode } from "react"
import { Check, FileText, Moon, PanelRightClose, PanelRightOpen, Sun, X } from "lucide-react"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "@/components/ui/alert-dialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useTheme } from "@/components/theme-provider"
import { useIsDark } from "@/hooks/use-dark"
import { api } from "@/lib/sysml"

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
      <TooltipTrigger render={<span tabIndex={0} className="inline-flex items-center gap-2 px-1 font-mono text-xs text-muted-foreground" />}>
        {h === null ? <span aria-hidden className="size-2 bg-muted-foreground" />
          : ok ? <Check aria-hidden className="size-3.5 text-success" /> : <X aria-hidden className="size-3.5 text-destructive" />}
        <span className="sr-only max-w-56 truncate sm:not-sr-only sm:inline">{label}</span>
      </TooltipTrigger>
      <TooltipContent className="max-w-sm">{detail}</TooltipContent>
    </Tooltip>
  )
}

/** Brand, current file, endpoint health, theme and "New file". Asks before discarding work. */
export function Topbar({ filename, hasWork, onNew, audience, side }: { filename: string; hasWork: boolean; onNew: () => void; audience?: ReactNode; side?: { hidden: boolean; toggle: () => void } }) {
  const { setTheme } = useTheme()
  const dark = useIsDark()
  return (
    <header data-no-print className="sticky top-0 z-30 flex flex-wrap items-center gap-x-2 gap-y-2 border-b border-t-4 border-t-brand bg-background/85 px-4 py-2.5 backdrop-blur sm:gap-x-3 sm:px-5">
      <a href="/" className="flex items-center gap-2 whitespace-nowrap text-lg font-semibold tracking-tight" aria-label="SysML Lens home">
        <svg viewBox="0 0 32 32" className="size-6" aria-hidden><rect x="3" y="3" width="26" height="26" className="fill-brand" />
          <circle cx="16" cy="16" r="7" fill="none" strokeWidth="2.5" className="stroke-highlight" /><path d="M5 22 27 10" strokeWidth="2.5" className="stroke-brand-foreground" /></svg>
        SysML Lens
      </a>
      {filename && <Badge variant="outline" title={filename} className="hidden max-w-[40vw] gap-1 font-mono sm:inline-flex"><FileText data-icon="inline-start" /><span className="truncate">{filename}</span></Badge>}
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
      {side && (
        <Tooltip>
          <TooltipTrigger render={<Button variant="outline" size="sm" className="!border-brand !bg-brand !text-brand-foreground hover:!bg-brand/85 hover:!text-brand-foreground dark:!bg-brand dark:hover:!bg-brand/85" aria-label={side.hidden ? "Show side panel" : "Hide side panel"} aria-pressed={side.hidden} onClick={side.toggle} />}>
            {side.hidden ? <PanelRightOpen data-icon="inline-start" /> : <PanelRightClose data-icon="inline-start" />}<span className="hidden sm:inline">Side panel</span>
          </TooltipTrigger>
          <TooltipContent>{side.hidden ? "Show side panel" : "Hide side panel"} (Ctrl+\)</TooltipContent>
        </Tooltip>
      )}
      <Tooltip>
        <TooltipTrigger render={<Button variant="outline" size="icon" aria-label={dark ? "Switch to light mode" : "Switch to dark mode"} onClick={() => setTheme(dark ? "light" : "dark")} />}>
          {dark ? <Sun /> : <Moon />}
        </TooltipTrigger>
        <TooltipContent>{dark ? "Light mode" : "Dark mode"}</TooltipContent>
      </Tooltip>
    </header>
  )
}
