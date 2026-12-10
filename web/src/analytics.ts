/**
 * Google Tag Manager, GA4, Google Ads, Consent Mode v2, and PII-free dataLayer helpers; also the
 * consent choice that gates the Meta Pixel (metaPixel.ts).
 *
 * Configuration is read from the runtime JSON block injected by FastAPI (#north-google-config),
 * falling back to Vite environment variables during standalone frontend development.
 * When no tracking ID is configured, every function is a safe no-op.
 */

import { ref } from 'vue'
import { readStored, writeStored } from './storage'

export type GoogleTrackingMode = 'gtm' | 'gtag' | 'none'

export interface GoogleConfig {
  mode: GoogleTrackingMode
  gtmId: string | null
  ga4Id: string | null
  adsId: string | null
  adsConversionLabel: string | null
}

export interface ConsentChoice {
  version: number
  analytics: boolean
  ads: boolean
  updatedAt: string
}

declare global {
  interface Window {
    dataLayer?: unknown[]
    gtag?: (...args: unknown[]) => void
    __northGoogleLoaded?: boolean
  }
}

export const CONSENT_STORAGE_KEY = 'north.consent'

// Version 2 added the Meta Pixel to the advertising category. Keep in sync with the bootstrap
// script in backend/north/api/seo.py.
const CONSENT_VERSION = 2

const GTM_ID_RE = /^GTM-[A-Z0-9]+$/
const GA4_ID_RE = /^G-[A-Z0-9]+$/
const ADS_ID_RE = /^AW-[A-Z0-9]+$/
const META_PIXEL_ID_RE = /^[0-9]{5,20}$/
const ADS_LABEL_RE = /^[A-Za-z0-9_-]{1,128}$/

// Keys that must never reach Google Analytics / Tag Manager (PII or free-text user input).
const FORBIDDEN_EVENT_KEYS = new Set([
  'email',
  'phone',
  'name',
  'full_name',
  'address',
  'q',
  'query',
  'search_term',
  'answers',
  'placement_result',
  'band',
])

function cleanId(raw: unknown, pattern: RegExp): string | null {
  if (typeof raw !== 'string') return null
  const trimmed = raw.trim()
  return pattern.test(trimmed) ? trimmed : null
}

/** Read runtime Google configuration (FastAPI-injected JSON first, then Vite env fallback). */
export function readGoogleConfig(): GoogleConfig {
  if (typeof document !== 'undefined') {
    const el = document.getElementById('north-google-config')
    if (el?.textContent) {
      try {
        const parsed = JSON.parse(el.textContent) as Record<string, unknown>
        const gtmId = cleanId(parsed.gtmId, GTM_ID_RE)
        const ga4Id = cleanId(parsed.ga4Id, GA4_ID_RE)
        const adsId = cleanId(parsed.adsId, ADS_ID_RE)
        const adsConversionLabel = cleanId(parsed.adsConversionLabel, ADS_LABEL_RE)
        const mode: GoogleTrackingMode = gtmId ? 'gtm' : ga4Id || adsId ? 'gtag' : 'none'
        return {
          mode,
          gtmId,
          ga4Id: mode === 'gtag' ? ga4Id : null,
          adsId,
          adsConversionLabel,
        }
      } catch {
        // Ignore malformed config and fall through.
      }
    }
  }

  const env = import.meta.env ?? {}
  const gtmId = cleanId(env.VITE_GTM_ID, GTM_ID_RE)
  const ga4Id = cleanId(env.VITE_GA4_MEASUREMENT_ID, GA4_ID_RE)
  const adsId = cleanId(env.VITE_GOOGLE_ADS_ID, ADS_ID_RE)
  const adsConversionLabel = cleanId(env.VITE_GOOGLE_ADS_CONVERSION_LABEL, ADS_LABEL_RE)
  const mode: GoogleTrackingMode = gtmId ? 'gtm' : ga4Id || adsId ? 'gtag' : 'none'
  return {
    mode,
    gtmId,
    ga4Id: mode === 'gtag' ? ga4Id : null,
    adsId,
    adsConversionLabel,
  }
}

