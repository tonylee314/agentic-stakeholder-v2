// Shapes of final.json and the API. Agent output is free-form JSON, so some fields stay loosely typed.
/* eslint-disable @typescript-eslint/no-explicit-any */
export type Json = any

export interface Elem {
  id: string
  kind: string
  name: string
  parent: string | null
  line: number
  type: string | null
  supers: string[]
  multiplicity: string | null
  value: string | null
  direction: string | null
  conjugated: boolean
  doc: string
  children: string[]
  pillar: string
}
export interface Rel {
  src: string
  dst: string
  kind: string
  line: number
  resolved: boolean
  label: string
}
export interface Attempt {
  score: number
  grounding: number
  coverage: number
  completeness: number
  passed: boolean
  invented: string[]
  missing: string[]
  empty_fields: string[]
  error: string
  attempt?: number
  seconds?: number
  reason?: string
}
export interface Issue {
  severity: string
  claim: string
  problem?: string
  ids: string[]
  overruled?: boolean
}
export interface Semantic {
  checked: boolean
  verdict: string
  issues: Issue[]
  history: { round: number; verdict: string; issues: Issue[] }[]
  error: string
}
export interface Finding {
  severity: string
  text: string
  ids: string[]
  source?: string
}
export interface PillarOut {
  summary: string
  elements: { id: string; role?: string; explanation?: string }[]
  relations: Json[]
  findings: Finding[]
  details: Record<string, Json>
}
export interface PillarRec {
  validated: boolean
  unchecked?: boolean
  auto_passed: boolean
  score: number
  output: PillarOut
  attempts: Attempt[]
  semantic: Semantic
}
export interface ReqRow {
  id: string
  name: string
  kind: string
  doc: string
  limits: string[]
  subject: string | null
  satisfied_by: string[]
  verified_by: string[]
  status: "satisfied" | "unverified" | "unsatisfied"
  defined_by: string | null
  line: number
}
export interface TreeNode {
  id: string
  name: string
  kind: string
  children?: TreeNode[]
}
export interface Views {
  soi_guess: string | null
  bdd: Json[]
  ibd: { root: string | null; elements: Json[] }
  parametrics: {
    rows: { id: string; name: string; kind: string; type: string | null; body: string }[]
    binds: { src: string; dst: string }[]
  }
  requirements: ReqRow[]
  trace: Json[]
  behavior: Json[]
  packages: { tree: TreeNode[]; imports: { from: string; to: string; resolved: boolean }[] }
  snippets: Record<string, string>
  rule_checks: Finding[]
}
export interface ValidatorRound {
  round: number
  seconds: number
  pillars: string[]
  error: string
  verdicts: Record<string, { verdict: string; issues: number }>
}
export interface Final {
  key: string
  filename: string
  model: string
  synth_model: string
  threshold: number
  validator: { model: string; rounds: ValidatorRound[]; separate_model: boolean; available: boolean }
  index: { elements: Record<string, Elem>; relations: Rel[]; warnings: string[]; stats: Record<string, number> }
  views: Views
  pillars: Record<string, PillarRec>
  synthesis: { validated: boolean; score: number; attempts: Attempt[]; output: Json | null }
  usage: { llm_calls: number; cached_calls: number; seconds: number; attempts: Record<string, number> }
  source: string
}
export interface Claim {
  text: string
  verdict: "supported" | "contradicted" | "unsupported" | "irrelevant"
  ids: string[]
  evidence: string
  flags?: string[]
  overruled?: boolean
  /** The exact words in the answer this claim comes from (only when they were found verbatim). */
  quote?: string
  /** The source line that decides the verdict. */
  line?: number
  /** A contradicted claim that the automatic correction fixed. */
  fixed?: boolean
}
export interface Correction {
  answer: string
  key_points: string[]
  fixes: { before: string; after: string; why: string }[]
}
export interface FactCheck {
  claims: Claim[]
  counts: Record<string, number>
  fact_score: number | null
  error: string
  /** Present when contradicted claims were fixed: the corrected answer and what changed. */
  correction?: Correction
}
export interface ExplainResult {
  answer: string
  key_points: string[]
  related_ids: string[]
  follow_ups: string[]
  learn_more: { topic: string; why: string }[]
  assumptions?: string[]
  fact_check?: FactCheck
  /** The server sends the answer first; the fact check follows from POST /api/explain/check. */
  fact_check_pending?: boolean
  cached?: boolean
}
export interface QuizQuestion {
  id: string
  question: string
  category: string
  kind: string
  options: { key: string; label: string }[]
}
export interface QuizChoice {
  key: string
  label: string
  correct: boolean
  chosen: boolean
  note: string        // what the file says about this choice, from the parser
  ids: string[]
  line: number
  source_line: string
}
export interface QuizFeedback {
  correct: boolean
  correct_key: string
  correct_label: string
  evidence: string[]
  line: number
  source_line: string
  choices: QuizChoice[]
}
export interface Persona {
  id: string
  label: string
  short: string
  starters: string[]
}

// ---- Final report, version 2 (POST /api/report; contract in docs/REPORT_SPEC.md section 10) ----
export type Prov = "template" | "static" | "model" | "synthesis" | "parser"
export interface TextBlock { type: "text"; prov: Prov; text: string; field?: string }
export interface ListBlock { type: "list"; prov: Prov; items: string[]; field?: string }
export interface FigureBlock { type: "figure"; prov: "parser"; kind: string; n: number; caption: string; alt: string }
export interface ReportTable { columns: string[]; rows: string[][] }
export interface TableBlock { type: "table"; prov: "parser"; id: string; letter: string; title: string; tables: ReportTable[] }
export type ReportBlock = TextBlock | ListBlock | FigureBlock | TableBlock
export interface ReportSection {
  id: string
  /** Null for the appendix, which is not numbered. */
  number: number | null
  title: string
  appendix: boolean
  ids: string[]
  blocks: ReportBlock[]
}
/** One figure of the report. `elements` are Cytoscape nodes and edges, as the other graphs use them. */
export interface ReportFigure {
  kind: string
  /** Null for a kind this role's report does not place. */
  n: number | null
  caption: string
  alt: string
  available: boolean
  layout: string
  elements: Json[]
}
export interface Report {
  spec_version: string
  role: string
  header: {
    model_name: string
    file: string
    source_sha256: string
    analysis_key: string
    analysis_date: string
    report_date: string
    audience: string
    line: string
    /** Title block of the sheet and the Word file. */
    title: string
    subtitle: string
    role_line: string
    role: string
    meta_line: string
  }
  /** `notes_present` is true only when the server runs with model notes on. */
  trust?: { notes_present?: boolean }
  sections: ReportSection[]
  figures: Record<string, ReportFigure>
  checks: Record<string, Json>
  usage: { model_calls: number; cached: boolean }
  /** The finished Markdown export. */
  markdown: string
}
