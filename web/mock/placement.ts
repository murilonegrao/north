// Mock placement API (record 0011) for `npm run dev:mock` and the tests: a fictitious bank,
// drawn whole, scored with the same rule as the server. The token is plain, not signed.
import { BANDS, overallLevel, skillBand, tally, type Band, type Level, type Skill } from '../src/placement/score.ts'
import type { MockResponse } from './handlers.ts'

interface MockItem { id: string; skill: Skill; band: Band; passage_id: string | null; prompt: string; options: string[]; answer: number; explanation: string }

const PASSAGES = Object.fromEntries(BANDS.map((band, i) => {
  const id = `re-p0${i + 1}`
  return [id, { id, title: `Mock text ${band}`, text: `First paragraph of the ${band} text.\nSecond paragraph.` }]
}))

function make(skill: Skill, band: Band, n: number, passage: string | null): MockItem {
  const prefix = { grammar: 'gr', vocabulary: 'vo', reading: 're', listening: 'li' }[skill]
  return {
    id: `${prefix}-${band.toLowerCase()}-0${n}`,
    skill,
    band,
    passage_id: passage,
    prompt: `Mock ${skill} question ${band} ${n} ___`,
    options: ['alpha', 'bravo', 'charlie', 'delta'],
    answer: n % 4,
    explanation: `Mock explanation ${band} ${n}.`,
  }
}

export const MOCK_BANK: MockItem[] = [
  ...BANDS.flatMap((b) => [1, 2].map((n) => make('grammar', b, n, null))),
  ...BANDS.flatMap((b) => [1, 2].map((n) => make('vocabulary', b, n, null))),
  ...BANDS.flatMap((b, i) => [1, 2].map((n) => make('reading', b, n, `re-p0${i + 1}`))),
]
const BY_ID = new Map(MOCK_BANK.map((i) => [i.id, i]))
const SKILLS: Skill[] = ['grammar', 'vocabulary', 'reading']

export function mockForm(): MockResponse {
  const token = btoa(JSON.stringify(MOCK_BANK.map((i) => i.id)))
  return {
    status: 200,
    body: {
      token,
      expires_in: 10800,
      bank_version: '1.0',
      form_id: 'mockform0001',
      count: MOCK_BANK.length,
      minutes: 12,
      sections: SKILLS.map((skill) => ({
        skill,
        items: MOCK_BANK.filter((i) => i.skill === skill).map(({ id, passage_id, prompt, options }) => ({ id, passage_id, prompt, options })),
      })),
      passages: PASSAGES,
    },
  }
}

export function mockScore(body: unknown): MockResponse {
  const { token, answers } = (body ?? {}) as { token?: string; answers?: (number | null)[] }
  let ids: string[]
  try {
    ids = JSON.parse(atob(token ?? '')) as string[]
  } catch {
    return { status: 410, body: { detail: 'this form has expired or is not valid; start a new one' } }
  }
  if (!Array.isArray(answers) || answers.length !== ids.length) return { status: 422, body: { detail: 'one answer per question' } }
  const items = ids.map((id) => BY_ID.get(id)!)
  const byId = Object.fromEntries(items.map((i, k) => [i.id, answers[k] ?? undefined]))
  const bands: Partial<Record<Skill, Level>> = {}
  for (const skill of SKILLS) bands[skill] = skillBand(tally(items.filter((i) => i.skill === skill), byId))
  return {
    status: 200,
    body: {
      bands,
      overall: overallLevel(Object.values(bands) as Level[]),
      bank_version: '1.0',
      form_id: 'mockform0001',
      item_ids: ids,
      missed: items.filter((i) => byId[i.id] !== i.answer).map((i) => ({
        id: i.id, skill: i.skill, passage_id: i.passage_id, prompt: i.prompt,
        right_option: i.options[i.answer], explanation: i.explanation, skipped: byId[i.id] === undefined,
      })),
    },
  }
}
