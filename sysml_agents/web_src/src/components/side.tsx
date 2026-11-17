import { useState } from "react"
import { Loader2, TriangleAlert } from "lucide-react"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"
import { Empty, Ref, Refs, SectionTitle } from "@/components/bits"
import { FactCheckPanel } from "@/components/fact-check"
import { LlmProgress } from "@/components/llm-progress"
import type { Answer } from "@/hooks/use-guide"
import { useApp } from "@/lib/app-context"
import { AGENT_STYLE, PILLARS, renderMarkdown, short } from "@/lib/sysml"
import { cn } from "@/lib/utils"

export function Inspector() {
  const { final, elements, selected, guide, setMainTab } = useApp()
  const e = selected ? elements[selected] : null
  if (!e) {
    return <Empty>Select an element in any view to see what it is, how it connects, and what each analyst said about it.<br />
      Try the <b>Structure</b> tab and click a part.</Empty>
  }
  const rels = final.index.relations.filter((r) => r.resolved && (r.src === e.id || r.dst === e.id) && r.kind !== "import")
  const notes = PILLARS.flatMap((p) => {
    const rec = final.pillars[p.key]
    return rec.output.elements.filter((n) => n.id === e.id).map((n) => ({ ...n, pillar: p, validated: rec.validated }))
  })
  const kids = e.children.filter((c) => !short(c).startsWith("<"))
  const snippet = final.views.snippets[e.id]
  const explains = guide.inspectThread.filter((a) => a.focus === e.id)     // the Inspector's own history, for this element
  const askHere = (question: string) => void guide.ask({ question, focus: e.id, to: "inspect" })
  return (
    <div className="flex min-w-0 flex-col gap-1 text-sm">
      <span className="font-mono text-[11px] text-muted-foreground">{e.kind}</span>
      <h2 className="break-words text-xl font-semibold tracking-tight">{e.name}</h2>
      <span className="break-all font-mono text-[11px] text-muted-foreground">{e.id}</span>
      {e.doc && <p className="mt-2">{e.doc}</p>}
      <dl className="my-3 grid grid-cols-[6rem_1fr] gap-x-3 gap-y-1.5">
        {e.type && <><dt className="text-muted-foreground">Type</dt><dd>{e.conjugated ? "~" : ""}{e.type}</dd></>}
        {e.multiplicity && <><dt className="text-muted-foreground">Multiplicity</dt><dd>[{e.multiplicity}]</dd></>}
        {e.value && <><dt className="text-muted-foreground">Value</dt><dd className="font-mono">{e.value}</dd></>}
        {e.direction && <><dt className="text-muted-foreground">Direction</dt><dd>{e.direction}</dd></>}
        {e.parent && <><dt className="text-muted-foreground">Owner</dt><dd><Ref id={e.parent} /></dd></>}
        <dt className="text-muted-foreground">Source</dt>
        <dd><Button type="button" variant="outline" size="xs" onClick={() => setMainTab("source")}>line {e.line}</Button></dd>
      </dl>
      {notes.map((n, i) => (
        <div key={i} className="my-1 border-l-4 bg-muted/50 px-3 py-2" style={{ borderLeftColor: "currentColor" }}>
          <div className={cn("font-mono text-[10px] font-semibold uppercase tracking-wider", AGENT_STYLE[n.pillar.key].text)}>
            {n.pillar.name}{n.validated ? "" : " · unvalidated"}{n.role ? ` · ${n.role}` : ""}
          </div>
          <span className="text-foreground">{n.explanation}</span>
        </div>
      ))}
      <Button type="button" className="mt-2 w-fit" disabled={guide.busy} onClick={() => void guide.ask({ focus: e.id, to: "inspect" })}>
        {guide.busy && <Loader2 className="animate-spin" data-icon="inline-start" />}Explain for {guide.persona.short}
      </Button>
      {explains.length > 0 && (
        <div className="mt-2 flex flex-col gap-3" aria-label={`Explanations of ${e.name}`}>
          {explains.map((a) => <AnswerCard key={a.id} a={a} ask={askHere} />)}
        </div>
      )}
      {rels.length > 0 && <>
        <SectionTitle>Relations</SectionTitle>
        {rels.slice(0, 30).map((r, i) => (
          <div key={i} className="flex flex-wrap items-center gap-1">
            {r.src === e.id ? <><span className="text-muted-foreground">{r.kind} →</span><Ref id={r.dst} /></>
              : <><Ref id={r.src} /><span className="text-muted-foreground">→ {r.kind}</span></>}
            {r.label && <Badge variant="secondary" className="font-mono text-[10px]"><span className="truncate">{r.label}</span></Badge>}
          </div>
        ))}
      </>}
      {kids.length > 0 && <><SectionTitle>Owns</SectionTitle><div><Refs ids={kids.slice(0, 40)} /></div></>}
      {snippet && <><SectionTitle>Source</SectionTitle><pre className="overflow-x-auto bg-muted p-3 font-mono text-xs leading-relaxed">{snippet}</pre></>}
    </div>
  )
}

