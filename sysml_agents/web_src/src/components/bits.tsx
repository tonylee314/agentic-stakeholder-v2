import type { ReactNode } from "react"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { useApp } from "@/lib/app-context"
import { pct, short } from "@/lib/sysml"
import { cn } from "@/lib/utils"

/** A clickable reference to a model element; opens it in the Inspector. */
export function Ref({ id, label }: { id: string; label?: string }) {
  const { elements, select } = useApp()
  const known = !!elements[id]
  return (
    <Button type="button" variant="outline" size="xs" disabled={!known} onClick={() => select(id)}
      title={known ? `Inspect ${id}` : id} className="mr-1 mt-1 h-auto min-h-5 max-w-full whitespace-normal break-all py-0.5 text-left font-mono text-[11px]">
      {label ?? short(id)}
    </Button>
  )
}
export const Refs = ({ ids }: { ids?: string[] }) => <>{(ids ?? []).map((i) => <Ref key={i} id={i} />)}</>

const SEVERITY: Record<string, string> = {
  info: "border-primary/40 bg-primary/10 text-primary",
  warning: "border-warning/40 bg-warning/10 text-warning",
  issue: "border-destructive/40 bg-destructive/10 text-destructive",
  major: "border-destructive/40 bg-destructive/10 text-destructive",
  minor: "border-primary/40 bg-primary/10 text-primary",
}
export function Severity({ level }: { level: string }) {
  return <Badge variant="outline" className={cn("font-mono text-[10px] uppercase", SEVERITY[level] ?? SEVERITY.info)}>{level}</Badge>
}

export function SectionTitle({ children }: { children: ReactNode }) {
  return (
    <h3 className="mb-3 mt-6 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground after:h-px after:flex-1 after:bg-border">
      {children}
    </h3>
  )
}

export function Notice({ tone, children }: { tone: "warning" | "destructive"; children: ReactNode }) {
  return (
    <Alert className={cn("mb-3", tone === "warning" ? "border-warning/40 bg-warning/10 text-warning" : "border-destructive/40 bg-destructive/10 text-destructive")}>
      <AlertDescription className="text-current">{children}</AlertDescription>
    </Alert>
  )
}

/** Shown at the top of a pillar's views when that pillar did not clear both gates. */
export function UnvalidatedBanner({ pillar }: { pillar: string }) {
  const { final } = useApp()
  const r = final.pillars[pillar]
  if (r.validated) return null
  if (r.unchecked) {
    return (
      <Notice tone="warning">
        The {pillar} analysis passed the automatic checks, but the validator did not review it
        {final.validator.available ? "" : " (it was unavailable)"}, so it is unchecked. It is shown for reference and was not used by
        the synthesizer. Open <b>Validation</b> above for details.
      </Notice>
    )
  }
  const why = !r.auto_passed
    ? `it did not reach the automatic-check threshold (best score ${pct(r.score)}, needs ${pct(final.threshold)})`
    : "the validator found claims the source does not support"
  return (
    <Notice tone="warning">
      The {pillar} analysis was not accepted because {why}. Its notes are shown for reference only and were not used by the
      synthesizer. Open <b>Validation</b> above for details.
    </Notice>
  )
}

export function Legend({ items }: { items: { label: string; cls: string; dash?: boolean }[] }) {
  return (
    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-mono text-[11px] text-muted-foreground">
      {items.map((i) => (
        <span key={i.label} className="inline-flex items-center gap-2">
          <span className={cn("inline-block w-5 border-t-2 border-current", i.cls, i.dash && "border-dashed")} />
          {i.label}
        </span>
      ))}
    </div>
  )
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="px-3 py-8 text-center text-sm text-muted-foreground">{children}</div>
}
