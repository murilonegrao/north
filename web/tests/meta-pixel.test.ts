// @vitest-environment happy-dom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'
import { acceptAllConsent, CONSENT_STORAGE_KEY, consentState, refreshConsentState, rejectAllConsent, saveConsent } from '../src/analytics'
import ConsentBanner from '../src/components/ConsentBanner.vue'
import { installMetaPixel } from '../src/metaPixel'
import { router as appRouter } from '../src/router'
import { makeI18n } from './helpers'

const PIXEL = '1234567890'
const page = { template: '<div />' }
let calls: unknown[][]
let uninstall: () => void

function configure(id: string | null) {
  document.getElementById('north-meta-config')?.remove()
  if (!id) return
  const el = document.createElement('script')
  el.id = 'north-meta-config'
  el.type = 'application/json'
  el.textContent = JSON.stringify({ pixelId: id })
  document.head.appendChild(el)
}

/** The app's own routes (names and meta), with empty pages and no API. */
function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: appRouter.options.routes.map((r) =>
      r.meta?.admin
        ? { path: '/admin/:rest(.*)*', name: 'admin-any', component: page, meta: { admin: true } }
        : 'component' in r && r.component
          ? { path: r.path, name: r.name, component: page, meta: r.meta }
          : r,
    ) as never,
  })
}

const script = () => document.head.querySelector<HTMLScriptElement>('script[src*="connect.facebook.net"]')

/** Pretend fbevents.js arrived: from here on fbq calls go to `calls`. */
function scriptLoads() {
  const fbq = window.fbq!
  calls = fbq.queue as unknown[][]
  fbq.callMethod = (...args) => calls.push(args)
  script()!.onload!(new Event('load'))
}

async function open(path: string) {
  const router = makeRouter()
  uninstall = installMetaPixel(router)
  await router.push(path)
  return router
}

const tracked = () => calls.filter((c) => c[0] === 'track')

beforeEach(() => {
  // The script is never really requested.
  vi.spyOn(document.head, 'appendChild').mockImplementation(((el: Node) =>
    document.head.insertBefore(Object.assign(el, (el as HTMLScriptElement).src ? { type: 'text/blocked' } : {}), null)) as never)
  window.localStorage.clear()
  document.head.innerHTML = ''
  delete window.fbq
  delete window._fbq
  calls = []
  uninstall = () => {}
  refreshConsentState()
  configure(PIXEL)
})

afterEach(() => {
  uninstall()
  vi.restoreAllMocks()
})

describe('consent', () => {
  it('loads nothing before the visitor allows advertising', async () => {
    const router = await open('/en/')
    await router.push('/en/programs')
    expect(script()).toBeNull()
    saveConsent(true, false) // analytics only
    expect(script()).toBeNull()
    rejectAllConsent()
    expect(script()).toBeNull()
    expect(window.fbq).toBeUndefined()
  })

  it('loads after acceptance with only the id, automatic events off', async () => {
    await open('/en/')
    acceptAllConsent()
    expect(script()!.src).toBe('https://connect.facebook.net/en_US/fbevents.js')
    expect(window.fbq!.disablePushState).toBe(true)
    expect(window.fbq!.allowDuplicatePageViews).toBe(true)
    expect(window.fbq!.queue).toEqual([['set', 'autoConfig', false, PIXEL], ['init', PIXEL]])
    scriptLoads()
    expect(tracked()).toEqual([['track', 'PageView']])
  })

  it('loads at once for a visitor who accepted before', async () => {
    acceptAllConsent()
    await open('/en/')
    expect(script()).not.toBeNull()
  })

  it('does nothing without a pixel id', async () => {
    configure(null)
    await open('/en/')
    acceptAllConsent()
    expect(script()).toBeNull()
  })

  it('revokes, deletes the cookies and stops on refusal, then resumes on a new acceptance', async () => {
    const router = await open('/en/')
    acceptAllConsent()
    scriptLoads()
    document.cookie = '_fbp=fb.1.1.1; Path=/'
    document.cookie = '_fbc=fb.1.1.abc; Path=/'
    rejectAllConsent()
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
    expect(document.cookie).not.toMatch(/_fb[pc]=fb/)
    await router.push('/en/programs')
    expect(tracked()).toHaveLength(1)
    acceptAllConsent()
    expect(calls.slice(-2)).toEqual([['consent', 'grant'], ['track', 'PageView']])
  })

  it('follows a refusal made in another tab', async () => {
    await open('/en/')
    acceptAllConsent()
    scriptLoads()
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ version: 2, analytics: false, ads: false, updatedAt: '2026-12-09T00:00:00Z' }),
    )
    window.dispatchEvent(new StorageEvent('storage', { key: CONSENT_STORAGE_KEY }))
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
  })

  it.each([
    [1, true, true], // allowed advertising before the pixel: asked again
    [1, false, false], // refused: not asked again
    [2, true, false],
  ])('version %i with ads %s shows the banner: %s', async (version, ads, asked) => {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ version, analytics: true, ads, updatedAt: '2026-12-06T00:00:00Z' }),
    )
    refreshConsentState()
    expect(consentState.value === null).toBe(asked)
    const router = makeRouter()
    await router.push('/en/')
    const wrapper = mount(ConsentBanner, { global: { plugins: [makeI18n(), router] } })
    await flushPromises()
    expect(wrapper.find('[data-test="consent-banner"]').exists()).toBe(asked)
    wrapper.unmount()
  })
})

