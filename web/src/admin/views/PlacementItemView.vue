<script setup lang="ts">
// One placement item (record 0011, FR-40): edit the draft (or start a new version from the
// approved one), preview it as the student sees it, approve or retire (admin), and read the
// counters of each version.
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { AdminApiError, errorText, get, patch, post } from '../api'
import { paragraphs } from '../../placement/bank'
import { session } from '../session'
import type { PlacementBand, PlacementItem, PlacementPassage, PlacementSkill } from '../types'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const SKILLS: PlacementSkill[] = ['grammar', 'vocabulary', 'reading', 'listening']
const BANDS: PlacementBand[] = ['A2', 'B1', 'B2', 'C1']
const LEVELS = ['below_A2', 'A2', 'B1', 'B2', 'C1']

const isNew = computed(() => route.params.id === 'new')
const versions = ref<PlacementItem[]>([])
const passages = ref<PlacementPassage[]>([])
const error = ref('')
const problems = ref<string[]>([])
const notice = ref('')
const form = ref({ skill: 'grammar' as PlacementSkill, band: 'B1' as PlacementBand, passage_id: '', prompt: '', options: ['', '', '', ''], answer: 0, explanation: '' })

const draft = computed(() => versions.value.find((v) => v.status === 'draft'))
const approved = computed(() => versions.value.find((v) => v.status === 'approved'))
const needsPassage = computed(() => form.value.skill === 'reading' || form.value.skill === 'listening')
const usablePassages = computed(() => passages.value.filter((p) => p.skill === form.value.skill && p.status !== 'retired'))
const previewPassage = computed(() => passages.value.find((p) => p.id === form.value.passage_id))

function fill(item: PlacementItem | undefined) {
  if (!item) return
  form.value = { skill: item.skill, band: item.band, passage_id: item.passage_id ?? '', prompt: item.prompt, options: [...item.options], answer: item.answer, explanation: item.explanation }
}

