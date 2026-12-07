/**
 * Client-side technical SEO synchronization for SPA navigations.
 * Keeps canonical, hreflang, robots, Open Graph, Twitter Cards, and JSON-LD in sync with the
 * active route and locale (matching the server-rendered head in backend/north/api/seo.py).
 */

import type { CourseDetail, ProgramDetail } from './api/types'
import { safeHttpUrl } from './format'
import { byCode, LOCALES, SOURCE_LOCALE } from './locales'

const OG_LOCALES: Record<string, string> = {
  en: 'en_US',
  es: 'es_ES',
  'pt-BR': 'pt_BR',
  'zh-Hans': 'zh_CN',
}

export interface PublicSeoOptions {
  path: string
  localeCode: string
  title: string
  description: string
  noindexFollow?: boolean
  includeWebApp?: boolean
  extraJsonLd?: Record<string, unknown>[]
}

function upsertMeta(attr: 'name' | 'property', key: string, content: string, marker: string): void {
  let el = document.head.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`)
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute(attr, key)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
  el.setAttribute(marker, '')
}

function setCanonical(href: string): void {
  let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]')
  if (!link) {
    link = document.createElement('link')
    link.rel = 'canonical'
    document.head.appendChild(link)
  }
  link.href = href
  link.dataset.seoCanonical = ''
}

function setRobotsTag(kind: 'admin' | 'noindex-follow' | 'none'): void {
  document.head
    .querySelectorAll('meta[name="robots"][data-admin], meta[name="robots"][data-seo-robots]')
    .forEach((el) => el.remove())
  if (kind === 'none') return
  const tag = document.createElement('meta')
  tag.name = 'robots'
  if (kind === 'admin') {
    tag.content = 'noindex, nofollow'
    tag.dataset.admin = ''
  } else {
    tag.content = 'noindex, follow'
    tag.dataset.seoRobots = ''
  }
  document.head.appendChild(tag)
}

function setHreflangLinks(origin: string, cleanPath: string): void {
  document.head.querySelectorAll('link[data-hreflang]').forEach((el) => el.remove())
  const rest = cleanPath.replace(/^\/[^/]+/, '') || '/'
  const add = (hreflang: string, prefix: string) => {
    const link = document.createElement('link')
    link.rel = 'alternate'
    link.hreflang = hreflang
    link.href = `${origin}/${prefix}${rest}`
    link.dataset.hreflang = ''
    document.head.appendChild(link)
  }
  for (const loc of LOCALES) add(loc.code, loc.prefix)
  add('x-default', SOURCE_LOCALE.prefix)
}

function setJsonLd(payload: Record<string, unknown>): void {
  let script = document.head.querySelector<HTMLScriptElement>(
    'script[type="application/ld+json"][data-seo-jsonld]',
  )
  if (!script) {
    script = document.createElement('script')
    script.type = 'application/ld+json'
    script.dataset.seoJsonld = ''
    document.head.appendChild(script)
  }
  script.textContent = JSON.stringify(payload)
}

function canonicalOrigin(): string {
  const origin = window.location.origin
  return origin && origin !== 'null' ? origin.replace(/\/$/, '') : 'https://north.harpia.info'
}

/** Build JSON-LD EducationalOccupationalProgram node strictly from verified/known values (BR-02). */
export function programJsonLd(program: ProgramDetail, canonicalUrl: string): Record<string, unknown> {
  const provider: Record<string, unknown> = {
    '@type': 'CollegeOrUniversity',
    name: program.institution.name,
  }
  const website = safeHttpUrl(program.institution.website)
  if (website) provider.url = website

  const node: Record<string, unknown> = {
    '@type': 'EducationalOccupationalProgram',
    name: program.title,
    url: canonicalUrl,
    provider,
    inLanguage: 'en',
  }
  if (program.degree) node.educationalCredentialAwarded = program.degree
  if (program.cip?.code) {
    node.identifier = {
      '@type': 'PropertyValue',
      propertyID: 'CIP',
      value: program.cip.code,
    }
  }
  const tuition = program.graduate_tuition_nonresident
  if (tuition.status !== 'unknown' && tuition.value && tuition.value.amount > 0) {
    node.offers = {
      '@type': 'Offer',
      price: tuition.value.amount,
      priceCurrency: tuition.value.currency,
    }
  }
  return node
}

/** Build JSON-LD Course node for an English course strictly from verified/known values (BR-02). */
export function courseJsonLd(course: CourseDetail, canonicalUrl: string): Record<string, unknown> {
  return {
    '@type': 'Course',
    name: course.title,
    url: canonicalUrl,
    provider: {
      '@type': 'EducationalOrganization',
      name: course.institution.name,
    },
    inLanguage: 'en',
  }
}

export function syncPublicSeo(options: PublicSeoOptions): void {
  const origin = canonicalOrigin()
  const locale = byCode(options.localeCode) ?? SOURCE_LOCALE
  const cleanPath = options.path.startsWith('/') ? options.path : `/${options.path}`
  const canonicalUrl = `${origin}${cleanPath}`
  const ogImageUrl = `${origin}/og-north.png`

  document.title = options.title
  upsertMeta('name', 'description', options.description, 'data-seo-desc')
  setCanonical(canonicalUrl)
  setHreflangLinks(origin, cleanPath)
  setRobotsTag(options.noindexFollow ? 'noindex-follow' : 'none')

  // Open Graph
  upsertMeta('property', 'og:type', 'website', 'data-seo-og')
  upsertMeta('property', 'og:site_name', 'North', 'data-seo-og')
  upsertMeta('property', 'og:title', options.title, 'data-seo-og')
  upsertMeta('property', 'og:description', options.description, 'data-seo-og')
  upsertMeta('property', 'og:url', canonicalUrl, 'data-seo-og')
  upsertMeta('property', 'og:locale', OG_LOCALES[locale.code] ?? 'en_US', 'data-seo-og')
  document.head.querySelectorAll('meta[property="og:locale:alternate"]').forEach((el) => el.remove())
  for (const loc of LOCALES) {
    if (loc.code === locale.code) continue
    const alt = document.createElement('meta')
    alt.setAttribute('property', 'og:locale:alternate')
    alt.setAttribute('content', OG_LOCALES[loc.code] ?? 'en_US')
    alt.setAttribute('data-seo-og', '')
    document.head.appendChild(alt)
  }
  upsertMeta('property', 'og:image', ogImageUrl, 'data-seo-og')
  upsertMeta('property', 'og:image:width', '1200', 'data-seo-og')
  upsertMeta('property', 'og:image:height', '630', 'data-seo-og')
  upsertMeta('property', 'og:image:alt', options.title, 'data-seo-og')

  // Twitter Cards
  upsertMeta('name', 'twitter:card', 'summary_large_image', 'data-seo-twitter')
  upsertMeta('name', 'twitter:title', options.title, 'data-seo-twitter')
  upsertMeta('name', 'twitter:description', options.description, 'data-seo-twitter')
  upsertMeta('name', 'twitter:image', ogImageUrl, 'data-seo-twitter')

  // Schema.org JSON-LD graph
  const orgId = `${origin}/#organization`
  const websiteId = `${origin}/#website`
  const graph: Record<string, unknown>[] = [
    {
      '@type': 'Organization',
      '@id': orgId,
      name: 'North',
      url: `${origin}/`,
      logo: `${origin}/sigil-north.svg`,
      parentOrganization: {
        '@type': 'Organization',
        name: 'Harpia',
      },
    },
    {
      '@type': 'WebSite',
      '@id': websiteId,
      name: 'North',
      url: `${origin}/`,
      inLanguage: LOCALES.map((l) => l.code),
      publisher: { '@id': orgId },
      potentialAction: {
        '@type': 'SearchAction',
        target: `${origin}/${locale.prefix}/programs?q={search_term_string}`,
        'query-input': 'required name=search_term_string',
      },
    },
  ]

  if (options.includeWebApp) {
    graph.push({
      '@type': 'WebApplication',
      '@id': `${origin}/#app`,
      name: 'North',
      url: `${origin}/${locale.prefix}/`,
      description: options.description,
      applicationCategory: 'EducationalApplication',
      operatingSystem: 'Any',
      isAccessibleForFree: true,
      inLanguage: locale.code,
      provider: { '@id': orgId },
    })
  }

  if (options.extraJsonLd?.length) {
    graph.push(...options.extraJsonLd)
  }

  setJsonLd({ '@context': 'https://schema.org', '@graph': graph })
}

export function clearPublicSeoForAdmin(adminTitle: string): void {
  document.title = adminTitle
  setRobotsTag('admin')
  document.head
    .querySelectorAll(
      'link[data-hreflang], link[data-seo-canonical], meta[data-seo-og], meta[data-seo-twitter], script[data-seo-jsonld]',
    )
    .forEach((el) => el.remove())
}
