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
/** `letter` is empty for the Terms table in the executive summary, which is not an appendix table. */
export interface TableBlock { type: "table"; prov: "parser"; id: string; letter: string; title: string; tables: ReportTable[] }
/** One symbol or number of a display equation; `researcher` marks a unit or meaning set in names/<model>.json, not in the model. */
export interface EquationWhere { symbol: string; meaning: string; researcher: boolean }
/** A display equation (ME and SE analysis sections). `latex` is empty when the expression could not be read; show `source` then. */
export interface EquationBlock { type: "equation"; prov: "parser"; n: number; latex: string; unicode: string; source: string; where: EquationWhere[] }
/** The shaded "Key points" box at the start of a body section. */
export interface KeyPointsBlock { type: "keypoints"; prov: "template"; items: string[] }
export type ReportBlock = TextBlock | ListBlock | FigureBlock | TableBlock | EquationBlock | KeyPointsBlock
export interface ReportSection {
  id: string
  /** Null for the appendix, which is not numbered. */
  number: number | null
  title: string
  appendix: boolean
  ids: string[]
  blocks: ReportBlock[]
}
/** One figure of the report. `spec` is a diagram spec like the Diagrams tab draws, with plain names; null when the figure is not available. */
export interface ReportFigure {
  kind: string
  /** Null for a kind this role's report does not place. */
  n: number | null
  caption: string
  alt: string
  available: boolean
  spec: DiagramSpec | null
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

// ---- Diagrams: the catalog and one spec, as GET /api/diagrams/{key} and /api/diagrams/{key}/{id} return them ----
export interface DiagramFrame {
  type: string
  element_kind: string
  context: string
  name: string
  /** The name in the second bracket of the header. Only Final Report figures set it; the Diagrams tab passes the catalog name. */
  title?: string
}
export interface DiagramCatalogEntry {
  id: string
  name: string
  frame: DiagramFrame
}
export interface DiagramCatalogType {
  type: string
  label: string
  diagrams: DiagramCatalogEntry[]
  empty_reason: string
}
export interface DiagramCatalog {
  types: DiagramCatalogType[]
}
export interface DiagramCompartment {
  title: string
  lines: string[]
  /** "doc": wrapped documentation text (italic, can be hidden); "constraint": an expression. */
  kind?: "doc" | "constraint"
}
export interface DiagramNode {
  id: string
  ref: string | null
  kind: string | null
  shape: string
  stereotype: string | null
  name: string
  type: string | null
  multiplicity: string | null
  compartments: DiagramCompartment[]
  parent: string | null
  direction: string | null
  conjugated: boolean
  boundary: boolean
  marker: { kind: string; target: string } | null
  doc: string
  /** Text drawn in place of `name` on a port or parameter, with its type (for example `heatIn : ~HeatPort`). */
  label?: string
  // shape-specific fields the later diagram types use
  req_id?: string
  text?: string
  status?: string
  expression?: string
  params?: { name: string; type: string; direction: string | null }[]
  variant?: string
  order?: number
  /** Final Report figures only: a requirement nothing meets (dashed outline), and an equation input tied to a design value (filled). */
  unmet?: boolean
  bound?: boolean
}
export interface DiagramEdge {
  id: string
  ref: string | null
  kind: string
  label: string
  src: string
  dst: string
  src_port: string | null
  dst_port: string | null
  src_part: string | null
  dst_part: string | null
  role: string | null
  src_mult: string | null
  dst_mult: string | null
  trigger?: string
  guard?: string
  effect?: string
  order?: number
  src_ref?: string
  dst_ref?: string
}
export interface DiagramLegendItem {
  kind?: string
  shape?: string
  label: string
}
export interface DiagramSpec {
  frame: DiagramFrame
  about: string
  nodes: DiagramNode[]
  edges: DiagramEdge[]
  legend: DiagramLegendItem[]
}
export interface ExampleInfo {
  file: string
  label: string
}