/** One answer. `ask` sends a follow-up question to the same place the answer is shown (Guide chat or Inspector). */
function AnswerCard({ a, ask }: { a: Answer; ask: (question: string) => void }) {
  const { guide } = useApp()
  const who = guide.personas.find((p) => p.id === a.role)?.short ?? a.role
  const head = (
    <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
      <span className="font-medium text-foreground">{a.label}</span>
      <Badge variant="secondary">{who}</Badge>
      {a.res?.cached && <Badge variant="outline" title="Served from the cache: no model call">cached</Badge>}
    </div>
  )
  if (a.pending) return (
    <div className="border p-3" aria-busy>{head}
      <Skeleton className="my-2 h-3.5" /><Skeleton className="my-2 h-3.5 w-4/5" /><Skeleton className="my-2 h-3.5 w-3/5" />
      <LlmProgress kind="answer" label="Thinking, then fact-checking against the file" />
      <p className="mt-1.5 text-xs text-muted-foreground">The estimate comes from your earlier questions. Repeated questions answer instantly.</p>
    </div>
  )
  if (a.error || !a.res) return (
    <div className="border p-3">{head}
      <Alert variant="destructive"><AlertDescription>{a.error ?? "No answer came back."} You can ask again.</AlertDescription></Alert>
    </div>
  )
  const r = a.res
  return (
    <div className="rise border border-l-4 border-l-highlight p-3">
      {head}
      <div className="md text-sm" dangerouslySetInnerHTML={{ __html: renderMarkdown(r.answer) }} />
      {r.key_points.length > 0 && <ul className="my-2 list-disc pl-5 text-sm">{r.key_points.map((k, i) => <li key={i}>{k}</li>)}</ul>}
      {(r.assumptions ?? []).length > 0 && (
        <div className="mt-2 border border-warning/40 bg-warning/10 px-2.5 py-1.5 text-xs text-warning">
          <div className="flex items-center gap-1.5 font-medium"><TriangleAlert aria-hidden className="size-3.5" />Not in the model, or assumed</div>
          <ul className="list-disc pl-4">{r.assumptions!.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </div>
      )}
      {r.fact_check && <FactCheckPanel fc={r.fact_check} />}
      {r.related_ids.length > 0 && <div className="mt-2"><div className="text-xs text-muted-foreground">Look at</div><Refs ids={r.related_ids} /></div>}
      {r.follow_ups.length > 0 && (
        <div className="mt-3">
          <div className="text-xs text-muted-foreground">Go deeper</div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {r.follow_ups.map((f, i) => <Button key={i} type="button" variant="outline" size="sm" className="h-auto max-w-full whitespace-normal py-1 text-left [overflow-wrap:anywhere]" disabled={guide.busy} onClick={() => ask(f)}>{f}</Button>)}
          </div>
        </div>
      )}
      {r.learn_more.length > 0 && (
        <div className="mt-3 text-sm"><div className="text-xs text-muted-foreground">Learn more</div>
          {r.learn_more.map((l, i) => <div key={i}><b>{l.topic}</b> <span className="text-muted-foreground">— {l.why}</span></div>)}
        </div>
      )}
    </div>
  )
}

export function Guide() {
  const { guide, selected } = useApp()
  const [q, setQ] = useState("")
  const send = () => { const t = q.trim(); if (t && !guide.busy) { void guide.ask({ question: t }); setQ("") } }
  return (
    <div className="flex min-w-0 flex-col gap-3">
      {guide.persona.starters.length > 0 && (
        <div>
          <div className="mb-1.5 text-xs font-medium text-muted-foreground">Questions {guide.persona.short} often start with</div>
          <div className="flex flex-col items-start gap-1.5">
            {guide.persona.starters.map((s) => (
              <Button key={s} type="button" variant="outline" size="sm" className="h-auto max-w-full whitespace-normal py-1 text-left [overflow-wrap:anywhere]" disabled={guide.busy} onClick={() => void guide.ask({ question: s })}>{s}</Button>
            ))}
          </div>
        </div>
      )}
      <div>
        <div className="mb-1.5 text-xs font-medium text-muted-foreground">Or ask your own question</div>
        <Textarea value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. What happens if the milk overheats? Which parts do I own?"
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); send() } }} aria-label="Your question" />
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Button type="button" onClick={send} disabled={!q.trim() || guide.busy}>{guide.busy && <Loader2 className="animate-spin" data-icon="inline-start" />}Ask</Button>
          <Button type="button" variant="outline" onClick={() => void guide.ask({})} disabled={guide.busy}>Orient me</Button>
          {selected && <Button type="button" variant="outline" onClick={() => void guide.ask({ focus: selected })} disabled={guide.busy}>Explain {short(selected)}</Button>}
          <span className="text-[11px] text-muted-foreground">Ctrl+Enter sends</span>
        </div>
      </div>
      <div className="flex flex-col gap-3">{guide.thread.map((a) => <AnswerCard key={a.id} a={a} ask={(question) => void guide.ask({ question })} />)}</div>
    </div>
  )
}
