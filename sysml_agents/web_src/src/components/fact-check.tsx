import { Check, ChevronRight, TriangleAlert, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Refs } from "@/components/bits"
import type { ReactNode } from "react"
import { useApp } from "@/lib/app-context"
import { cn } from "@/lib/utils"
import type { Claim, FactCheck } from "@/types"

const VERDICT: Record<Claim["verdict"], { label: string; cls: string }> = {
  supported: { label: "supported", cls: "border-success/40 bg-success/10 text-success" },
  contradicted: { label: "contradicted", cls: "border-destructive/40 bg-destructive/10 text-destructive" },
  unsupported: { label: "not in the file", cls: "border-pillar-packages/50 bg-pillar-packages/10 text-pillar-packages" },
  irrelevant: { label: "not a model claim", cls: "text-muted-foreground" },
}

/** Problems first: what the reader must act on is at the top of the list. */
const RANK: Record<Claim["verdict"], number> = { contradicted: 0, unsupported: 1, supported: 2, irrelevant: 3 }

/** What the reader should do about a claim, in one line. */
const TODO: Record<Claim["verdict"], string> = {
  supported: "",
  contradicted: "Don't rely on this; the file says otherwise.",
  unsupported: "The file doesn't say this. Treat it as an assumption, or check with the model's author.",
  irrelevant: "",
}

const VERDICT_ICON: Record<Claim["verdict"], ReactNode> = {
  supported: <Check aria-hidden />, contradicted: <X aria-hidden />, unsupported: <TriangleAlert aria-hidden />, irrelevant: null,
}

/** "line 42": opens the Source tab at that element (the Source view scrolls to the selected element's line). */
function SourceLink({ line, id }: { line: number; id?: string }) {
  const { select, setMainTab } = useApp()
  if (!id) return <span className="font-mono">(line {line})</span>
  return (
    <button type="button" className="font-mono underline underline-offset-2 hover:text-foreground"
      onClick={() => { select(id); setMainTab("source") }}>line {line}</button>
  )
}

/** Claim-by-claim check of a Guide answer against the file (FActScore-style). Closed by default; the header shows the counts. */
export function FactCheckPanel({ fc }: { fc: FactCheck }) {
  if (fc.error) return <p className="mt-2 text-xs text-muted-foreground">Fact check: {fc.error}</p>
  const judged = (fc.counts.supported ?? 0) + (fc.counts.contradicted ?? 0) + (fc.counts.unsupported ?? 0)
  if (!judged) return null
  const fixed = fc.claims.filter((c) => c.fixed).length
  const wrong = (fc.counts.contradicted ?? 0) - fixed                 // contradicted and not fixed
  const tone = wrong > 0 ? "bad" : (fc.counts.unsupported ?? 0) ? "warn" : "ok"
  return (
    <Collapsible className="mt-3 border">
      <CollapsibleTrigger className="group flex w-full flex-wrap items-center gap-2 px-2.5 py-1.5 text-left text-xs hover:bg-muted/50">
        <ChevronRight className="size-3.5 text-muted-foreground transition-transform duration-150 ease-out group-data-[panel-open]:rotate-90" />
        <span className="font-medium">Fact check</span>
        <Badge variant="outline" className={cn("font-mono text-[10.5px]",
          tone === "ok" ? VERDICT.supported.cls : tone === "warn" ? VERDICT.unsupported.cls : VERDICT.contradicted.cls)}>
          {tone === "ok" ? <Check aria-hidden /> : tone === "warn" ? <TriangleAlert aria-hidden /> : <X aria-hidden />}
          {fc.counts.supported ?? 0}/{judged} claims supported
        </Badge>
        {fixed > 0 && <Badge variant="outline" className="border-pillar-packages/50 bg-pillar-packages/10 font-mono text-[10.5px] text-pillar-packages">{fixed} fixed</Badge>}
        <span className="text-muted-foreground">checked against the file by an independent model</span>
      </CollapsibleTrigger>
      <CollapsibleContent className="flex flex-col gap-2 border-t px-2.5 py-2">
        {fc.claims.filter((c) => c.verdict !== "irrelevant").sort((a, b) => RANK[a.verdict] - RANK[b.verdict]).map((c, i) => (
          <div key={i} className="text-xs">
            <div className="flex flex-wrap items-start gap-2">
              <Badge variant="outline" className={cn("shrink-0 font-mono text-[10px] uppercase", VERDICT[c.verdict].cls)}>{VERDICT_ICON[c.verdict]}{VERDICT[c.verdict].label}</Badge>
              {c.fixed && <Badge variant="outline" className="shrink-0 border-pillar-packages/50 bg-pillar-packages/10 font-mono text-[10px] uppercase text-pillar-packages">fixed</Badge>}
              <span className={cn(c.verdict !== "supported" && "font-medium")}>{c.text}</span>
            </div>
            {(c.evidence || c.flags?.length || c.line) && (
              <div className="ml-1 mt-0.5 text-muted-foreground">
                {c.evidence}{c.flags?.length ? ` ${c.flags.join("; ")}` : ""}
                {c.line && <> <SourceLink line={c.line} id={c.ids[0]} /></>}
              </div>
            )}
            {c.fixed
              ? <div className="ml-1 mt-0.5 font-medium text-pillar-packages">Fixed in the answer above (purple text).</div>
              : TODO[c.verdict] && <div className="ml-1 mt-0.5 font-medium">{TODO[c.verdict]}</div>}
            <Refs ids={c.ids} />
          </div>
        ))}
      </CollapsibleContent>
    </Collapsible>
  )
}
