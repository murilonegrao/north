<script setup lang="ts">
// One placement passage (record 0011): a reading text (or listening script) several items share.
// Drafts are edited freely; an approved passage may be corrected by an admin (new version).
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { AdminApiError, errorText, get, patch, post } from '../api'
import { paragraphs } from '../../placement/bank'
import { session } from '../session'
import type { PlacementBand, PlacementPassage } from '../types'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const BANDS: PlacementBand[] = ['A2', 'B1', 'B2', 'C1']
const isNew = computed(() => route.params.id === 'new')
const current = ref<PlacementPassage | null>(null)
const form = ref({ skill: 'reading' as 'reading' | 'listening', band: 'B1' as PlacementBand, title: '', text: '' })
const error = ref('')
const problems = ref<string[]>([])
const notice = ref('')
const editable = computed(() => isNew.value || current.value?.status === 'draft' || (current.value?.status === 'approved' && session.can('admin')))

async function load() {
  if (isNew.value) return
  try {
    const all = await get<PlacementPassage[]>('/placement/passages')
    current.value = all.find((p) => p.id === route.params.id) ?? null
    if (current.value) form.value = { skill: current.value.skill, band: current.value.band, title: current.value.title, text: current.value.text }
    else error.value = t('admin.placement.notFound')
  } catch (e) {
    error.value = errorText(e)
  }
}
onMounted(load)

function fail(e: unknown) {
  error.value = errorText(e)
  problems.value = e instanceof AdminApiError && Array.isArray(e.body.problems) ? (e.body.problems as string[]) : []
}

async function save() {
  error.value = notice.value = ''
  problems.value = []
  try {
    if (isNew.value) {
      const p = await post<PlacementPassage>('/placement/passages', form.value)
      await router.replace(`/admin/placement/passages/${p.id}`)
    } else {
      if (current.value?.status === 'approved' && !window.confirm(t('admin.placement.correctConfirm'))) return
      await patch(`/placement/passages/${String(route.params.id)}`, { title: form.value.title, text: form.value.text })
    }
    notice.value = t('admin.placement.saved')
    await load()
  } catch (e) {
    fail(e)
  }
}

async function act(path: 'approve' | 'retire') {
  if (path === 'retire' && !window.confirm(t('admin.placement.retirePassageConfirm'))) return
  error.value = notice.value = ''
  try {
    await post(`/placement/passages/${String(route.params.id)}/${path}`)
    notice.value = t('admin.placement.done')
    await load()
  } catch (e) {
    fail(e)
  }
}
</script>

<template>
  <section>
    <p><RouterLink to="/admin/placement">← {{ t('admin.placement.heading') }}</RouterLink></p>
    <h1>{{ isNew ? t('admin.placement.newPassage') : String(route.params.id) }}</h1>
    <p v-if="current" class="muted">{{ t(`admin.placement.statuses.${current.status}`) }} · v{{ current.version }}</p>
    <p v-if="notice" class="note" role="status">{{ notice }}</p>
    <div v-if="error" class="alert" role="alert">
      {{ error }}
      <ul v-if="problems.length"><li v-for="p in problems" :key="p">{{ p }}</li></ul>
    </div>
    <form class="stack" @submit.prevent="save">
      <div v-if="isNew" class="row">
        <label>{{ t('admin.placement.skill') }}
          <select v-model="form.skill">
            <option value="reading">{{ t('admin.placement.skills.reading') }}</option>
            <option value="listening">{{ t('admin.placement.skills.listening') }}</option>
          </select>
        </label>
        <label>{{ t('admin.placement.band') }}
          <select v-model="form.band"><option v-for="b in BANDS" :key="b" :value="b">{{ b }}</option></select>
        </label>
      </div>
      <div>
        <label for="pp-title">{{ t('admin.placement.title') }}</label>
        <input id="pp-title" v-model="form.title" type="text" maxlength="200" lang="en" required :disabled="!editable" />
      </div>
      <div>
        <label for="pp-text">{{ t('admin.placement.text') }}</label>
        <textarea id="pp-text" v-model="form.text" rows="14" maxlength="12000" lang="en" required :disabled="!editable"></textarea>
        <p class="muted">{{ t('admin.placement.textHelp') }}</p>
      </div>
      <div class="row">
        <button v-if="editable" class="btn btn-primary" type="submit">{{ t('admin.placement.save') }}</button>
        <button v-if="current?.status === 'draft' && session.can('admin')" class="btn" type="button" @click="act('approve')">{{ t('admin.placement.approvePassage') }}</button>
        <button v-if="current && current.status !== 'retired' && session.can('admin')" class="btn" type="button" @click="act('retire')">{{ t('admin.placement.retire') }}</button>
      </div>
    </form>
    <article class="passage" lang="en" :aria-label="t('admin.placement.preview')">
      <h3>{{ form.title }}</h3>
      <p v-for="(para, i) in paragraphs(form)" :key="i">{{ para }}</p>
    </article>
  </section>
</template>

<style scoped>
.passage { margin-block-start: 1.5rem; border-inline-start: 3px solid var(--accent); padding-inline-start: 0.75rem; max-inline-size: 42rem; }
.passage h3 { margin: 0 0 0.5rem; font-size: 1rem; }
</style>
