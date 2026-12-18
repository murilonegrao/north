// @vitest-environment happy-dom
// Report a problem or suggestion (record 0012): footer link, the form, the honeypot, the
// "received" state, and the team's address never in the page.
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import App from '../src/App.vue'
import FeedbackView from '../src/views/FeedbackView.vue'
import { makeI18n } from './helpers'

function makeFeedbackRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/:lang/', component: { template: '<div />' } },
      { path: '/:lang/programs', name: 'programs', component: { template: '<div />' } },
      { path: '/:lang/privacy', component: { template: '<div />' } },
      { path: '/:lang/feedback', name: 'feedback', component: FeedbackView },
    ],
  })
}

type Call = { url: string; init?: RequestInit }

function stubApi(postStatus = 202, postBody: unknown = { ok: true }) {
  const calls: Call[] = []
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    calls.push({ url, init })
    if (url === '/api/feedback/token') {
      return new Response(JSON.stringify({ token: '1.n.sig', max_image_bytes: 5242880 }), { status: 200 })
    }
    if (url === '/api/feedback') return new Response(JSON.stringify(postBody), { status: postStatus })
    throw new TypeError('unexpected request')
  }))
  return calls
}

async function mountAt(path: string) {
  const router = makeFeedbackRouter()
  await router.push(path)
  await router.isReady()
  const wrapper = mount(App, { global: { plugins: [makeI18n(), router] }, attachTo: document.body })
  await flushPromises()
  return { wrapper, router }
}

afterEach(() => {
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
})

describe('feedback', () => {
  it('links the form from the footer with the current page', async () => {
    stubApi()
    const { wrapper } = await mountAt('/en/programs?state=TX')
    const link = wrapper.get('[data-test="feedback-link"]')
    expect(link.text()).toBe('Report a problem or suggestion')
    expect(link.attributes('href')).toBe('/en/feedback?from=/en/programs?state=TX')
  })

  it('sends the report with the token, the page and the honeypot, then says thanks', async () => {
    const calls = stubApi()
    const { wrapper } = await mountAt('/en/feedback?from=/en/programs')
    await wrapper.get('input[value="suggestion"]').setValue(true)
    await wrapper.get('#fb-message').setValue('Add Canada, please.')
    await wrapper.get('#fb-email').setValue('reader@example.org')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    const post = calls.find((c) => c.url === '/api/feedback')!
    expect(post.init?.method).toBe('POST')
    expect((post.init?.headers as Record<string, string>)['X-CSRF-Token']).toBe('1.n.sig')
    expect(JSON.parse(String(post.init?.body))).toEqual({
      kind: 'suggestion', message: 'Add Canada, please.', email: 'reader@example.org',
      page: '/en/programs', locale: 'en', website: '', screenshot: null,
    })
    expect(wrapper.get('[data-test="received"]').text()).toBe('Received, thank you')
    expect(wrapper.get('a.back').attributes('href')).toBe('/en/programs')
  })

  it('asks for what happened before sending', async () => {
    const calls = stubApi()
    const { wrapper } = await mountAt('/en/feedback')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(calls.some((c) => c.url === '/api/feedback')).toBe(false)
    expect(wrapper.get('[role="alert"]').text()).toBe('Describe what happened.')
  })

  it('hides the honeypot from people and says when the hourly limit is reached', async () => {
    stubApi(429, { detail: 'too_many' })
    const { wrapper } = await mountAt('/en/feedback')
    const trap = wrapper.get('.trap')
    expect(trap.attributes('aria-hidden')).toBe('true')
    expect(trap.get('input').attributes('tabindex')).toBe('-1')
    await wrapper.get('#fb-message').setValue('Broken link')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.text()).toContain('Too many reports from here in the last hour')
  })

  it('never puts the team address in the page', async () => {
    stubApi()
    const { wrapper } = await mountAt('/pt-br/feedback')
    const html = wrapper.html()
    expect(html).not.toMatch(/contato@|harpia\.info/)
    expect(html).not.toContain('mailto:')
  })

  it('gives every control a touch target of at least 44px', async () => {
    const css = await import('../src/views/FeedbackView.vue?raw').then((m) => m.default as string)
    for (const selector of ['.choice', 'button.primary', '.back']) {
      const block = css.slice(css.indexOf(`${selector} {`))
      expect(block.slice(0, block.indexOf('}'))).toContain('min-block-size: 44px')
    }
    const app = await import('../src/App.vue?raw').then((m) => m.default as string)
    const footer = app.slice(app.indexOf('.footer-report {'))
    expect(footer.slice(0, footer.indexOf('}'))).toContain('min-block-size: 44px')
  })
})