async function load() {
  error.value = ''
  try {
    passages.value = await get<PlacementPassage[]>('/placement/passages')
    if (!isNew.value) {
      const out = await get<{ versions: PlacementItem[] }>(`/placement/items/${String(route.params.id)}`)
      versions.value = out.versions
      fill(draft.value ?? approved.value ?? versions.value[0])
    }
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
  const body = { prompt: form.value.prompt, options: form.value.options, answer: form.value.answer, explanation: form.value.explanation, passage_id: needsPassage.value ? form.value.passage_id || null : null }
  try {
    if (isNew.value) {
      const item = await post<PlacementItem>('/placement/items', { ...body, skill: form.value.skill, band: form.value.band })
      await router.replace(`/admin/placement/items/${item.id}`)
    } else {
      await patch(`/placement/items/${String(route.params.id)}`, body)
    }
    notice.value = t('admin.placement.saved')
    await load()
  } catch (e) {
    fail(e)
  }
}

async function act(path: string, body?: unknown) {
  error.value = notice.value = ''
  problems.value = []
  try {
    await post(`/placement/items/${String(route.params.id)}/${path}`, body)
    notice.value = t('admin.placement.done')
    await load()
  } catch (e) {
    fail(e)
  }
}

function retire(v: PlacementItem) {
  if (window.confirm(t('admin.placement.retireConfirm', { id: v.id, version: v.version }))) void act('retire', { version: v.version })
}

function pct(n: number, d: number): string {
  return d ? `${Math.round((n / d) * 100)}%` : '—'
}
</script>

<template>
  <section>
    <p><RouterLink to="/admin/placement">← {{ t('admin.placement.heading') }}</RouterLink></p>
    <h1>{{ isNew ? t('admin.placement.newItem') : String(route.params.id) }}</h1>
    <p v-if="notice" class="note" role="status">{{ notice }}</p>
    <div v-if="error" class="alert" role="alert">
      {{ error }}
      <ul v-if="problems.length"><li v-for="p in problems" :key="p">{{ p }}</li></ul>
    </div>
    <p v-if="!isNew" class="muted">
      {{ draft ? t('admin.placement.editingDraft', { version: draft.version }) : t('admin.placement.editingApproved') }}
    </p>

    <div class="grid">
      <form class="stack" @submit.prevent="save">
        <div v-if="isNew" class="row">
          <label>{{ t('admin.placement.skill') }}
            <select v-model="form.skill"><option v-for="s in SKILLS" :key="s" :value="s">{{ t(`admin.placement.skills.${s}`) }}</option></select>
          </label>
          <label>{{ t('admin.placement.band') }}
            <select v-model="form.band"><option v-for="b in BANDS" :key="b" :value="b">{{ b }}</option></select>
          </label>
        </div>
        <div v-if="needsPassage">
          <label for="pl-passage">{{ t('admin.placement.passage') }}</label>
          <select id="pl-passage" v-model="form.passage_id">
            <option value="">—</option>
            <option v-for="p in usablePassages" :key="p.id" :value="p.id">{{ p.id }} · {{ p.band }} · {{ p.title }} ({{ t(`admin.placement.statuses.${p.status}`) }})</option>
          </select>
        </div>
        <div>
          <label for="pl-prompt">{{ t('admin.placement.prompt') }}</label>
          <textarea id="pl-prompt" v-model="form.prompt" rows="2" maxlength="4000" lang="en" required></textarea>
          <p class="muted">{{ t('admin.placement.promptHelp') }}</p>
        </div>
        <fieldset class="options">
          <legend>{{ t('admin.placement.options') }}</legend>
          <div v-for="(_, k) in form.options" :key="k" class="row">
            <input :id="`pl-answer-${k}`" v-model="form.answer" type="radio" name="answer" :value="k" :aria-label="t('admin.placement.isAnswer', { n: k + 1 })" />
            <input v-model="form.options[k]" type="text" maxlength="400" lang="en" required :aria-label="t('admin.placement.option', { n: k + 1 })" />
          </div>
          <p class="muted">{{ t('admin.placement.answerHelp') }}</p>
        </fieldset>
        <div>
          <label for="pl-expl">{{ t('admin.placement.explanation') }}</label>
          <textarea id="pl-expl" v-model="form.explanation" rows="2" maxlength="4000" lang="en" required></textarea>
        </div>
        <div class="row">
          <button class="btn btn-primary" type="submit">{{ isNew || draft ? t('admin.placement.saveDraft') : t('admin.placement.newVersion') }}</button>
          <button v-if="draft && session.can('admin')" class="btn" type="button" @click="act('approve')">{{ t('admin.placement.approve', { version: draft.version }) }}</button>
        </div>
      </form>

      <aside class="preview" :aria-label="t('admin.placement.preview')">
        <p class="eyebrow">{{ t('admin.placement.preview') }}</p>
        <article v-if="needsPassage && previewPassage" class="passage" lang="en">
          <h3>{{ previewPassage.title }}</h3>
          <p v-for="(para, i) in paragraphs(previewPassage)" :key="i">{{ para }}</p>
        </article>
        <p class="prompt" lang="en">{{ form.prompt || '…' }}</p>
        <ul class="choices">
          <li v-for="(o, k) in form.options" :key="k" :class="{ right: k === form.answer }" lang="en">{{ o || '…' }}</li>
        </ul>
        <p class="muted" lang="en">{{ form.explanation }}</p>
      </aside>
    </div>

    <template v-if="versions.length">
      <h2>{{ t('admin.placement.versions') }}</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>v</th>
              <th>{{ t('admin.placement.status') }}</th>
              <th>{{ t('admin.placement.served') }}</th>
              <th>{{ t('admin.placement.answered') }}</th>
              <th>{{ t('admin.placement.correct') }}</th>
              <th>{{ t('admin.placement.skipped') }}</th>
              <th>{{ t('admin.placement.picks') }}</th>
              <th v-for="l in LEVELS" :key="l">{{ l === 'below_A2' ? '<A2' : l }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="v in versions" :key="v.version">
              <td class="mono">{{ v.version }}</td>
              <td>
                {{ t(`admin.placement.statuses.${v.status}`) }}
                <div><span v-for="f in v.stats.flags" :key="f" class="flag">{{ t(`admin.placement.flag.${f}`) }}</span></div>
              </td>
              <td class="mono">{{ v.stats.served }}</td>
              <td class="mono">{{ v.stats.answered }}</td>
              <td class="mono">{{ pct(v.stats.correct, v.stats.answered) }}</td>
              <td class="mono">{{ v.stats.skipped }}</td>
              <td class="mono">
                <span v-for="(n, k) in v.stats.picks" :key="k" :class="['pick', { right: k === v.answer }]">{{ 'ABCD'[k] }} {{ n }}</span>
              </td>
              <td v-for="l in LEVELS" :key="l" class="mono">
                {{ v.stats.by_level[l] ? pct(v.stats.by_level[l]!.correct, v.stats.by_level[l]!.answered) : '—' }}
                <span v-if="v.stats.by_level[l]" class="muted">({{ v.stats.by_level[l]!.answered }})</span>
              </td>
              <td>
                <button v-if="v.status !== 'retired' && session.can('admin')" class="btn btn-small" type="button" @click="retire(v)">{{ t('admin.placement.retire') }}</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="muted">{{ t('admin.placement.statsHelp') }}</p>
    </template>
  </section>
</template>

<style scoped>
.grid { display: grid; gap: 1.5rem; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); align-items: start; }
.options { border: 0; padding: 0; margin: 0; display: grid; gap: 0.5rem; }
.options .row input[type='text'] { flex: 1; }
.pick { margin-inline-end: 0.75rem; }
.preview { border: 1px solid var(--border); border-radius: var(--radius); padding: 1rem; display: grid; gap: 0.75rem; }
.passage { border-inline-start: 3px solid var(--accent); padding-inline-start: 0.75rem; }
.passage h3 { margin: 0 0 0.5rem; font-size: 1rem; }
.passage p { margin: 0 0 0.5rem; }
.prompt { font-size: 1.125rem; margin: 0; }
.choices { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.4rem; }
.choices li { border: 1px solid var(--border); border-radius: var(--radius); padding: 0.5rem 0.75rem; }
.choices li.right { border-color: var(--accent); }
.right { font-weight: 600; }
.flag { display: inline-block; margin-inline-end: 0.25rem; padding: 0 0.4rem; border: 1px solid var(--accent); border-radius: var(--radius); font-size: 0.75rem; }
</style>
