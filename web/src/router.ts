import { createRouter, createWebHistory } from 'vue-router'
import { i18n, preferredLocale, setLocale } from './i18n'
import { byPrefix, LOCALES } from './locales'
import HomeView from './views/HomeView.vue'
import ProgramDetailView from './views/ProgramDetailView.vue'
import ProgramListView from './views/ProgramListView.vue'

const prefixes = LOCALES.map((l) => l.prefix).join('|')

export const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: (to, from, saved) => saved ?? (to.path !== from.path ? { top: 0 } : undefined),
  routes: [
    { path: '/', redirect: () => `/${preferredLocale().prefix}/` },
    {
      path: `/:lang(${prefixes})/`,
      name: 'home',
      component: HomeView,
    },
    {
      path: `/:lang(${prefixes})/programs`,
      name: 'programs',
      component: ProgramListView,
      meta: { titleKey: 'programs.pageTitle', descriptionKey: 'programs.pageDescription' },
    },
    {
      // English placement test (record 0008, FR-28): its own chunk, with the item bank inside.
      path: `/:lang(${prefixes})/placement`,
      name: 'placement',
      component: () => import('./views/PlacementView.vue'),
      meta: { titleKey: 'placement.pageTitle', descriptionKey: 'placement.pageDescription' },
    },
    {
      // English courses in Ireland (record 0008, slice E2): lazy chunk, list and detail.
      path: `/:lang(${prefixes})/english-courses`,
      name: 'english-courses',
      component: () => import('./views/EnglishCoursesView.vue'),
      meta: { titleKey: 'courses.pageTitle', descriptionKey: 'courses.pageDescription' },
    },
    {
      path: `/:lang(${prefixes})/english-courses/:id`,
      name: 'english-course',
      component: () => import('./views/EnglishCourseDetailView.vue'),
      meta: { titleKey: 'courses.pageTitle', descriptionKey: 'courses.pageDescription' },
    },
    {
      // Stable URL per program (NFR-15): the id is `<unitid>-<cip6 without dot>`.
      path: `/:lang(${prefixes})/programs/:id`,
      name: 'program',
      component: ProgramDetailView,
    },
    {
      // Legal pages: public, no login, one lazy chunk each; text in Brazilian Portuguese (LGPD).
      path: `/:lang(${prefixes})/privacy`,
      name: 'privacy',
      component: () => import('./views/PrivacyView.vue'),
      meta: { titleKey: 'legal.privacy.pageTitle', descriptionKey: 'legal.privacy.pageDescription' },
    },
    {
      path: `/:lang(${prefixes})/terms`,
      name: 'terms',
      component: () => import('./views/TermsView.vue'),
      meta: { titleKey: 'legal.terms.pageTitle', descriptionKey: 'legal.terms.pageDescription' },
    },
    {
      path: `/:lang(${prefixes})/cookies`,
      name: 'cookies',
      component: () => import('./views/CookiesView.vue'),
      meta: { titleKey: 'legal.cookies.pageTitle', descriptionKey: 'legal.cookies.pageDescription' },
    },
    {
      // Admin area (record 0006): lazy chunk, never indexed, its own layout.
      path: '/admin',
      component: () => import('./admin/AdminShell.vue'),
      meta: { admin: true },
      children: [
        { path: '', name: 'admin-overview', component: () => import('./admin/views/OverviewView.vue'), meta: { titleKey: 'admin.title.overview' } },
        { path: 'login', name: 'admin-login', component: () => import('./admin/views/LoginView.vue'), meta: { titleKey: 'admin.title.login' } },
        { path: 'setup', name: 'admin-setup', component: () => import('./admin/views/SetupView.vue'), meta: { titleKey: 'admin.title.setup' } },
        // Reached from email links, with or without a session (record 0007).
        { path: 'forgot', name: 'admin-forgot', component: () => import('./admin/views/ForgotView.vue'), meta: { titleKey: 'admin.title.forgot', public: true } },
        { path: 'reset', name: 'admin-reset', component: () => import('./admin/views/ResetView.vue'), meta: { titleKey: 'admin.title.reset', public: true } },
        { path: 'verify-email', name: 'admin-verify-email', component: () => import('./admin/views/VerifyEmailView.vue'), meta: { titleKey: 'admin.title.verifyEmail', public: true } },
        { path: 'jobs', name: 'admin-jobs', component: () => import('./admin/views/JobsView.vue'), meta: { titleKey: 'admin.title.jobs' } },
        { path: 'jobs/:id(\\d+)', name: 'admin-job', component: () => import('./admin/views/JobView.vue'), meta: { titleKey: 'admin.title.job' } },
        { path: 'upload', name: 'admin-upload', component: () => import('./admin/views/UploadView.vue'), meta: { titleKey: 'admin.title.upload', minRole: 'curator' } },
        { path: 'users', name: 'admin-users', component: () => import('./admin/views/UsersView.vue'), meta: { titleKey: 'admin.title.users', minRole: 'admin' } },
        // Private contacts of institutions (record 0009): admin only, each read audited.
        { path: 'providers', name: 'admin-providers', component: () => import('./admin/views/ProvidersView.vue'), meta: { titleKey: 'admin.title.providers', minRole: 'admin' } },
        { path: 'audit', name: 'admin-audit', component: () => import('./admin/views/AuditView.vue'), meta: { titleKey: 'admin.title.audit', minRole: 'admin' } },
        { path: 'account', name: 'admin-account', component: () => import('./admin/views/AccountView.vue'), meta: { titleKey: 'admin.title.account' } },
        { path: ':rest(.*)*', redirect: '/admin' },
      ],
    },
    // Unknown paths go to the home page in the preferred language (until there is a 404 page).
    { path: '/:pathMatch(.*)*', redirect: () => `/${preferredLocale().prefix}/` },
  ],
})

