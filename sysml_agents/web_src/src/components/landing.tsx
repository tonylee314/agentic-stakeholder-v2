import { useEffect, useRef, useState } from "react"
import { Upload } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { AGENT_STYLE, MAX_UPLOAD, api } from "@/lib/sysml"
import { cn } from "@/lib/utils"
import type { ExampleInfo } from "@/types"

const STEPS = [
  { id: "requirements", name: "Requirements", text: "What the system must do, and what satisfies and verifies it." },
  { id: "structure", name: "Structure", text: "Blocks, internal structure, interfaces and parametrics." },
  { id: "behavior", name: "Behavior", text: "Use cases, activities, state machines: how it operates." },
  { id: "packages", name: "Packages", text: "How the model is organized and where to start reading." },
  { id: "validator", name: "Validator", text: "Checks every claim against your file; a rejected pillar is redone alone." },
  { id: "synth", name: "Synthesizer", text: "Collects the validated pillars, cross-checks them, explains to stakeholders." },
]

interface Props { onStart: (s: { file?: File; example?: string }) => Promise<string | null>; failure?: string; onDismissFailure?: () => void }

export function Landing({ onStart, failure, onDismissFailure }: Props) {
  const [examples, setExamples] = useState<ExampleInfo[]>([])
  const [over, setOver] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => { api<ExampleInfo[]>("/api/examples").then(setExamples).catch(() => setExamples([])) }, [])

  const go = async (s: { file?: File; example?: string }) => { onDismissFailure?.(); setProblem(await onStart(s)) }
  const message = problem ?? failure
  return (
    <main className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-12">
      <div className="rise">
        <p className="font-mono text-xs font-medium uppercase tracking-[0.16em] text-primary">SysML v2 · explained for your role</p>
        <h1 className="mt-3 max-w-3xl text-4xl font-semibold leading-[1.08] tracking-tight sm:text-5xl">Understand a SysML v2 model, whoever you are.</h1>
        <p className="mt-4 max-w-2xl text-lg text-muted-foreground">
          Upload a textual <code className="font-mono text-base">.sysml</code> file. Four analyst agents read it in parallel, one per pillar; an
          independent validator checks their claims against your file, and a synthesizer collects only what passes.
        </p>
      </div>

      {message && (
        <Alert variant="destructive" className="rise">
          <AlertTitle>{failure && !problem ? "The analysis did not finish" : "That file can't be used"}</AlertTitle>
          <AlertDescription>{message}{failure && !problem ? " Choose a file or an example below to try again." : ""}</AlertDescription>
        </Alert>
      )}

      <label
        className={cn("rise flex cursor-pointer flex-col items-center gap-2 border-2 border-dashed border-input bg-card px-6 py-12 text-center hover:border-highlight hover:bg-highlight/5 focus-within:border-highlight focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ring", over && "border-highlight bg-highlight/5")}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files[0]; if (f) void go({ file: f }) }}>
        <input ref={input} type="file" accept=".sysml,.kerml,.txt" className="sr-only"
          onChange={(e) => { const f = e.target.files?.[0]; if (f) void go({ file: f }); e.target.value = "" }} />
        <Upload className="size-8 text-primary" aria-hidden />
        <span className="text-lg font-semibold">Drop a .sysml file here, or click to browse</span>
        <span className="text-sm text-muted-foreground">Textual SysML v2 notation · .sysml, .kerml or .txt · up to {MAX_UPLOAD / 1048576} MB</span>
      </label>

      {examples.length > 0 && (
        <div className="flex flex-wrap items-center justify-center gap-2">
          <span className="text-sm text-muted-foreground">No file handy? Try an example:</span>
          {examples.map((f) => <Button key={f.file} type="button" variant="outline" onClick={() => void go({ example: f.file })}>{f.label}</Button>)}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {STEPS.map((s, i) => (
          <Card key={s.id} size="sm" className="rise py-3" style={{ animationDelay: `${i * 50}ms` }}>
            <CardContent className="flex flex-col gap-1">
              <span className="font-mono text-[10.5px] text-muted-foreground">0{i + 1}</span>
              <b className={cn("text-base", AGENT_STYLE[s.id].text)}>{s.name}</b>
              <span className="text-sm text-muted-foreground">{s.text}</span>
            </CardContent>
          </Card>
        ))}
      </div>
    </main>
  )
}