/** The Meta Pixel id, present only in public pages served in production (api/seo.py). */
export function readMetaPixelId(): string | null {
  if (typeof document === 'undefined') return null
  const el = document.getElementById('north-meta-config')
  if (!el?.textContent) return null
  try {
    return cleanId((JSON.parse(el.textContent) as Record<string, unknown>).pixelId, META_PIXEL_ID_RE)
  } catch {
    return null
  }
}

function isGoogleEnabled(): boolean {
  return readGoogleConfig().mode !== 'none'
}

/** True when anything on this page depends on the visitor's consent. */
export function isTrackingEnabled(): boolean {
  return isGoogleEnabled() || readMetaPixelId() !== null
}

export function loadStoredConsent(): ConsentChoice | null {
  if (typeof window === 'undefined') return null
  const raw = readStored(CONSENT_STORAGE_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as Partial<ConsentChoice>
    if (
      parsed &&
      // Someone who allowed advertising before version 2 is asked again; a refusal still stands.
      (parsed.version === CONSENT_VERSION || (parsed.version === 1 && parsed.ads === false)) &&
      typeof parsed.analytics === 'boolean' &&
      typeof parsed.ads === 'boolean' &&
      typeof parsed.updatedAt === 'string'
    ) {
      return parsed as ConsentChoice
    }
  } catch {
    // Ignore corrupted storage entries.
  }
  return null
}

export const consentState = ref<ConsentChoice | null>(loadStoredConsent())
export const consentPreferencesOpen = ref(false)

export function refreshConsentState(): void {
  consentState.value = loadStoredConsent()
}

export function openConsentPreferences(): void {
  if (!isTrackingEnabled()) return
  consentPreferencesOpen.value = true
}

export function closeConsentPreferences(): void {
  consentPreferencesOpen.value = false
}

function consentPayload(analytics: boolean, ads: boolean) {
  return {
    analytics_storage: analytics ? 'granted' : 'denied',
    ad_storage: ads ? 'granted' : 'denied',
    ad_user_data: ads ? 'granted' : 'denied',
    ad_personalization: ads ? 'granted' : 'denied',
  } as const
}

/** Update Google Consent Mode v2 state in the browser. */
export function applyConsentUpdate(analytics: boolean, ads: boolean): void {
  if (typeof window === 'undefined' || !isGoogleEnabled()) return
  window.dataLayer = window.dataLayer || []
  if (typeof window.gtag !== 'function') {
    window.gtag = function gtag(...args: unknown[]) {
      window.dataLayer!.push(args)
    }
  }
  window.gtag('consent', 'update', consentPayload(analytics, ads))
}

export function saveConsent(analytics: boolean, ads: boolean): ConsentChoice {
  const choice: ConsentChoice = {
    version: CONSENT_VERSION,
    analytics,
    ads,
    updatedAt: new Date().toISOString(),
  }
  writeStored(CONSENT_STORAGE_KEY, JSON.stringify(choice))
  consentState.value = choice
  consentPreferencesOpen.value = false
  applyConsentUpdate(analytics, ads)
  return choice
}

export function acceptAllConsent(): ConsentChoice {
  return saveConsent(true, true)
}

export function rejectAllConsent(): ConsentChoice {
  return saveConsent(false, false)
}

/**
 * Initialize Consent Mode v2 and load GTM or gtag.js in standalone Vite dev mode.
 * When FastAPI already injected the bootstrap script in index.html, this is a no-op.
 */
