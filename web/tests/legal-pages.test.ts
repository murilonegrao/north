// @vitest-environment happy-dom
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import App from '../src/App.vue'
import { OPERATOR } from '../src/legal'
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
      ['Privacy', '/en/privacy'],
      ['Terms of use', '/en/terms'],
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
    // Every entry of the table of contents points to a heading on the page.
    for (const a of wrapper.get('.contents').findAll('a')) {
      expect(body.find(a.attributes('href')!).exists()).toBe(true)
    }
    expect(body.find(`a[href="/en/terms"]`).exists()).toBe(true)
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
})
