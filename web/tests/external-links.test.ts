// @vitest-environment happy-dom
// Every link to another host opens in a new tab with target="_blank" rel="noopener noreferrer",
// so the visitor never leaves North. mailto:, tel:, anchors and internal links are left alone.
// Two checks: a static scan of every <a> in every .vue template (catches links on pages the
// render sweep does not reach), and a render sweep of the public pages with the mock API.
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { parse } from 'vue/compiler-sfc'
import { createMemoryHistory, createRouter } from 'vue-router'
import { FIXTURE_COURSES, FIXTURE_PROGRAMS } from '../mock/fixtures'
import App from '../src/App.vue'
import CookiesView from '../src/views/CookiesView.vue'
import EnglishCourseDetailView from '../src/views/EnglishCourseDetailView.vue'
import EnglishCoursesView from '../src/views/EnglishCoursesView.vue'
import HomeView from '../src/views/HomeView.vue'
import PlacementView from '../src/views/PlacementView.vue'
import PrivacyView from '../src/views/PrivacyView.vue'
import ProgramDetailView from '../src/views/ProgramDetailView.vue'
import ProgramListView from '../src/views/ProgramListView.vue'
import TermsView from '../src/views/TermsView.vue'
import { makeI18n, stubFetchWithMock } from './helpers'

const SRC = join(__dirname, '..', 'src')

// NodeTypes from @vue/compiler-core is a const enum with no runtime value; these are its numbers.
const NodeTypes = { ELEMENT: 1, SIMPLE_EXPRESSION: 4, ATTRIBUTE: 6 } as const

type TemplateAst = NonNullable<NonNullable<ReturnType<typeof parse>['descriptor']['template']>['ast']>
type ChildNode = TemplateAst['children'][number]
type ElementNode = Extract<ChildNode, { tag: string }>

/** True when the link leaves the app's own host over http(s). */
function isExternal(href: string, origin: string): boolean {
  let url: URL
  try {
    url = new URL(href, origin)
  } catch {
    return false
  }
  return (url.protocol === 'http:' || url.protocol === 'https:') && url.origin !== origin
}

function relTokens(rel: string | undefined): string[] {
  return (rel ?? '').toLowerCase().split(/\s+/).filter(Boolean)
}

function opensSafelyInNewTab(target: string | undefined, rel: string | undefined): boolean {
  const tokens = relTokens(rel)
  return target === '_blank' && tokens.includes('noopener') && tokens.includes('noreferrer')
}

describe('isExternal', () => {
  const origin = 'https://north.example'
  it.each([
    ['https://www.ice.gov/sevis', true],
    ['http://example.org', true],
    ['//cdn.example.org/x', true],
    ['https://wa.me/?text=hi', true],
    ['https://north.example/en/programs', false],
    ['/en/programs', false],
    ['#main', false],
    ['mailto:someone@example.org', false],
    ['tel:+10000000000', false],
    ['javascript:void(0)', false],
  ])('%s → %s', (href, expected) => {
    expect(isExternal(href, origin)).toBe(expected)
  })
})

// --- Static scan of the templates -------------------------------------------------------------

function vueFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name)
    if (entry.isDirectory()) return vueFiles(path)
    return entry.name.endsWith('.vue') ? [path] : []
  })
}

function anchors(nodes: ChildNode[]): ElementNode[] {
  return nodes.flatMap((node) => {
    if (node.type !== NodeTypes.ELEMENT || !('tag' in node)) return []
    const own = node.tag === 'a' ? [node] : []
    return [...own, ...anchors(node.children)]
  })
}

