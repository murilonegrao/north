/**
 * Meta Pixel: page views and contact clicks on public pages, only after the visitor allows
 * advertising cookies in the consent banner (docs/google-seo-setup.md, "Meta Pixel").
 *
 * The pixel reports the page address with every event, so this module decides by address: a route
 * outside PUBLIC_ROUTES, or one with a query or fragment we did not expect (the catalog search
 * text, a token), sends nothing. Entering one revokes Meta's consent before the address changes,
 * which also holds back anything the loaded script still had queued. The admin area is always a
 * fresh document, where the pixel does not exist.
 */
import { watch } from 'vue'
import type { LocationQuery, RouteLocationNormalized, Router } from 'vue-router'
import { CONSENT_STORAGE_KEY, consentState, readMetaPixelId, refreshConsentState } from './analytics'

interface Fbq {
  (...args: unknown[]): void
  callMethod?: (...args: unknown[]) => void
  queue: unknown[]
  push: unknown
  loaded: boolean
  version: string
  disablePushState: boolean
  allowDuplicatePageViews: boolean
}

declare global {
  interface Window {
    fbq?: Fbq
    _fbq?: Fbq
  }
}

const SCRIPT_SRC = 'https://connect.facebook.net/en_US/fbevents.js'

const PUBLIC_ROUTES = new Set([
  'home',
  'programs',
  'program',
  'english-courses',
  'english-course',
  'placement',
  'privacy',
  'terms',
  'cookies',
])
const CAMPAIGN_KEY = /^(utm_[a-z_]+|fbclid|gclid|gbraid|wbraid)$/
const ANCHOR = /^(#[a-z][a-z-]{0,30})?$/

function queryIsSafe(query: LocationQuery): boolean {
  return Object.entries(query).every(
    ([key, value]) => CAMPAIGN_KEY.test(key) && typeof value === 'string' && !value.includes('@'),
  )
}

/** True when the address of this route may be sent to Meta. */
export function isPixelRoute(to: Pick<RouteLocationNormalized, 'meta' | 'query' | 'hash'> & { name?: unknown }): boolean {
  return (
    !to.meta.admin &&
    typeof to.name === 'string' &&
    PUBLIC_ROUTES.has(to.name) &&
    queryIsSafe(to.query) &&
    ANCHOR.test(to.hash)
  )
}

/** The previous page is sent too, so one of ours must also be an address we may share. */
function referrerIsSafe(router: Router): boolean {
  if (!document.referrer) return true
  try {
    const url = new URL(document.referrer)
    if (url.origin !== window.location.origin) return true
    return isPixelRoute(router.resolve(url.pathname + url.search + url.hash))
  } catch {
    return false
  }
}

function deleteMetaCookies(): void {
  // The pixel writes to the widest domain the browser accepts, so try each parent domain.
  const labels = window.location.hostname.split('.')
  const domains = ['', ...labels.slice(0, -1).map((_, i) => `; Domain=.${labels.slice(i).join('.')}`)]
  for (const name of ['_fbp', '_fbc']) {
    for (const domain of domains) document.cookie = `${name}=; Max-Age=0; Path=/${domain}`
  }
}

function createFbq(): Fbq {
  const fbq = function (...args: unknown[]) {
    if (fbq.callMethod) fbq.callMethod(...args)
    else fbq.queue.push(args)
  } as Fbq
  fbq.queue = []
  fbq.push = fbq
  fbq.loaded = true
  fbq.version = '2.0'
  fbq.disablePushState = true // no automatic PageView on SPA navigation
  fbq.allowDuplicatePageViews = true // or fbevents.js drops every PageView after the first
  return fbq
}

/** Wire the pixel to the router and the consent choice. Does nothing without a pixel id. */
export function installMetaPixel(router: Router): () => void {
  const pixelId = readMetaPixelId()
  if (!pixelId) return () => {}

  let allowed = false // the current address may be sent
  let path = ''
  let trackedPath = '' // the page view already sent
  let requested = false // fbevents.js was added to the page
  let ready = false // fbevents.js has loaded
  let granted = false

  function load(): void {
    requested = true
    granted = true
    const fbq = createFbq()
    window.fbq = fbq
    window._fbq ??= fbq
    fbq('set', 'autoConfig', false, pixelId) // no automatic click or form events
    fbq('init', pixelId) // the id only: advanced matching stays off
    const script = document.createElement('script')
    script.async = true
    script.src = SCRIPT_SRC
    // Events wait for the script: queued ones would carry the address at load time.
    script.onload = () => {
      ready = true
      sync()
    }
    document.head.appendChild(script)
  }

  function sync(): void {
    if (consentState.value?.ads !== true || !allowed) {
      if (granted) window.fbq?.('consent', 'revoke')
      granted = false
      return
    }
    if (!requested) {
      if (referrerIsSafe(router)) load()
      return
    }
    if (!granted) window.fbq?.('consent', 'grant')
    granted = true
    if (ready && trackedPath !== path) {
      trackedPath = path
      window.fbq?.('track', 'PageView')
    }
  }

  function onClick(event: Event): void {
    if (!ready || !granted || !(event.target instanceof Element)) return
    if (event.target.closest('a[href^="mailto:"], a[href*="://wa.me/"]')) {
      window.fbq?.('track', 'Contact', { content_name: 'North' })
    }
  }

  function onStorage(event: StorageEvent): void {
    if (event.key === CONSENT_STORAGE_KEY || event.key === null) refreshConsentState() // another tab
  }

  // A page kept in the back/forward cache misses what happened meanwhile, and fbevents.js sends a
  // PageView when it comes back: leave it revoked, and check again before that (our listener is
  // older than theirs).
  function onPageHide(): void {
    if (granted) window.fbq?.('consent', 'revoke')
    granted = false
  }

  function onPageShow(event: PageTransitionEvent): void {
    if (!event.persisted) return
    refreshConsentState()
    sync()
  }

  const stops = [
    router.beforeEach((to) => {
      if (isPixelRoute(to)) return true
      allowed = false
      sync()
      if (to.meta.admin && requested) {
        window.location.assign(router.resolve(to).href)
        return new Promise<never>(() => {}) // the page is being replaced
      }
      return true
    }),
    router.afterEach((to, from, failure) => {
      const current = failure ? from : to
      allowed = isPixelRoute(current)
      if (!failure && to.path !== from.path) trackedPath = ''
      path = current.path
      sync()
    }),
    watch(
      consentState,
      (choice) => {
        sync()
        if (choice && !choice.ads) deleteMetaCookies()
      },
      { flush: 'sync' },
    ),
  ]
  // Capture: a component that stops the click must not hide it.
  document.addEventListener('click', onClick, true)
  window.addEventListener('storage', onStorage)
  window.addEventListener('pagehide', onPageHide)
  window.addEventListener('pageshow', onPageShow)
  return () => {
    for (const stop of stops) stop()
    document.removeEventListener('click', onClick, true)
    window.removeEventListener('storage', onStorage)
    window.removeEventListener('pagehide', onPageHide)
    window.removeEventListener('pageshow', onPageShow)
  }
}
