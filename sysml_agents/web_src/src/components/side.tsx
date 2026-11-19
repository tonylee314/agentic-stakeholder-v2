import { useEffect, useRef, useState } from "react"
import { ArrowDown, CornerDownRight, Loader2, TriangleAlert, Wrench } from "lucide-react"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"
import { Empty, Ref, Refs, SectionTitle } from "@/components/bits"
import { FactCheckPanel } from "@/components/fact-check"
import { LlmProgress } from "@/components/llm-progress"
import type { Answer } from "@/hooks/use-guide"
import type { FactCheck } from "@/types"
import { useApp } from "@/lib/app-context"
import { AGENT_STYLE, PILLARS, plural, renderInline, renderMarkdown, short } from "@/lib/sysml"
import { markHtml, type Mark } from "@/lib/mark"
import { cn } from "@/lib/utils"

export function Inspector() {
  const { final, elements, selected, guide, setMainTab } = useApp()
  const e = selected ? elements[selected] : null
  if (!e) {
    return <Empty>Select an element in any view to see what it is, how it connects, and what each analyst said about it.<br />
      Try the <b>Diagrams</b> tab and click a part.</Empty>
  }
  const rels = final.index.relations.filter((r) => r.resolved && (r.src === e.id || r.dst === e.id) && r.kind !== "import")
  const notes = PILLARS.flatMap((p) => {
    const rec = final.pillars[p.key]
    return rec.output.elements.filter((n) => n.id === e.id).map((n) => ({ ...n, pillar: p, validated: rec.validated }))
  })
  const kids = e.children.filter((c) => !short(c).startsWith("<"))
  const snippet = final.views.snippets[e.id]
  const explains = guide.inspectThread.filter((a) => a.focus === e.id)     // the Inspector's own history, for this element
  const askHere = (question: string, from: Answer) => void guide.ask({ question, focus: e.id, to: "inspect", parent: from })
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
          {explains.map((a) => <AnswerCard key={a.id} a={a} ask={askHere} thread={explains} />)}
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

/** Scroll to an answer card and let it glow once, so the reader sees where it is. */
function jumpTo(id: number) {
  const el = document.getElementById(`answer-${id}`)
  if (!el) return
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
  el.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" })
  el.classList.remove("answer-arrive")
  void el.offsetWidth                                  // restart the animation
  el.classList.add("answer-arrive")
}

/** Header chips that make the fact check's result visible without opening the panel. Nothing is shown when every claim holds. */
function CheckChip({ fc }: { fc?: FactCheck }) {
  if (!fc || fc.error) return null
  const fixed = fc.claims.filter((c) => c.fixed).length
  const wrong = (fc.counts.contradicted ?? 0) - fixed, miss = fc.counts.unsupported ?? 0
  return (
    <>
      {fixed > 0 && (
        <Badge variant="outline" className="gap-1 border-pillar-packages bg-pillar-packages font-medium text-white dark:text-black"
          title="The fact check found statements the file contradicts and corrected them; the corrected words are in purple">
          <Wrench aria-hidden className="size-3" />{fixed} fixed
        </Badge>
      )}
      {wrong > 0 && (
        <Badge variant="outline" className="gap-1 border-destructive/40 bg-destructive/10 text-destructive" title="See the Fact check below the answer">
          <TriangleAlert aria-hidden className="size-3" />{wrong} contradicted
        </Badge>
      )}
      {miss > 0 && (
        <Badge variant="outline" className="gap-1 border-pillar-packages/50 bg-pillar-packages/10 text-pillar-packages" title="Underlined in purple in the answer; see the Fact check below">
          <TriangleAlert aria-hidden className="size-3" />{miss} not in the file
        </Badge>
      )}
    </>
  )
}

/** The marks the fact check puts in the answer text. The corrected view marks the fixed words purple; the original view strikes the
 *  contradicted words through. Both underline words the file does not support. */
function marksFor(fc: FactCheck | undefined, corrected: boolean): Mark[] {
  if (!fc) return []
  const out: Mark[] = []
  if (corrected) {
    for (const f of fc.correction?.fixes ?? [])
      if (f.after) out.push({ text: f.after, cls: "fc-fixed", title: `Fixed by the fact check.${f.before ? ` Was: "${f.before}".` : ""}${f.why ? ` ${f.why}` : ""}` })
  } else {
    for (const c of fc.claims)
      if (c.verdict === "contradicted" && c.quote) out.push({ text: c.quote, cls: "fc-wrong", title: `Contradicted by the file. ${c.evidence}`.trim() })
  }
  for (const c of fc.claims)
    if (c.verdict === "unsupported" && c.quote) out.push({ text: c.quote, cls: "fc-unsup", title: `The file doesn't say this. ${c.evidence}`.trim() })
  return out
}

/** One answer. `ask` sends a follow-up question to the same place the answer is shown (Guide chat or Inspector). */
function AnswerCard({ a, ask, thread }: { a: Answer; ask: (question: string, from: Answer) => void; thread: Answer[] }) {
  const { guide } = useApp()
  const [showOriginal, setShowOriginal] = useState(false)
  const box = useRef<HTMLDivElement>(null)
  // A new question scrolls to its card. While the card is still the last, short thing in the list the panel cannot scroll it to the
  // top, so it scrolls again when the answer arrives, unless the reader has moved away from the card in the meantime.
  const fresh = useRef(a.pending)
  const born = useRef(Date.now())
  useEffect(() => {
    if (!fresh.current || !box.current) return
    const el = box.current
    if (!a.pending) {
      fresh.current = false
      const pane = el.closest(".overflow-y-auto")
      if (pane && Date.now() - born.current > 4000) {             // a quick (cached) answer: the first scroll may still be moving
        const r = el.getBoundingClientRect(), p = pane.getBoundingClientRect()
        if (r.top > p.bottom - 24 || r.bottom < p.top) return     // the reader is elsewhere: leave the scroll alone
      }
    }
    const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
    requestAnimationFrame(() => el.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" }))
  }, [a.pending])
  const asked = new Map(thread.filter((x) => x.parent?.id === a.id).map((x) => [x.label, x.id]))     // follow-ups already asked from here
  const who = guide.personas.find((p) => p.id === a.role)?.short ?? a.role
  const head = (
    <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
      {a.parent && (
        <button type="button" className="basis-full text-left hover:text-foreground" onClick={() => jumpTo(a.parent!.id)}>
          <CornerDownRight aria-hidden className="mr-1 inline size-3" />Follow-up to “{a.parent.label}”
        </button>
      )}
      <span className="font-medium text-foreground">{a.label}</span>
      <Badge variant="secondary">{who}</Badge>
      {a.res?.cached && <Badge variant="outline" title="Served from the cache: no model call">cached</Badge>}
      {a.checking && <Badge variant="outline" className="gap-1 border-pillar-packages bg-pillar-packages font-medium text-white dark:text-black" title="The answer is shown; an independent model is still checking it"><Loader2 aria-hidden className="size-3 animate-spin" />checking…</Badge>}
      {!a.checking && <CheckChip fc={a.res?.fact_check} />}
    </div>
  )
  if (a.pending) return (
    <div ref={box} id={`answer-${a.id}`} className="answer-arrive scroll-mt-4 border p-3" aria-busy>{head}
      <Skeleton className="my-2 h-3.5" /><Skeleton className="my-2 h-3.5 w-4/5" /><Skeleton className="my-2 h-3.5 w-3/5" />
      <LlmProgress kind="answer" label="Writing the answer" />
      <p className="mt-1.5 text-xs text-muted-foreground">The answer shows first; it is fact-checked against the file right after. The estimate comes from your earlier questions, and repeated questions answer instantly.</p>
    </div>
  )
  if (a.error || !a.res) return (
    <div ref={box} id={`answer-${a.id}`} className="scroll-mt-4 border p-3">{head}
      <Alert variant="destructive"><AlertDescription>{a.error ?? "No answer came back."} You can ask again.</AlertDescription></Alert>
    </div>
  )
  const r = a.res
  const fix = r.fact_check?.correction
  const corrected = !!fix && !showOriginal
  const answer = corrected ? fix.answer : r.answer
  const keyPoints = corrected ? fix.key_points : r.key_points
  const marks = marksFor(r.fact_check, corrected)
  const fixCount = r.fact_check?.claims.filter((c) => c.fixed).length || fix?.fixes.length || 0
  const removed = (fix?.fixes ?? []).filter((f) => !f.after && f.before)
  return (
    <div ref={box} id={`answer-${a.id}`} className="rise scroll-mt-4 border border-l-4 border-l-highlight p-3">
      {head}
      {fix && (
        <div className="mb-2 border border-pillar-packages/50 bg-pillar-packages/10 px-2.5 py-1.5 text-xs" role="note">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <Wrench aria-hidden className="size-3.5 text-pillar-packages" />
            <span className="font-medium text-pillar-packages">
              {showOriginal ? "Original answer, before the fact check" : "Corrected after fact check"}
            </span>
            <span className="text-muted-foreground">
              {showOriginal ? "Struck-through words contradict the file." : `${plural(fixCount, "statement")} the file contradicts ${fixCount === 1 ? "was" : "were"} fixed; the new words are in purple.`}
            </span>
            <Button type="button" variant="link" size="xs" className="h-auto px-0 text-xs" onClick={() => setShowOriginal((v) => !v)}>
              {showOriginal ? "Show corrected" : "Show original"}
            </Button>
          </div>
          {!showOriginal && removed.length > 0 && (
            <ul className="mt-1 list-disc pl-5 text-muted-foreground">
              {removed.map((f, i) => <li key={i}>Removed: <span className="line-through">{f.before}</span>{f.why ? ` (${f.why})` : ""}</li>)}
            </ul>
          )}
        </div>
      )}
      <div className="md text-sm" dangerouslySetInnerHTML={{ __html: markHtml(renderMarkdown(answer), marks) }} />
      {keyPoints.length > 0 && <ul className="my-2 list-disc pl-5 text-sm">{keyPoints.map((k, i) => <li key={i} dangerouslySetInnerHTML={{ __html: markHtml(renderInline(k), marks) }} />)}</ul>}
      {(r.assumptions ?? []).length > 0 && (
        <div className="mt-2 border border-pillar-packages/50 bg-pillar-packages/10 text-pillar-packages px-2.5 py-1.5 text-xs">
          <div className="flex items-center gap-1.5 font-medium"><TriangleAlert aria-hidden className="size-3.5" />Not in the model, or assumed</div>
          <ul className="list-disc pl-4">{r.assumptions!.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </div>
      )}
      {a.checking && (
        <div className="mt-3 border px-2.5 py-2" role="status" aria-live="polite">
          <LlmProgress kind="check" label="Fact-checking each claim against the file, and fixing what it contradicts" />
        </div>
      )}
      {r.fact_check && <FactCheckPanel fc={r.fact_check} />}
      {r.related_ids.length > 0 && <div className="mt-2"><div className="text-xs text-muted-foreground">Look at</div><Refs ids={r.related_ids} /></div>}
      {r.follow_ups.length > 0 && (
        <div className="mt-3">
          <div className="text-xs text-muted-foreground">Go deeper</div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {r.follow_ups.map((f, i) => {
              const done = asked.get(f)
              return done !== undefined ? (
                <Button key={i} type="button" variant="outline" size="sm" aria-label={`${f}, asked: go to its answer below`}
                  className="h-auto max-w-full gap-1.5 whitespace-normal border-pillar-packages bg-pillar-packages/15 py-1 text-left font-medium text-foreground [overflow-wrap:anywhere] hover:bg-pillar-packages/25"
                  onClick={() => jumpTo(done)}>
                  <ArrowDown aria-hidden className="text-pillar-packages" />{f}
                  <span className="whitespace-nowrap text-[10.5px] font-normal text-pillar-packages">asked · see below</span>
                </Button>
              ) : (
                <Button key={i} type="button" variant="outline" size="sm" className="h-auto max-w-full whitespace-normal py-1 text-left [overflow-wrap:anywhere]" disabled={guide.busy} onClick={() => ask(f, a)}>{f}</Button>
              )
            })}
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
            {guide.persona.starters.map((s) => {
              const done = guide.thread.find((a) => !a.parent && a.label === s)
              return done ? (
                <Button key={s} type="button" variant="outline" size="sm" aria-label={`${s}, asked: go to its answer`}
                  className="h-auto max-w-full gap-1.5 whitespace-normal border-pillar-packages bg-pillar-packages/15 py-1 text-left font-medium [overflow-wrap:anywhere] hover:bg-pillar-packages/25"
                  onClick={() => jumpTo(done.id)}>
                  <ArrowDown aria-hidden className="text-pillar-packages" />{s}
                  <span className="whitespace-nowrap text-[10.5px] font-normal text-pillar-packages">asked · see below</span>
                </Button>
              ) : (
                <Button key={s} type="button" variant="outline" size="sm" className="h-auto max-w-full whitespace-normal py-1 text-left [overflow-wrap:anywhere]" disabled={guide.busy} onClick={() => void guide.ask({ question: s })}>{s}</Button>
              )
            })}
          </div>
        </div>
      )}
      <div>
        <div className="mb-1.5 text-xs font-medium text-muted-foreground">Or ask your own question</div>
        <Textarea value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. How do the main parts work together? Which parts do I own?"
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); send() } }} aria-label="Your question" />
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Button type="button" onClick={send} disabled={!q.trim() || guide.busy}>{guide.busy && <Loader2 className="animate-spin" data-icon="inline-start" />}Ask</Button>
          {selected && <Button type="button" variant="outline" onClick={() => void guide.ask({ focus: selected })} disabled={guide.busy}>Explain {short(selected)}</Button>}
          <span className="text-[11px] text-muted-foreground">Ctrl+Enter sends</span>
        </div>
      </div>
      <div className="flex flex-col gap-3">{guide.thread.map((a) => <AnswerCard key={a.id} a={a} thread={guide.thread} ask={(question, from) => void guide.ask({ question, parent: from })} />)}</div>
    </div>
  )
}
