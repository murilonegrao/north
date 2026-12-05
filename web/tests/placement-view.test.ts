// @vitest-environment happy-dom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MOCK_BANK } from '../mock/placement'
import { loadResults, loadSeen } from '../src/placement/result'
import PlacementView from '../src/views/PlacementView.vue'
import { makeI18n, stubFetchDown, stubFetchWithMock } from './helpers'

const answerOf = new Map(MOCK_BANK.map((i) => [i.prompt, i.answer]))

async function mounted() {
  const wrapper = mount(PlacementView, { global: { plugins: [makeI18n()] } })
  await flushPromises()
  return wrapper
}

async function answerAll(wrapper: Awaited<ReturnType<typeof mounted>>, pick: (answer: number) => number) {
  for (let n = 0; n < MOCK_BANK.length; n++) {
    const answer = answerOf.get(wrapper.get('#question').text())!
    await wrapper.findAll('input[type="radio"]')[pick(answer)]!.setValue()
    await wrapper.get('button.primary').trigger('click')
  }
  await flushPromises()
}

async function run(pick: (answer: number) => number) {
  const wrapper = await mounted()
  await wrapper.get('button.primary').trigger('click')
  await answerAll(wrapper, pick)
  return wrapper
}

describe('PlacementView (FR-28, FR-29, BR-19, record 0011)', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  })
  afterEach(() => vi.unstubAllGlobals())

  it('shows the question count and minutes of the drawn form, and says the questions change', async () => {
    stubFetchWithMock()
    const text = (await mounted()).text()
    expect(text).toContain(`${MOCK_BANK.length} questions, about 12 minutes`)
    expect(text).toContain('The questions change on each attempt.')
    expect(text).toContain('only to be scored')
  })

  it('a perfect run is scored by the API: C1, the estimate label and official ranges', async () => {
    const fetchMock = stubFetchWithMock()
    const wrapper = await run((answer) => answer)
    const score = fetchMock.mock.calls.find((c) => String(c[0]) === '/api/placement/score')!
    expect(JSON.parse(String(score[1]!.body)).answers).toHaveLength(MOCK_BANK.length)
    const text = wrapper.text()
    expect(text).toContain('Estimated level: C1')
    expect(text).toContain('Estimate, not an official score')
    expect(text).toContain('Grammar, vocabulary and reading. Listening')
    expect(text).toContain('IELTS Academic')
    expect(wrapper.findAll('a[href^="https://"]').length).toBeGreaterThan(5)
  })

  it('shows the reading text above each reading question', async () => {
    stubFetchWithMock()
    const wrapper = await mounted()
    await wrapper.get('button.primary').trigger('click')
    const firstReading = MOCK_BANK.findIndex((i) => i.skill === 'reading')
    for (let n = 0; n < firstReading; n++) {
      expect(wrapper.find('.passage').exists()).toBe(false)
      await wrapper.get('button.primary').trigger('click')
    }
    expect(wrapper.get('.passage h2').text()).toBe('Mock text A2')
    expect(wrapper.findAll('.passage p').length).toBe(2)
    expect(wrapper.get('#question').text()).toBe(MOCK_BANK[firstReading]!.prompt)
  })

  it('keeps the result and the items seen in the browser, and avoids them on a retake', async () => {
    const fetchMock = stubFetchWithMock()
    await run((answer) => answer)
    expect(loadResults()).toHaveLength(1)
    expect(loadResults()[0]).toMatchObject({ overall: 'C1', form_id: 'mockform0001', bands: { grammar: 'C1', vocabulary: 'C1', reading: 'C1' } })
    expect(loadSeen()).toHaveLength(MOCK_BANK.length)
    const second = await run((answer) => (answer + 1) % 4)
    const formCalls = fetchMock.mock.calls.map((c) => String(c[0])).filter((u) => u.startsWith('/api/placement/form'))
    expect(formCalls.at(-1)).toContain('avoid=')
    expect(second.text()).toContain('below A2')
    expect(second.text()).toContain('down from C1')
    expect(second.text()).toContain(`Review the ${MOCK_BANK.length} questions you missed`)
    expect(second.text()).toContain('Mock explanation')
  })

  it('says so, with a retry, when the API is down', async () => {
    stubFetchDown()
    const wrapper = await mounted()
    expect(wrapper.get('[role="alert"]').text()).toContain('could not be loaded')
    stubFetchWithMock()
    await wrapper.get('button.primary').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('The questions change on each attempt.')
  })

  it('keeps the answers and offers a retry when scoring fails', async () => {
    stubFetchWithMock()
    const wrapper = await mounted()
    await wrapper.get('button.primary').trigger('click')
    stubFetchDown()
    await answerAll(wrapper, (a) => a)
    expect(wrapper.get('[role="alert"]').text()).toContain('could not be scored')
    stubFetchWithMock()
    await wrapper.get('button.primary').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Estimated level: C1')
  })
})