router.beforeEach(async (to) => {
  if (to.meta.admin) {
    // Loaded on demand: the public bundle carries none of the admin code.
    const { adminGuard } = await import('./admin/guard')
    return adminGuard(to)
  }
  const locale = byPrefix(to.params.lang as string | undefined)
  if (locale) await setLocale(locale)
  return true
})

router.afterEach((to) => {
  const t = i18n.global.t
  // The detail view replaces these with the program's own title once it has loaded.
  const titleKey = typeof to.meta.titleKey === 'string' ? to.meta.titleKey : 'meta.title'
  const descriptionKey = typeof to.meta.descriptionKey === 'string' ? to.meta.descriptionKey : 'meta.description'
  setRobots(Boolean(to.meta.admin))
  if (to.meta.admin) {
    document.title = `${t(titleKey)} · North admin`
    document.head.querySelectorAll('link[data-hreflang]').forEach((el) => el.remove())
    return
  }
  document.title = t(titleKey)
  document.querySelector('meta[name="description"]')?.setAttribute('content', t(descriptionKey))
  updateAlternateLinks(to.path)
})

/** noindex on admin pages (the server also sends X-Robots-Tag). */
function setRobots(noindex: boolean): void {
  let tag = document.head.querySelector<HTMLMetaElement>('meta[name="robots"][data-admin]')
  if (!noindex) {
    tag?.remove()
    return
  }
  if (!tag) {
    tag = document.createElement('meta')
    tag.name = 'robots'
    tag.dataset.admin = ''
    document.head.appendChild(tag)
  }
  tag.content = 'noindex, nofollow'
}

/** hreflang alternates for every wave-1 language (NFR-14, NFR-15). */
function updateAlternateLinks(path: string): void {
  document.head.querySelectorAll('link[data-hreflang]').forEach((el) => el.remove())
  const rest = path.replace(/^\/[^/]+/, '')
  const add = (hreflang: string, prefix: string) => {
    const link = document.createElement('link')
    link.rel = 'alternate'
    link.hreflang = hreflang
    link.href = `${window.location.origin}/${prefix}${rest}`
    link.dataset.hreflang = ''
    document.head.appendChild(link)
  }
  for (const l of LOCALES) add(l.code, l.prefix)
  add('x-default', 'en')
}