/** A bound :href that can only be internal: mailto:, tel:, an in-page anchor or an app path. */
const INTERNAL_BINDING = /^\s*[`'"](mailto:|tel:|#|\/(?!\/))/

type Finding = { file: string; line: number; href: string }

function unsafeAnchors(file: string): Finding[] {
  const { descriptor } = parse(readFileSync(file, 'utf8'), { filename: file })
  if (!descriptor.template?.ast) return []
  const findings: Finding[] = []
  for (const a of anchors(descriptor.template.ast.children)) {
    let href: string | null = null
    let external = false
    let target: string | undefined
    let rel: string | undefined
    let dynamicTargetOrRel = false
    for (const prop of a.props) {
      if (prop.type === NodeTypes.ATTRIBUTE) {
        if (prop.name === 'href') {
          const value = prop.value?.content ?? ''
          href = value
          external = isExternal(value, 'http://app.invalid')
        } else if (prop.name === 'target') target = prop.value?.content
        else if (prop.name === 'rel') rel = prop.value?.content
      } else if (prop.name === 'bind') {
        const arg = prop.arg?.type === NodeTypes.SIMPLE_EXPRESSION ? prop.arg.content : null
        const exp = prop.exp?.type === NodeTypes.SIMPLE_EXPRESSION ? prop.exp.content : ''
        if (arg === 'href') {
          href = exp
          external = !INTERNAL_BINDING.test(exp)
        } else if (arg === 'target' || arg === 'rel' || arg === null) dynamicTargetOrRel = true
      }
    }
    if (href === null || !external) continue
    if (dynamicTargetOrRel || !opensSafelyInNewTab(target, rel)) {
      findings.push({ file: relative(SRC, file), line: a.loc.start.line, href })
    }
  }
  return findings
}

describe('external links in templates', () => {
  it('every <a> that may point to another host has target="_blank" rel="noopener noreferrer"', () => {
    const files = vueFiles(SRC)
    expect(files.length).toBeGreaterThan(10)
    expect(files.flatMap(unsafeAnchors)).toEqual([])
  })
})

// --- Render sweep of the public pages ---------------------------------------------------------

function makeSiteRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/:lang/', component: HomeView },
      { path: '/:lang/programs', component: ProgramListView },
      { path: '/:lang/programs/:id', component: ProgramDetailView },
      { path: '/:lang/english-courses', component: EnglishCoursesView },
      { path: '/:lang/english-courses/:id', component: EnglishCourseDetailView },
      { path: '/:lang/placement', component: PlacementView },
      { path: '/:lang/privacy', component: PrivacyView },
      { path: '/:lang/terms', component: TermsView },
      { path: '/:lang/cookies', component: CookiesView },
    ],
  })
}

async function mountAt(path: string) {
  const router = makeSiteRouter()
  await router.push(path)
  await router.isReady()
  const wrapper = mount(App, { global: { plugins: [makeI18n(), router] } })
  await flushPromises()
  return wrapper
}

function externalLinks(wrapper: VueWrapper) {
  const origin = window.location.origin
  return wrapper
    .findAll('a[href]')
    .map((a) => ({ href: a.attributes('href')!, target: a.attributes('target'), rel: a.attributes('rel') }))
    .filter((a) => isExternal(a.href, origin))
}

describe('external links on rendered pages', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
    stubFetchWithMock()
  })
  afterEach(() => vi.unstubAllGlobals())

  const pages = [
    '/en/',
    '/en/programs',
    ...FIXTURE_PROGRAMS.slice(0, 5).map((p) => `/en/programs/${p.id}`),
    '/en/english-courses',
    ...FIXTURE_COURSES.map((c) => `/en/english-courses/${c.id}`),
    '/en/placement',
    '/en/privacy',
    '/en/terms',
    '/en/cookies',
  ]

  it('every link to another host opens in a new tab without opener or referrer', async () => {
    const unsafe: { page: string; href: string }[] = []
    let external = 0
    for (const page of pages) {
      const wrapper = await mountAt(page)
      for (const link of externalLinks(wrapper)) {
        external += 1
        if (!opensSafelyInNewTab(link.target, link.rel)) unsafe.push({ page, href: link.href })
      }
      wrapper.unmount()
    }
    // The sweep must actually meet external links, or it proves nothing.
    expect(external).toBeGreaterThan(5)
    expect(unsafe).toEqual([])
    // Mounting every public page takes 3-5 s locally, right at Vitest's 5 s default.
  }, 30_000)
})
