import { useCallback, useEffect, useRef, useState } from "react"
import { Check, Loader2, X } from "lucide-react"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Empty, Refs } from "@/components/bits"
import { useApp } from "@/lib/app-context"
import { api, pct } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { QuizChoice, QuizFeedback, QuizQuestion } from "@/types"

const TOPICS = [["all", "All"], ["requirements", "Requirements"], ["structure", "Structure"], ["behavior", "Behavior"],
  ["unanswerable", "What's missing"]] as const
const SET = 5

interface Done { question: string; correct: boolean }
type Why = { state: "idle" | "loading" | "done" | "error"; text: string }
const IDLE: Why = { state: "idle", text: "" }

/** What the file says about one choice, with its source line. Shown for every choice once an answer is checked. */
function ChoiceNote({ c, open }: { c: QuizChoice; open: (c: QuizChoice) => void }) {
  return (
    <div className={cn("ml-3 border-l-2 py-1 pl-3 text-xs", c.correct ? "border-success" : c.chosen ? "border-destructive" : "border-border")}>
      <div className="text-foreground">{c.note}</div>
      {c.source_line && (
        <div className="mt-1 text-muted-foreground">
          Line{" "}
          <Button type="button" variant="link" className="h-auto p-0 text-xs" onClick={() => open(c)}>{c.line}</Button>:
          <code className="mt-0.5 block whitespace-pre-wrap break-words rounded bg-muted px-2 py-1 font-mono">{c.source_line}</code>
        </div>
      )}
    </div>
  )
}

/** "Check your understanding": questions built from the file itself, so every answer is exact.
 *  A mental-model test (Hoffman et al. 2018) rather than a satisfaction rating; no model calls except the optional
 *  "explain in more detail" after a wrong answer. */
