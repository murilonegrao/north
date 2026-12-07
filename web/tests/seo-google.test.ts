// @vitest-environment happy-dom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { FIXTURE_DETAILS } from '../mock/fixtures'
import {
  CONSENT_STORAGE_KEY,
  consentPreferencesOpen,
  isTrackingEnabled,
  pushEvent,
  refreshConsentState,
  trackCtaClick,
  trackFilterApply,
  trackLanguageSwitch,
  trackOutboundClick,
  trackProgramView,
} from '../src/analytics'
import App from '../src/App.vue'
import ConsentBanner from '../src/components/ConsentBanner.vue'
import { clearPublicSeoForAdmin, programJsonLd, syncPublicSeo } from '../src/seo'
import { makeI18n } from './helpers'

function setGoogleConfig(config: Record<string, unknown> | null) {
  document.getElementById('north-google-config')?.remove()
  if (!config) return
  const script = document.createElement('script')
  script.id = 'north-google-config'
  script.type = 'application/json'
  script.textContent = JSON.stringify(config)
  document.head.appendChild(script)
}

function makeSimpleRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/:lang/', component: { template: '<div>home</div>' } },
      { path: '/:lang/cookies', component: { template: '<div>cookies</div>' } },
      { path: '/:lang/privacy', component: { template: '<div>privacy</div>' } },
      { path: '/:lang/terms', component: { template: '<div>terms</div>' } },
    ],
  })
}