export function initGoogleTracking(): void {
  if (typeof window === 'undefined' || typeof document === 'undefined') return
  refreshConsentState()
  if (window.location.pathname === '/admin' || window.location.pathname.startsWith('/admin/')) {
    return
  }
  const config = readGoogleConfig()
  if (config.mode === 'none' || window.__northGoogleLoaded) return

  window.__northGoogleLoaded = true
  window.dataLayer = window.dataLayer || []
  if (typeof window.gtag !== 'function') {
    window.gtag = function gtag() {
      // Push Arguments object to match standard gtag.js dataLayer contract.
      // eslint-disable-next-line prefer-rest-params
      window.dataLayer!.push(arguments)
    }
  }

  window.gtag('consent', 'default', {
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    analytics_storage: 'denied',
    wait_for_update: 500,
  })

  const stored = consentState.value
  if (stored) {
    window.gtag('consent', 'update', consentPayload(stored.analytics, stored.ads))
  }

  const script = document.createElement('script')
  script.async = true
  if (config.mode === 'gtm' && config.gtmId) {
    window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' })
    script.src = `https://www.googletagmanager.com/gtm.js?id=${encodeURIComponent(config.gtmId)}`
  } else {
    const primaryId = config.ga4Id ?? config.adsId
    if (!primaryId) return
    window.gtag('js', new Date())
    if (config.ga4Id) window.gtag('config', config.ga4Id)
    if (config.adsId) window.gtag('config', config.adsId)
    script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(primaryId)}`
  }
  document.head.appendChild(script)
}

type EventParamValue = string | number | boolean
export type EventParams = Record<string, EventParamValue | undefined>

function sanitizeParams(params: EventParams): Record<string, EventParamValue> {
  const clean: Record<string, EventParamValue> = {}
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || FORBIDDEN_EVENT_KEYS.has(key.toLowerCase())) continue
    clean[key] = value
  }
  return clean
}

/**
 * Push a structured, PII-free public event.
 * - In GTM mode, pushes an event object to window.dataLayer.
 * - In direct gtag mode, calls window.gtag('event', ...).
 * - When tracking is disabled, does nothing and leaves window untouched.
 */
export function pushEvent(name: string, params: EventParams = {}): void {
  if (typeof window === 'undefined') return
  const config = readGoogleConfig()
  if (config.mode === 'none') return

  const clean = sanitizeParams(params)
  if (config.mode === 'gtm') {
    window.dataLayer = window.dataLayer || []
    window.dataLayer.push({ event: name, ...clean })
    return
  }

  if (typeof window.gtag === 'function') {
    window.gtag('event', name, clean)
  } else {
    window.dataLayer = window.dataLayer || []
    window.dataLayer.push(['event', name, clean])
  }
}

export function trackCtaClick(params: {
  cta_id: string
  destination: string
  locale: string
}): void {
  pushEvent('cta_click', params)
}

export function trackOutboundClick(params: {
  link_type: string
  url: string
  program_id?: string
}): void {
  let domain = ''
  try {
    domain = new URL(params.url).hostname
  } catch {
    return
  }
  if (!domain) return
  pushEvent('outbound_click', {
    link_type: params.link_type,
    link_domain: domain,
    program_id: params.program_id,
  })
}

export function trackFilterApply(params: {
  catalog: 'programs' | 'english_courses'
  filter_keys: string[]
  active_count: number
  has_query?: boolean
  sort?: string
  order?: string
}): void {
  pushEvent('filter_apply', {
    catalog: params.catalog,
    filter_keys: params.filter_keys.join(','),
    active_count: params.active_count,
    has_query: params.has_query,
    sort: params.sort,
    order: params.order,
  })
}

export function trackProgramView(params: {
  program_id: string
  kind: string
  country: string
  state?: string
  cip_family?: string
  degree?: string
  status?: string
}): void {
  pushEvent('program_view', params)
}

export function trackLanguageSwitch(params: {
  from_locale: string
  to_locale: string
}): void {
  pushEvent('language_switch', params)
}

export function trackPageView(params: {
  page_path: string
  page_title: string
  page_language: string
}): void {
  pushEvent('page_view', params)
}

export function trackAdsConversion(params: { value?: number; currency?: string } = {}): void {
  if (typeof window === 'undefined') return
  const config = readGoogleConfig()
  if (!config.adsId || !config.adsConversionLabel) return
  if (config.mode === 'gtm') {
    pushEvent('ads_conversion', {
      ads_id: config.adsId,
      conversion_label: config.adsConversionLabel,
      value: params.value,
      currency: params.currency,
    })
    return
  }
  pushEvent('conversion', {
    send_to: `${config.adsId}/${config.adsConversionLabel}`,
    value: params.value,
    currency: params.currency,
  })
}