export function Quiz() {
  const { final, select, setMainTab } = useApp()
  const [topic, setTopic] = useState("all")
  const [offset, setOffset] = useState(0)
  const [qs, setQs] = useState<QuizQuestion[] | null>(null)
  const [err, setErr] = useState("")
  const [i, setI] = useState(0)
  const [choice, setChoice] = useState<string | null>(null)
  const [fb, setFb] = useState<QuizFeedback | null>(null)
  const [busy, setBusy] = useState(false)
  const [why, setWhy] = useState<Why>(IDLE)
  const [done, setDone] = useState<Done[]>([])
  const shownAt = useRef(Date.now())
  const session = useRef(Math.random().toString(36).slice(2, 10))

  const load = useCallback(async (t: string, off: number) => {
    setQs(null); setErr(""); setI(0); setChoice(null); setFb(null); setWhy(IDLE); setDone([])
    try {
      const r = await api<{ questions: QuizQuestion[] }>(`/api/quiz/${final.key}?n=${SET}&offset=${off}&category=${t}`)
      setQs(r.questions); shownAt.current = Date.now()
    } catch (e) { setErr((e as Error).message) }
  }, [final.key])
  useEffect(() => { void load(topic, offset) }, [load, topic, offset])

  if (err) return <Empty>{err}</Empty>
  if (!qs) return <Empty><Loader2 className="mx-auto size-4 animate-spin" /></Empty>
  if (!qs.length) return <Empty>No more questions on this topic. Pick another topic or start over.</Empty>

  const q = qs[i]
  const finished = done.length === qs.length && fb === null
  const picked = q.options.find((o) => o.key === choice)
  const openSource = (c: QuizChoice) => { if (c.ids[0]) select(c.ids[0]); setMainTab("source") }

  const submit = async () => {
    if (!choice || busy) return
    setBusy(true)
    try {
      setFb(await api<QuizFeedback>(`/api/quiz/${final.key}/answer`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ item_id: q.id, choice, seconds: (Date.now() - shownAt.current) / 1000, session: session.current }),
      }))
    } catch (e) { setErr((e as Error).message) }
    setBusy(false)
  }
  const explainMore = async () => {
    if (!choice) return
    setWhy({ state: "loading", text: "" })
    try {
      const r = await api<{ explanation: string }>(`/api/quiz/${final.key}/explain`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ item_id: q.id, choice }),
      })
      setWhy({ state: "done", text: r.explanation })
    } catch (e) { setWhy({ state: "error", text: (e as Error).message }) }
  }
  const next = () => {
    setDone((d) => [...d, { question: q.question, correct: !!fb?.correct }])
    setFb(null); setChoice(null); setWhy(IDLE)
    if (i + 1 < qs.length) { setI(i + 1); shownAt.current = Date.now() }
  }
  const move = (from: number, step: number) => {            // arrow keys move the selection, like a native radio group
    const o = q.options[(from + step + q.options.length) % q.options.length]
    setChoice(o.key)
    queueMicrotask(() => document.getElementById(`quiz-opt-${o.key}`)?.focus())
  }
  const right = done.filter((d) => d.correct).length

  return (
    <div className="flex min-w-0 flex-col gap-3 text-sm">
      <p className="text-xs text-muted-foreground">
        Check your understanding of this model. Questions come straight from the file, so every answer is exact. Your answers
        are saved with this analysis for study use.
      </p>
      <ToggleGroup variant="outline" size="sm" className="flex-wrap" value={[topic]} onValueChange={(v) => { if (v[0]) { setTopic(v[0]); setOffset(0) } }} aria-label="Quiz topic">
        {TOPICS.map(([k, n]) => <ToggleGroupItem key={k} value={k}>{n}</ToggleGroupItem>)}
      </ToggleGroup>

      {finished ? (
        <div className="rise flex flex-col gap-2 rounded-lg border p-3">
          <b>{right} of {done.length} correct ({pct(right / done.length)})</b>
          {done.some((d) => !d.correct) && (
            <div className="text-xs text-muted-foreground">
              To review:
              <ul className="mt-1 list-disc pl-5">{done.filter((d) => !d.correct).map((d, n) => <li key={n}>{d.question}</li>)}</ul>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <Button type="button" onClick={() => setOffset(offset + SET)}>Next set</Button>
            <Button type="button" variant="outline" onClick={() => void load(topic, offset)}>Try this set again</Button>
          </div>
        </div>
      ) : (
        <div className="flex min-w-0 flex-col gap-3 rounded-lg border p-3">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>Question {i + 1} of {qs.length}</span>
            <Badge variant="secondary" className="capitalize">{q.category === "unanswerable" ? "what's missing" : q.category}</Badge>
          </div>
          <b className="text-sm">{q.question}</b>
          <div role="radiogroup" aria-label="Answers" className="flex flex-col gap-2">
            {q.options.map((o, n) => {
              const isPicked = choice === o.key
              const c = fb?.choices.find((x) => x.key === o.key)
              const showRight = !!fb && o.key === fb.correct_key
              const showWrong = !!fb && isPicked && !fb.correct
              return (
                <div key={o.key} className="flex flex-col gap-1">
                  <Button id={`quiz-opt-${o.key}`} type="button" role="radio" aria-checked={isPicked} variant="outline" disabled={!!fb}
                    tabIndex={isPicked || (!choice && n === 0) ? 0 : -1}
                    onClick={() => setChoice(o.key)}
                    onKeyDown={(e) => {
                      if (e.key === "ArrowDown" || e.key === "ArrowRight") { e.preventDefault(); move(n, 1) }
                      else if (e.key === "ArrowUp" || e.key === "ArrowLeft") { e.preventDefault(); move(n, -1) }
                    }}
                    className={cn("h-auto justify-start whitespace-normal py-2 text-left transition-[background-color,border-color,box-shadow,transform] active:scale-[0.99]",
                      isPicked && !fb && "border-primary bg-primary/15 font-medium ring-2 ring-primary/40",
                      showRight && "border-success bg-success/10 text-success disabled:opacity-100",
                      showWrong && "border-destructive bg-destructive/10 text-destructive disabled:opacity-100")}>
                    <span className={cn("grid size-5 shrink-0 place-items-center rounded-full border font-mono text-[11px]",
                      isPicked && !fb ? "border-primary bg-primary text-primary-foreground" : "border-border text-muted-foreground",
                      showRight && "border-success bg-success text-background", showWrong && "border-destructive bg-destructive text-background")}>
                      {showRight || (isPicked && !fb) ? <Check className="size-3" /> : showWrong ? <X className="size-3" /> : o.key}
                    </span>
                    <span className="min-w-0 break-words">{o.label}</span>
                  </Button>
                  {fb && c && (!fb.correct || showRight) && <ChoiceNote c={c} open={openSource} />}
                </div>
              )
            })}
          </div>
          <span className="sr-only" aria-live="polite">{picked && !fb ? `Selected ${picked.key}: ${picked.label}` : ""}</span>

          {!fb ? (
            <>
              <Button type="button" className="w-fit" disabled={!choice || busy} onClick={() => void submit()}>
                {busy && <Loader2 className="animate-spin" data-icon="inline-start" />}Check answer
              </Button>
              <span className="text-[11px] text-muted-foreground">
                {picked ? <>You selected <b className="text-foreground">{picked.key}</b>. Press Check answer when you are ready, or pick another.</> : "Choose an answer, then press Check answer."}
              </span>
            </>
          ) : (
            <div className="rise flex min-w-0 flex-col gap-2">
              <b className={fb.correct ? "text-success" : "text-destructive"}>{fb.correct ? "Correct." : `Not quite. The answer is: ${fb.correct_label}`}</b>
              {fb.correct ? (
                <details className="text-xs">
                  <summary className="cursor-pointer text-muted-foreground">Why the other choices do not fit</summary>
                  <div className="mt-2 flex flex-col gap-2">
                    {fb.choices.filter((c) => !c.correct).map((c) => (
                      <div key={c.key}><div className="mb-0.5 font-medium">{c.key}. {c.label}</div><ChoiceNote c={c} open={openSource} /></div>
                    ))}
                  </div>
                </details>
              ) : (
                <>
                  <p className="text-xs text-muted-foreground">Each choice is explained above, with the line of the file it comes from. Elements involved:</p>
                  <div><Refs ids={fb.evidence} /></div>
                  {why.state === "idle" && (
                    <Button type="button" variant="outline" size="sm" className="w-fit" onClick={() => void explainMore()}>Explain in more detail</Button>
                  )}
                  {why.state === "loading" && <span className="flex items-center gap-2 text-xs text-muted-foreground"><Loader2 className="size-3.5 animate-spin" />Writing an explanation from the evidence…</span>}
                  {why.state === "done" && (
                    <div className="rise rounded-md border bg-muted/40 px-3 py-2 text-xs">
                      <div className="mb-1 font-medium text-muted-foreground">Explanation (written by the model from the evidence above)</div>
                      <p className="whitespace-pre-line">{why.text}</p>
                    </div>
                  )}
                  {why.state === "error" && (
                    <Alert variant="destructive"><AlertDescription>{why.text} <Button type="button" variant="link" className="h-auto p-0 text-xs" onClick={() => void explainMore()}>Try again</Button></AlertDescription></Alert>
                  )}
                </>
              )}
              <Button type="button" className="w-fit" onClick={next}>{i + 1 < qs.length ? "Next question" : "See results"}</Button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
