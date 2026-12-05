// Placement API (record 0011): a new form per attempt, scored on the server. The form carries
// no answers; nothing about the person is stored server-side (BR-19).
import { API_BASE, ApiError } from '../api/client'
import type { Level, Skill } from './score'

export interface FormItem {
  id: string
  passage_id: string | null
  prompt: string
  options: string[]
}

export interface FormPassage {
  id: string
  title: string
  text: string
}

export interface PlacementForm {
  token: string
  expires_in: number
  bank_version: string
  form_id: string
  count: number
  minutes: number
  sections: { skill: Skill; items: FormItem[] }[]
  passages: Record<string, FormPassage>
}

export interface MissedItem {
  id: string
  skill: Skill
  passage_id: string | null
  prompt: string
  right_option: string
  explanation: string
  skipped: boolean
}

export interface ScoreResult {
  bands: Partial<Record<Skill, Level>>
  overall: Level
  bank_version: string
  form_id: string
  item_ids: string[]
  missed: MissedItem[]
}

async function send<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers: { Accept: 'application/json', ...(init.headers ?? {}) } })
  } catch {
    throw new ApiError(0, 'network error')
  }
  if (!response.ok) throw new ApiError(response.status, `HTTP ${response.status}`)
  try {
    return (await response.json()) as T
  } catch {
    throw new ApiError(0, 'invalid response')
  }
}

/** A new form; `avoid` lists item ids seen lately, drawn again only when a band runs short. */
export function fetchForm(avoid: string[]): Promise<PlacementForm> {
  const qs = avoid.length ? `?avoid=${encodeURIComponent(avoid.join(','))}` : ''
  return send<PlacementForm>(`/placement/form${qs}`)
}

/** One answer per question in form order: the option index, or null when skipped. */
export function scoreForm(token: string, answers: (number | null)[]): Promise<ScoreResult> {
  return send<ScoreResult>('/placement/score', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token, answers }),
  })
}
