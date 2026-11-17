import { store } from "@/lib/sysml"

/** How long a kind of model call usually takes, in seconds. The first guess is rough; after that it is the median of the last few real
 *  calls on this computer (cached answers do not count, they come back at once). */
export type EtaKind = "answer" | "check" | "explain"

// "answer" is the answer alone (the fact check is "check"). Its storage key changed when the two were split, so the old 60 s+ timings are not reused.
const FIRST_GUESS: Record<EtaKind, number> = { answer: 12, check: 30, explain: 10 }
const KEY: Record<EtaKind, string> = { answer: "answer2", check: "check", explain: "explain" }
const KEEP = 7

const read = (kind: EtaKind): number[] => {
  try {
    const v = JSON.parse(store(`eta-${KEY[kind]}`) ?? "[]")
    return Array.isArray(v) ? v.filter((x) => typeof x === "number" && x > 0) : []
  } catch { return [] }
}

export function expectedSeconds(kind: EtaKind): number {
  const s = [...read(kind)].sort((a, b) => a - b)
  return s.length ? s[Math.floor(s.length / 2)] : FIRST_GUESS[kind]
}

export function recordSeconds(kind: EtaKind, seconds: number): void {
  if (seconds < 1) return                               // too fast to be a real call
  store(`eta-${KEY[kind]}`, JSON.stringify([...read(kind), Math.round(seconds * 10) / 10].slice(-KEEP)))
}