beforeEach(() => {
  window.localStorage.clear()
  setGoogleConfig(null)
  delete window.dataLayer
  delete window.gtag
  delete window.__northGoogleLoaded
  consentPreferencesOpen.value = false
  refreshConsentState()
  document.head.innerHTML = '<title>North</title><meta name="description" content="" />'
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('Google tracking disabled by default', () => {
  it('leaves window clean and hides consent banner and footer preferences button', async () => {
    expect(isTrackingEnabled()).toBe(false)
    const router = makeSimpleRouter()
    await router.push('/en/')
    await router.isReady()
    const wrapper = mount(App, { global: { plugins: [makeI18n(), router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="consent-manage"]').exists()).toBe(false)

    trackCtaClick({ cta_id: 'home_step_degree', destination: '/en/programs', locale: 'en' })
    expect(window.dataLayer).toBeUndefined()
  })
})

describe('Consent Mode v2 and ConsentBanner', () => {
  it('shows banner when tracking is enabled, updates consent on accept/reject/custom, and reopens from footer', async () => {
    setGoogleConfig({ mode: 'gtm', gtmId: 'GTM-TEST123', ga4Id: null, adsId: null, adsConversionLabel: null })
    const gtagMock = vi.fn()
    window.gtag = gtagMock
    window.dataLayer = []

    const router = makeSimpleRouter()
    await router.push('/en/')
    await router.isReady()
    const wrapper = mount(App, { global: { plugins: [makeI18n(), router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="consent-manage"]').exists()).toBe(true)

    // Reject all
    await wrapper.get('[data-test="consent-reject"]').trigger('click')
    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(false)
    expect(JSON.parse(window.localStorage.getItem(CONSENT_STORAGE_KEY)!)).toMatchObject({
      version: 1,
      analytics: false,
      ads: false,
    })
    expect(gtagMock).toHaveBeenLastCalledWith('consent', 'update', {
      analytics_storage: 'denied',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
    })

    // Reopen from footer and choose Analytics only
    await wrapper.get('[data-test="consent-manage"]').trigger('click')
    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="consent-options"]').exists()).toBe(true)
    await wrapper.get('[data-test="consent-analytics"]').setValue(true)
    await wrapper.get('[data-test="consent-save"]').trigger('click')
    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(false)
    expect(gtagMock).toHaveBeenLastCalledWith('consent', 'update', {
      analytics_storage: 'granted',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
    })

    // Accept all via reopened panel
    await wrapper.get('[data-test="consent-manage"]').trigger('click')
    await wrapper.get('[data-test="consent-accept"]').trigger('click')
    expect(gtagMock).toHaveBeenLastCalledWith('consent', 'update', {
      analytics_storage: 'granted',
      ad_storage: 'granted',
      ad_user_data: 'granted',
      ad_personalization: 'granted',
    })
  })

  it('does not show banner when a stored consent choice already exists', async () => {
    setGoogleConfig({ mode: 'gtag', gtmId: null, ga4Id: 'G-TEST123', adsId: null, adsConversionLabel: null })
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ version: 1, analytics: true, ads: false, updatedAt: '2026-12-06T00:00:00Z' }),
    )
    refreshConsentState()

    const router = makeSimpleRouter()
    await router.push('/en/')
    await router.isReady()
    const wrapper = mount(ConsentBanner, { global: { plugins: [makeI18n(), router] } })
    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(false)
  })
})

describe('dataLayer public events (zero PII, no duplicates)', () => {
  it('pushes structured events to dataLayer in GTM mode and strips forbidden PII keys', () => {
    setGoogleConfig({ mode: 'gtm', gtmId: 'GTM-TEST123', ga4Id: null, adsId: null, adsConversionLabel: null })
    window.dataLayer = []

    trackCtaClick({ cta_id: 'home_step_degree', destination: '/en/programs', locale: 'en' })
    trackOutboundClick({ link_type: 'official_source', url: 'https://nces.ed.gov/ipeds?token=secret', program_id: '228778-110701' })
    trackFilterApply({ catalog: 'programs', filter_keys: ['cip', 'stem'], active_count: 2, has_query: true, sort: 'tuition', order: 'asc' })
    trackProgramView({ program_id: '228778-110701', kind: 'degree', country: 'US', state: 'TX', cip_family: '11', degree: 'MS' })
    trackLanguageSwitch({ from_locale: 'en', to_locale: 'pt-BR' })
    pushEvent('custom_check', { email: 'user@example.com', q: 'private search', catalog: 'programs' })

    expect(window.dataLayer).toEqual([
      { event: 'cta_click', cta_id: 'home_step_degree', destination: '/en/programs', locale: 'en' },
      { event: 'outbound_click', link_type: 'official_source', link_domain: 'nces.ed.gov', program_id: '228778-110701' },
      { event: 'filter_apply', catalog: 'programs', filter_keys: 'cip,stem', active_count: 2, has_query: true, sort: 'tuition', order: 'asc' },
      { event: 'program_view', program_id: '228778-110701', kind: 'degree', country: 'US', state: 'TX', cip_family: '11', degree: 'MS' },
      { event: 'language_switch', from_locale: 'en', to_locale: 'pt-BR' },
      { event: 'custom_check', catalog: 'programs' },
    ])
  })

  it('uses gtag directly in gtag mode without pushing duplicate plain objects', () => {
    setGoogleConfig({ mode: 'gtag', gtmId: null, ga4Id: 'G-TEST123', adsId: null, adsConversionLabel: null })
    const gtagMock = vi.fn()
    window.gtag = gtagMock
    window.dataLayer = []

    trackLanguageSwitch({ from_locale: 'en', to_locale: 'es' })
    expect(gtagMock).toHaveBeenCalledTimes(1)
    expect(gtagMock).toHaveBeenCalledWith('event', 'language_switch', { from_locale: 'en', to_locale: 'es' })
    expect(window.dataLayer).toEqual([])
  })
})

describe('client-side SEO synchronization', () => {
  it('syncs canonical, hreflang, OG, Twitter, robots, and JSON-LD', () => {
    syncPublicSeo({
      path: '/pt-br/programs',
      localeCode: 'pt-BR',
      title: 'Programas · North',
      description: 'Mestrados nos EUA.',
      noindexFollow: true,
      includeWebApp: true,
    })

    expect(document.title).toBe('Programas · North')
    expect(document.head.querySelector('link[rel="canonical"]')?.getAttribute('href')).toMatch(/\/pt-br\/programs$/)
    expect(document.head.querySelector('meta[name="robots"]')?.getAttribute('content')).toBe('noindex, follow')
    expect(document.head.querySelector('meta[property="og:image"]')?.getAttribute('content')).toMatch(/\/og-north\.png$/)
    expect(document.head.querySelector('meta[property="og:locale"]')?.getAttribute('content')).toBe('pt_BR')
    expect(document.head.querySelector('meta[name="twitter:card"]')?.getAttribute('content')).toBe('summary_large_image')

    const alternates = [...document.head.querySelectorAll('link[data-hreflang]')].map((el) => el.getAttribute('hreflang'))
    expect(alternates).toEqual(['en', 'es', 'pt-BR', 'zh-Hans', 'x-default'])

    const ld = JSON.parse(document.head.querySelector('script[data-seo-jsonld]')!.textContent!)
    expect(ld['@context']).toBe('https://schema.org')
    expect(ld['@graph'].map((n: { '@type': string }) => n['@type'])).toEqual([
      'Organization',
      'WebSite',
      'WebApplication',
    ])

    // Removing query removes noindex.
    syncPublicSeo({
      path: '/pt-br/programs',
      localeCode: 'pt-BR',
      title: 'Programas · North',
      description: 'Mestrados nos EUA.',
      noindexFollow: false,
    })
    expect(document.head.querySelector('meta[name="robots"]')).toBeNull()

    // Admin clears public SEO tags and sets noindex, nofollow.
    clearPublicSeoForAdmin('Overview · North admin')
    expect(document.head.querySelector('meta[name="robots"]')?.getAttribute('content')).toBe('noindex, nofollow')
    expect(document.head.querySelector('link[rel="canonical"]')).toBeNull()
    expect(document.head.querySelector('script[data-seo-jsonld]')).toBeNull()
  })

  it('builds program JSON-LD without fabricating unknown tuition (BR-02)', () => {
    const sample = structuredClone(Object.values(FIXTURE_DETAILS)[0]!)
    sample.graduate_tuition_nonresident = {
      value: { amount: 28500, currency: 'USD' },
      status: 'confirmed_official',
      note_code: 'institution_wide_average',
    }
    const known = programJsonLd(sample, 'https://north.harpia.info/en/programs/100001-110701')
    expect(known['@type']).toBe('EducationalOccupationalProgram')
    expect(known.offers).toEqual({ '@type': 'Offer', price: 28500, priceCurrency: 'USD' })

    sample.graduate_tuition_nonresident = { value: null, status: 'unknown', note_code: null }
    const unknown = programJsonLd(sample, 'https://north.harpia.info/en/programs/100001-110701')
    expect(unknown.offers).toBeUndefined()
  })
})