describe('routes', () => {
  it('sends one page view per public page', async () => {
    const router = await open('/en/')
    acceptAllConsent()
    scriptLoads()
    await router.push('/en/programs')
    await router.push('/en/programs/228778-110701')
    await router.push('/en/programs/228778-110701#sources')
    await router.push('/pt-br/privacy')
    expect(tracked()).toEqual(Array(4).fill(['track', 'PageView']))
  })

  it.each([
    '/admin',
    '/admin/login',
    '/admin/forgot',
    '/admin/reset#token=abc',
    '/admin/verify-email#token=abc',
    '/admin/users',
    '/en/programs?q=jane@example.com',
    '/en/programs?state=TX',
    '/en/?token=abc',
    '/en/?utm_source=jane@example.com',
    '/en/#access_token=abc',
  ])('never loads on %s', async (path) => {
    acceptAllConsent()
    await open(path)
    expect(script()).toBeNull()
  })

  it('allows campaign parameters', async () => {
    acceptAllConsent()
    await open('/en/?utm_source=meta&utm_medium=cpc&fbclid=IwAR0_x-1')
    expect(script()).not.toBeNull()
  })

  it('holds everything on a filtered catalog and resumes after it', async () => {
    const router = await open('/en/')
    acceptAllConsent()
    scriptLoads()
    await router.push('/en/programs?q=secret')
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
    expect(tracked()).toHaveLength(1)
    await router.push('/en/placement')
    expect(calls.slice(-2)).toEqual([['consent', 'grant'], ['track', 'PageView']])
  })

  it('sends nothing when the visitor leaves for a private address while the script loads', async () => {
    const router = await open('/en/')
    acceptAllConsent()
    await router.push('/en/programs?q=secret')
    scriptLoads()
    expect(tracked()).toEqual([])
  })

  it('reloads the document to enter the admin area once the pixel was requested', async () => {
    const router = await open('/en/')
    acceptAllConsent()
    scriptLoads()
    const assign = vi.spyOn(window.location, 'assign').mockImplementation(() => {})
    void router.push('/admin/reset#token=abc')
    await flushPromises()
    expect(assign).toHaveBeenCalledWith('/admin/reset#token=abc')
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
    expect(router.currentRoute.value.path).toBe('/en/')
    expect(tracked()).toHaveLength(1)
  })

  it('checks consent again when the page returns from the back/forward cache', async () => {
    await open('/en/')
    acceptAllConsent()
    scriptLoads()
    window.dispatchEvent(new Event('pagehide'))
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ version: 2, analytics: false, ads: false, updatedAt: '2026-12-09T00:00:00Z' }),
    )
    window.dispatchEvent(Object.assign(new Event('pageshow'), { persisted: true }))
    expect(calls.at(-1)).toEqual(['consent', 'revoke'])
    expect(tracked()).toHaveLength(1)
  })

  it('does not load when the previous page was a private address of ours', async () => {
    vi.spyOn(document, 'referrer', 'get').mockReturnValue(`${window.location.origin}/en/programs?q=secret`)
    acceptAllConsent()
    await open('/en/')
    expect(script()).toBeNull()
  })
})

describe('contact', () => {
  function click(href: string) {
    const a = document.createElement('a')
    a.href = href
    a.innerHTML = '<span>x</span>'
    a.addEventListener('click', (e) => e.preventDefault())
    document.body.appendChild(a)
    a.firstElementChild!.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))
    a.remove()
  }

  it('tracks mail and WhatsApp links, with the product name only', async () => {
    const router = await open('/en/privacy')
    click('mailto:a@example.com')
    expect(tracked()).toEqual([])
    acceptAllConsent()
    scriptLoads()
    click('mailto:a@example.com')
    click('https://wa.me/5500000000000')
    click('https://example.com/')
    const contact = ['track', 'Contact', { content_name: 'North' }]
    expect(tracked()).toEqual([['track', 'PageView'], contact, contact])

    await router.push('/en/programs?q=secret')
    click('mailto:a@example.com')
    expect(tracked()).toHaveLength(3)
  })
})
