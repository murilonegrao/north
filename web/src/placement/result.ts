// Placement results kept in the browser only (BR-19, FR-35): a short history for the monthly
// retake, exportable as JSON, and the item ids seen lately, so the next form avoids them
// (record 0011). The server keeps none of this.
import { readStored, writeStored } from '../storage'
import type { Level, Skill } from './score'

export interface PlacementResult {
  taken_at: string
  bank_version: string
  bands: Partial<Record<Skill, Level>>
  overall: Level
  /** Since record 0011: which drawn form and items the result came from. */
  form_id?: string
  item_ids?: string[]
}

const KEY = 'north.placement.results'
const KEEP = 24

export function loadResults(): PlacementResult[] {
  try {
    const parsed: unknown = JSON.parse(readStored(KEY) ?? '[]')
    return Array.isArray(parsed) ? (parsed as PlacementResult[]) : []
  } catch {
    return []
  }
}

export function saveResult(result: PlacementResult): PlacementResult[] {
  const all = [...loadResults(), result].slice(-KEEP)
  writeStored(KEY, JSON.stringify(all))
  return all
}

const SEEN_KEY = 'north.placement.seen'
const SEEN_KEEP = 200

/** Item ids seen in recent attempts, newest last. */
export function loadSeen(): string[] {
  try {
    const parsed: unknown = JSON.parse(readStored(SEEN_KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === 'string') : []
  } catch {
    return []
  }
}

export function rememberSeen(ids: string[]): void {
  const fresh = new Set(ids)
  const all = [...loadSeen().filter((id) => !fresh.has(id)), ...ids].slice(-SEEN_KEEP)
  writeStored(SEEN_KEY, JSON.stringify(all))
}

/** Display names of the tests: proper names, not translated. */
export const TEST_NAMES: Record<string, string> = {
  ielts_academic: 'IELTS Academic',
  toefl_ibt: 'TOEFL iBT',
  cambridge: 'Cambridge English Scale',
  duolingo: 'Duolingo English Test',
  pte_academic: 'PTE Academic',
  languagecert: 'LanguageCert Academic',
  trinity_ise: 'Trinity ISE',
}
