// @vitest-environment happy-dom
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import App from '../src/App.vue'
import { OPERATOR } from '../src/legal'
import CookiesView from '../src/views/CookiesView.vue'
import PrivacyView from '../src/views/PrivacyView.vue'
import TermsView from '../src/views/TermsView.vue'
import { makeI18n } from './helpers'

function makeLegalRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/:lang/', component: { template: '<div />' } },
      { path: '/:lang/privacy', component: PrivacyView },
      { path: '/:lang/terms', component: TermsView },
      { path: '/:lang/cookies', component: CookiesView },
    ],
  })
}

async function mountAt(path: string) {
  const router = makeLegalRouter()
  await router.push(path)
  await router.isReady()
  const wrapper = mount(App, { global: { plugins: [makeI18n(), router] } })
  await flushPromises()
  return wrapper
}

describe('legal pages', () => {
  it('links privacy and terms from the footer of every public page', async () => {
    const wrapper = await mountAt('/en/')
    const links = wrapper.get('.site-footer').findAll('a').map((a) => [a.text(), a.attributes('href')])
    expect(links).toEqual([
      ['Report a problem or suggestion', '/en/feedback?from=/en/'],
      ['Privacy', '/en/privacy'],
      ['Terms of use', '/en/terms'],
      ['Cookies', '/en/cookies'],
    ])
  })

  it('shows the privacy policy in Portuguese, with the operator and its CNPJ', async () => {
    const wrapper = await mountAt('/en/privacy')
    expect(wrapper.get('h1').text()).toBe('Privacy policy')
    expect(wrapper.get('.language-note').text()).toContain('Brazilian Portuguese')
    const body = wrapper.get('.legal-body')
    expect(body.attributes('lang')).toBe('pt-BR')
    expect(body.text()).toContain(`CNPJ ${OPERATOR.cnpj}`)
    expect(body.text()).toContain('não usa cookies')
    expect(body.text()).toContain('Consent Mode v2')
    expect(body.text()).toContain('Pixel da Meta')
    // Every entry of the table of contents points to a heading on the page.
    for (const a of wrapper.get('.contents').findAll('a')) {
      expect(body.find(a.attributes('href')!).exists()).toBe(true)
    }
    expect(body.find(`a[href="/en/terms"]`).exists()).toBe(true)
    expect(body.find(`a[href="/en/cookies"]`).exists()).toBe(true)
  })

  it('shows the terms of use, linked back to the privacy policy', async () => {
    const wrapper = await mountAt('/en/terms')
    expect(wrapper.get('h1').text()).toBe('Terms of use')
    const body = wrapper.get('.legal-body')
    expect(body.text()).toContain(OPERATOR.name)
    expect(body.text()).toContain('não é assessoria imigratória')
    for (const a of wrapper.get('.contents').findAll('a')) {
      expect(body.find(a.attributes('href')!).exists()).toBe(true)
    }
    expect(body.find(`a[href="/en/privacy"]`).exists()).toBe(true)
  })

  it('lists every browser storage key in the cookie policy, and every cookie', async () => {
    const wrapper = await mountAt('/en/cookies')
    expect(wrapper.get('h1').text()).toBe('Cookie policy')
    const body = wrapper.get('.legal-body')
    expect(body.text()).toContain(`CNPJ ${OPERATOR.cnpj}`)
    // Keep in step with theme.ts, i18n.ts, placement/result.ts, analytics.ts, admin/guard.ts and api/admin/deps.py.
    for (const key of ['north.locale', 'north.theme', 'north.placement.results', 'north.consent', 'north.admin.locale', '__Host-north_admin', '_fbp', '_fbc']) {
      expect(body.text()).toContain(key)
    }
    expect(body.text()).toContain('Consent Mode v2')
    expect(body.text()).toContain('Pixel da Meta')
    for (const a of wrapper.get('.contents').findAll('a')) {
      expect(body.find(a.attributes('href')!).exists()).toBe(true)
    }
    expect(body.find(`a[href="/en/privacy"]`).exists()).toBe(true)
  })
})
