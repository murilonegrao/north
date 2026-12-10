<script setup lang="ts">
// LGPD / GDPR + Google Consent Mode v2 banner.
// Renders only when Google tracking or the Meta Pixel is configured in runtime settings (never on
// /admin or when neither is). Accept, Reject, and Preferences are equally accessible.
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  acceptAllConsent,
  closeConsentPreferences,
  consentPreferencesOpen,
  consentState,
  isTrackingEnabled,
  rejectAllConsent,
  saveConsent,
} from '../analytics'
import { useLocalePrefix } from '../programs'

const { t } = useI18n()
const prefix = useLocalePrefix()

const enabled = computed(() => isTrackingEnabled())
const visible = computed(() => enabled.value && (consentState.value === null || consentPreferencesOpen.value))
const expanded = ref(false)
const analyticsAllowed = ref(false)
const adsAllowed = ref(false)

watch(
  [consentPreferencesOpen, consentState],
  ([open, stored]) => {
    analyticsAllowed.value = stored?.analytics ?? false
    adsAllowed.value = stored?.ads ?? false
    if (open) expanded.value = true
  },
  { immediate: true },
)

function acceptAll() {
  expanded.value = false
  acceptAllConsent()
}

function rejectAll() {
  expanded.value = false
  rejectAllConsent()
}

function saveCustom() {
  expanded.value = false
  saveConsent(analyticsAllowed.value, adsAllowed.value)
}

function closePanel() {
  expanded.value = false
  closeConsentPreferences()
}
</script>

<template>
  <aside
    v-if="visible"
    class="consent-wrap"
    role="region"
    :aria-label="t('consent.regionLabel')"
    data-test="consent-banner"
  >
    <div class="consent-card">
      <div class="consent-copy">
        <p class="consent-title">{{ t('consent.title') }}</p>
        <p class="consent-body">
          {{ t('consent.body') }}
          <RouterLink :to="`/${prefix}/cookies`" class="consent-link">{{ t('consent.policyLink') }}</RouterLink>.
        </p>
      </div>

      <div v-if="expanded" class="consent-options" data-test="consent-options">
        <label class="consent-option">
          <input type="checkbox" checked disabled />
          <span>
            <strong>{{ t('consent.essential.title') }}</strong>
            <span class="consent-desc">{{ t('consent.essential.description') }}</span>
          </span>
        </label>

        <label class="consent-option">
          <input v-model="analyticsAllowed" type="checkbox" data-test="consent-analytics" />
          <span>
            <strong>{{ t('consent.analytics.title') }}</strong>
            <span class="consent-desc">{{ t('consent.analytics.description') }}</span>
          </span>
        </label>

        <label class="consent-option">
          <input v-model="adsAllowed" type="checkbox" data-test="consent-ads" />
          <span>
            <strong>{{ t('consent.ads.title') }}</strong>
            <span class="consent-desc">{{ t('consent.ads.description') }}</span>
          </span>
        </label>
      </div>

      <div class="consent-actions">
        <button type="button" class="btn-primary" data-test="consent-accept" @click="acceptAll">
          {{ t('consent.acceptAll') }}
        </button>
        <button type="button" class="btn-quiet" data-test="consent-reject" @click="rejectAll">
          {{ t('consent.rejectAll') }}
        </button>
        <button
          v-if="!expanded"
          type="button"
          class="btn-quiet"
          data-test="consent-customize"
          @click="expanded = true"
        >
          {{ t('consent.customize') }}
        </button>
        <button
          v-else
          type="button"
          class="btn-quiet"
          data-test="consent-save"
          @click="saveCustom"
        >
          {{ t('consent.save') }}
        </button>
        <button
          v-if="consentState !== null"
          type="button"
          class="btn-quiet"
          data-test="consent-close"
          @click="closePanel"
        >
          {{ t('consent.close') }}
        </button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.consent-wrap {
  position: fixed;
  inset-block-end: 1rem;
  inset-inline: 1rem;
  z-index: 40;
  pointer-events: none;
}
.consent-card {
  pointer-events: auto;
  max-inline-size: 56rem;
  margin-inline: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-inline-start: 3px solid var(--accent);
  border-radius: var(--radius);
  padding-block: 1rem;
  padding-inline: 1.25rem;
  display: grid;
  gap: 0.875rem;
}
.consent-title {
  margin-block: 0 0.25rem;
  font-family: var(--font-mono);
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text);
  max-inline-size: none;
}
.consent-body {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
  max-inline-size: none;
}
.consent-link {
  color: var(--accent-text);
}
.consent-options {
  display: grid;
  gap: 0.625rem;
  padding-block-start: 0.75rem;
  border-block-start: 1px solid var(--border);
}
.consent-option {
  display: flex;
  align-items: flex-start;
  gap: 0.625rem;
  font-size: 0.875rem;
  color: var(--text);
}
.consent-option input {
  margin-block-start: 0.25rem;
  accent-color: var(--accent);
}
.consent-option strong {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  font-weight: 500;
}
.consent-desc {
  display: block;
  color: var(--text-muted);
  font-size: 0.8125rem;
}
.consent-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.btn-primary {
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--charcoal); /* 5.3:1 contrast on ember in both themes */
  background: var(--accent);
  border: 1px solid var(--accent);
  border-radius: var(--radius);
  padding-block: 0.4375rem;
  padding-inline: 0.875rem;
  cursor: pointer;
}
.btn-primary:hover {
  text-decoration: underline;
}
.btn-quiet {
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  color: var(--text);
  background: var(--bg);
  border: 1px solid var(--field-border);
  border-radius: var(--radius);
  padding-block: 0.4375rem;
  padding-inline: 0.875rem;
  cursor: pointer;
}
.btn-quiet:hover {
  border-color: var(--accent);
}
</style>
