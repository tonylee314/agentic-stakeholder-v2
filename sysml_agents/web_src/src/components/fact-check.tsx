import { Check, ChevronRight, TriangleAlert, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Refs } from "@/components/bits"
import type { ReactNode } from "react"
import { cn } from "@/lib/utils"
import type { Claim, FactCheck } from "@/types"

const VERDICT: Record<Claim["verdict"], { label: string; cls: string }> = {
  supported: { label: "supported", cls: "border-success/40 bg-success/10 text-success" },
  contradicted: { label: "contradicted", cls: "border-destructive/40 bg-destructive/10 text-destructive" },
  unsupported: { label: "not in the model", cls: "border-warning/40 bg-warning/10 text-warning" },
  irrelevant: { label: "not a model claim", cls: "text-muted-foreground" },
}

const VERDICT_ICON: Record<Claim["verdict"], ReactNode> = {
  supported: <Check aria-hidden />, contradicted: <X aria-hidden />, unsupported: <TriangleAlert aria-hidden />, irrelevant: null,
}

/** Claim-by-claim check of a Guide answer against the file (FActScore-style). Closed by default; the header shows the counts. */
export function FactCheckPanel({ fc }: { fc: FactCheck }) {
  if (fc.error) return <p className="mt-2 text-xs text-muted-foreground">Fact check: {fc.error}</p>
  const judged = (fc.counts.supported ?? 0) + (fc.counts.contradicted ?? 0) + (fc.counts.unsupported ?? 0)
  if (!judged) return null
  const bad = (fc.counts.contradicted ?? 0) + (fc.counts.unsupported ?? 0)
  const tone = fc.counts.contradicted ? "bad" : bad ? "warn" : "ok"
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
        <span className="text-muted-foreground">checked against the file by an independent model</span>
      </CollapsibleTrigger>
      <CollapsibleContent className="flex flex-col gap-2 border-t px-2.5 py-2">
        {fc.claims.filter((c) => c.verdict !== "irrelevant").map((c, i) => (
          <div key={i} className="text-xs">
            <div className="flex flex-wrap items-start gap-2">
              <Badge variant="outline" className={cn("shrink-0 font-mono text-[10px] uppercase", VERDICT[c.verdict].cls)}>{VERDICT_ICON[c.verdict]}{VERDICT[c.verdict].label}</Badge>
              <span className={cn(c.verdict !== "supported" && "font-medium")}>{c.text}</span>
            </div>
            {(c.evidence || c.flags?.length) && (
              <div className="ml-1 mt-0.5 text-muted-foreground">
                {c.evidence}{c.flags?.length ? ` ${c.flags.join("; ")}` : ""}
              </div>
            )}
            <Refs ids={c.ids} />
          </div>
        ))}
      </CollapsibleContent>
    </Collapsible>
  )
}
