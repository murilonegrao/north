<script setup lang="ts">
// Shell of the legal pages (privacy, terms). The body is written in Brazilian Portuguese, the
// binding version under Brazilian law (LGPD); visitors in other languages get a notice saying so.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  titleKey: string
  /** ISO date of the last change; update it with every change to the text. */
  updated: string
  sections: { id: string; title: string }[]
}>()

const { t, locale } = useI18n()
const updatedText = computed(() =>
  new Intl.DateTimeFormat(locale.value, { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(`${props.updated}T00:00:00Z`)),
)
const notPortuguese = computed(() => locale.value !== 'pt-BR')
</script>

<template>
  <article class="legal">
    <header class="legal-header">
      <p class="eyebrow">{{ t('legal.eyebrow') }}</p>
      <h1>{{ t(titleKey) }}</h1>
      <p class="updated">{{ t('legal.updated', { date: updatedText }) }}</p>
      <p v-if="notPortuguese" class="language-note" role="note">{{ t('legal.portugueseOnly') }}</p>
    </header>

    <nav class="contents" :aria-label="t('legal.contents')">
      <p class="contents-title">{{ t('legal.contents') }}</p>
      <ol>
        <li v-for="s in sections" :key="s.id" lang="pt-BR"><a :href="`#${s.id}`">{{ s.title }}</a></li>
      </ol>
    </nav>

    <div class="legal-body" lang="pt-BR">
      <slot />
    </div>
  </article>
</template>

<style scoped>
.legal {
  max-inline-size: var(--measure);
}
.eyebrow {
  margin-block: 0;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--accent-text);
}
h1 {
  margin-block: 0.25rem 0.375rem;
  font-size: clamp(1.5rem, 5vw, 2.125rem);
}
.updated {
  margin-block: 0;
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  color: var(--text-muted);
}
.language-note {
  margin-block: 1rem 0;
  padding-block: 0.5rem;
  padding-inline: 0.75rem;
  border-inline-start: 2px solid var(--accent-dim);
  background: var(--surface);
  border-radius: var(--radius);
  font-size: 0.875rem;
}
.contents {
  margin-block: 1.5rem 2rem;
  padding-block: 0.875rem;
  padding-inline: 1rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  font-size: 0.875rem;
}
.contents-title {
  margin-block: 0 0.375rem;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-muted);
}
.contents ol {
  margin: 0;
  padding-inline-start: 1.25rem;
}
.legal-body :deep(h2) {
  margin-block: 2rem 0.5rem;
  font-size: 1.125rem;
  scroll-margin-block-start: 1rem;
}
.legal-body :deep(h3) {
  margin-block: 1.25rem 0.375rem;
  font-size: 1rem;
}
.legal-body :deep(p),
.legal-body :deep(li) {
  overflow-wrap: anywhere;
}
.legal-body :deep(ul) {
  padding-inline-start: 1.25rem;
}
.legal-body :deep(li + li) {
  margin-block-start: 0.375rem;
}
.legal-body :deep(.history) {
  font-size: 0.875rem;
  color: var(--text-muted);
}
</style>
