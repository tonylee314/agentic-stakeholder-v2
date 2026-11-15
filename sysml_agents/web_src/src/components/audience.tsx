import { ChevronDown } from "lucide-react"
import type { Guide } from "@/hooks/use-guide"

function Dropdown({ label, value, onChange, options }: {
  label: string
  value: string
  onChange: (v: string) => void
  options: { id: string; label: string }[]
}) {
  return (
    <label className="flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground">
      <span className="hidden lg:inline">{label}</span>
      <span className="relative min-w-0">
        <select value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}
          className="h-8 max-w-full cursor-pointer appearance-none border border-input bg-background py-0 pl-2.5 pr-7 text-sm text-foreground hover:bg-muted">
          {options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
        </select>
        <ChevronDown aria-hidden className="pointer-events-none absolute right-2 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
      </span>
    </label>
  )
}

/** Who the answers are written for. Lives in the top bar so it is always visible and applies to every answer. */
export function AudienceMenu({ guide }: { guide: Guide }) {
  return (
    <div className="flex items-center gap-2 sm:gap-3" role="group" aria-label="Who the explanations are for">
      <Dropdown label="I am a" value={guide.role} onChange={guide.setRole}
        options={guide.personas.map((p) => ({ id: p.id, label: p.label }))} />
    </div>
  )
}
