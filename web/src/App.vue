<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { isTrackingEnabled, openConsentPreferences } from './analytics'
import ConsentBanner from './components/ConsentBanner.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import SigilMark from './components/SigilMark.vue'
import { byCode } from './locales'
import { theme, toggleTheme } from './theme'

const { t, locale } = useI18n()
const prefix = computed(() => byCode(locale.value)?.prefix ?? 'en')
const homePath = computed(() => `/${prefix.value}/`)
const programsPath = computed(() => `/${prefix.value}/programs`)
const route = useRoute()
const inPrograms = computed(() => route.path.startsWith(programsPath.value))
const placementPath = computed(() => `/${prefix.value}/placement`)
const coursesPath = computed(() => `/${prefix.value}/english-courses`)
const inCourses = computed(() => route.path.startsWith(coursesPath.value))
const inPlacement = computed(() => route.path.startsWith(placementPath.value))
const privacyPath = computed(() => `/${prefix.value}/privacy`)
const termsPath = computed(() => `/${prefix.value}/terms`)
const cookiesPath = computed(() => `/${prefix.value}/cookies`)
const feedbackPath = computed(() => `/${prefix.value}/feedback`)
// The form tells the team which page the report is about.
const feedbackLink = computed(() =>
  route.name === 'feedback' ? { path: feedbackPath.value, query: route.query } : { path: feedbackPath.value, query: { from: route.fullPath } },
)
const themeLabel = computed(() => (theme.value === 'dark' ? t('theme.toLight') : t('theme.toDark')))
// The admin area has its own layout (AdminShell): no public header, notice or footer.
const isAdmin = computed(() => route.meta.admin === true)
const trackingEnabled = computed(() => isTrackingEnabled())
</script>

<template>
  <RouterView v-if="isAdmin" />
  <template v-else>
  <a class="skip-link" href="#main">{{ t('nav.skip') }}</a>
  <header class="site-header">
    <div class="container header-row">
      <RouterLink :to="homePath" class="brand" :aria-label="t('nav.home')">
        <SigilMark :size="24" />
        <span>North</span>
      </RouterLink>
      <nav class="site-nav" :aria-label="t('nav.main')">
        <RouterLink :to="programsPath" :class="['nav-link', { active: inPrograms }]" :aria-current="inPrograms ? 'page' : undefined">{{ t('nav.programs') }}</RouterLink>
        <RouterLink :to="placementPath" :class="['nav-link', { active: inPlacement }]" :aria-current="inPlacement ? 'page' : undefined">{{ t('nav.placement') }}</RouterLink>
        <RouterLink :to="coursesPath" :class="['nav-link', { active: inCourses }]" :aria-current="inCourses ? 'page' : undefined">{{ t('nav.courses') }}</RouterLink>
      </nav>
      <div class="header-tools">
        <LanguageSwitcher />
        <button type="button" class="theme-toggle" :aria-label="themeLabel" :title="themeLabel" @click="toggleTheme">
          {{ theme === 'dark' ? t('theme.light') : t('theme.dark') }}
        </button>
      </div>
    </div>
  </header>

  <!-- NFR-11: the notice is part of the layout, so it is on every page. -->
  <div class="container">
    <aside class="disclaimer" role="note">{{ t('disclaimer') }}</aside>
  </div>

  <main id="main" class="container">
    <RouterView />
  </main>

  <footer class="site-footer">
    <div class="container footer-row">
      <SigilMark :size="20" />
      <span>{{ t('footer.license') }}</span>
      <RouterLink :to="feedbackLink" class="footer-report" data-test="feedback-link">{{ t('feedback.link') }}</RouterLink>
      <nav class="footer-nav" :aria-label="t('footer.legal')">
        <RouterLink :to="privacyPath" class="footer-link">{{ t('footer.privacy') }}</RouterLink>
        <RouterLink :to="termsPath" class="footer-link">{{ t('footer.terms') }}</RouterLink>
        <RouterLink :to="cookiesPath" class="footer-link">{{ t('footer.cookies') }}</RouterLink>
        <button
          v-if="trackingEnabled"
          type="button"
          class="footer-link footer-button"
          data-test="consent-manage"
          @click="openConsentPreferences"
        >
          {{ t('footer.consent') }}
        </button>
      </nav>
    </div>
  </footer>
  <ConsentBanner />
  </template>
</template>

<style scoped>
.skip-link {
  position: absolute;
  inset-inline-start: 1rem;
  inset-block-start: -3rem;
  padding-block: 0.5rem;
  padding-inline: 0.75rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  z-index: 10;
}
.skip-link:focus {
  inset-block-start: 1rem;
}
.site-header {
  border-block-end: 1px solid var(--border);
}
.header-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem 1.5rem;
  padding-block: 0.875rem;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 0.625rem;
  font-family: var(--font-mono);
  font-weight: 500;
  color: var(--text);
  text-decoration: none;
}
.site-nav {
  flex: 1;
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
}
.nav-link {
  font-family: var(--font-mono);
  font-size: 0.875rem;
  color: var(--text-muted);
  text-decoration: none;
  padding-block: 0.25rem;
  border-block-end: 2px solid transparent;
}
.nav-link:hover {
  color: var(--text);
}
.nav-link.active {
  color: var(--text);
  border-block-end-color: var(--accent);
}
.header-tools {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.theme-toggle {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-muted);
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding-block: 0.375rem;
  padding-inline: 0.625rem;
  cursor: pointer;
}
.theme-toggle:hover {
  color: var(--text);
  border-color: var(--accent-dim);
}
.disclaimer {
  margin-block-start: 1.5rem;
  padding-block: 0.625rem;
  padding-inline: 0.875rem;
  border-inline-start: 2px solid var(--accent-dim);
  background: var(--surface);
  border-radius: var(--radius);
  font-size: 0.875rem;
  color: var(--text-muted);
}
main {
  flex: 1;
  padding-block: 2.5rem 3rem;
}
.site-footer {
  border-block-start: 1px solid var(--border);
  color: var(--text-muted);
}
.footer-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.625rem;
  padding-block: 1.25rem;
  font-family: var(--font-mono);
  font-size: 0.75rem;
}
/* Easy to find and to tap: a 44px target with a visible edge, the accent on hover. */
.footer-report {
  display: inline-flex;
  align-items: center;
  min-block-size: 44px;
  padding-inline: 0.875rem;
  color: var(--text);
  text-decoration: none;
  border: 1px solid var(--field-border);
  border-radius: var(--radius);
}
.footer-report:hover,
.footer-report:focus-visible {
  border-color: var(--accent);
}
.footer-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  margin-inline-start: auto;
}
.footer-link {
  color: var(--text-muted);
}
.footer-link:hover,
.footer-link.router-link-active {
  color: var(--text);
}
.footer-button {
  font: inherit;
  background: transparent;
  border: 0;
  padding: 0;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 0.2em;
}
</style>
