<script setup lang="ts">
// English placement test (records 0008 and 0011, FR-28, FR-29, FR-35). Each attempt draws a new
// form from the API; the answers are sent only to be scored, and the result stays in this
// browser (BR-19).
import { computed, nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ApiError } from '../api/client'
import { MAPPINGS, paragraphs } from '../placement/bank'
import { fetchForm, scoreForm, type FormItem, type FormPassage, type MissedItem, type PlacementForm } from '../placement/api'
import { loadResults, loadSeen, rememberSeen, saveResult, TEST_NAMES, type PlacementResult } from '../placement/result'
import { rangesFor, type Level, type MappingRow, type Section, type Skill } from '../placement/score'

const { t } = useI18n()

type Phase = 'loading' | 'intro' | 'test' | 'scoring' | 'result'
const phase = ref<Phase>('loading')
const form = ref<PlacementForm | null>(null)
/** 'load': the form could not be fetched; 'score': the answers could not be scored; 'expired'. */
const failure = ref<'load' | 'score' | 'expired' | null>(null)
const answers = ref<Record<string, number | undefined>>({})
const position = ref(0)
const result = ref<PlacementResult | null>(null)
const missed = ref<MissedItem[]>([])
const previous = ref<PlacementResult | null>(null)
const questionHeading = ref<HTMLElement | null>(null)
const passageHeading = ref<HTMLElement | null>(null)

interface Step { skill: Skill; item: FormItem }
const sections = computed(() => form.value?.sections ?? [])
const steps = computed<Step[]>(() => sections.value.flatMap((s) => s.items.map((item) => ({ skill: s.skill, item }))))
// position stays within 0 .. steps.length - 1 while testing
const step = computed(() => steps.value[position.value] as Step)
const chosen = computed(() => answers.value[step.value.item.id])
const sectionIndex = computed(() => sections.value.findIndex((s) => s.skill === step.value.skill))
const passage = computed<FormPassage | undefined>(() => passageOf(step.value?.item))
const hasListening = computed(() => sections.value.some((s) => s.skill === 'listening'))

function passageOf(item: { passage_id: string | null } | undefined): FormPassage | undefined {
  return item?.passage_id ? form.value?.passages[item.passage_id] : undefined
}

async function load(thenStart = false) {
  phase.value = 'loading'
  failure.value = null
  try {
    form.value = await fetchForm(loadSeen())
  } catch {
    failure.value = 'load'
    return
  }
  if (thenStart) start()
  else phase.value = 'intro'
}
onMounted(() => void load())

function start() {
  answers.value = {}
  position.value = 0
  result.value = null
  missed.value = []
  phase.value = 'test'
  focusQuestion()
}

/** A retake draws a new form, avoiding the questions seen lately. */
function retake() {
  void load(true)
}

/** Focus the question; on a new text, focus the text's title so it is read first. */
function focusQuestion(from?: number) {
  const fresh = passage.value && (from === undefined || passageOf(steps.value[from]?.item)?.id !== passage.value.id)
  void nextTick(() => (fresh ? passageHeading.value : questionHeading.value)?.focus())
}

function choose(index: number) {
  answers.value = { ...answers.value, [step.value.item.id]: index }
}

function next() {
  if (position.value < steps.value.length - 1) {
    position.value += 1
    focusQuestion(position.value - 1)
  } else void finish()
}

function back() {
  if (position.value > 0) {
    position.value -= 1
    focusQuestion(position.value + 1)
  }
}

async function finish() {
  if (!form.value) return
  phase.value = 'scoring'
  failure.value = null
  try {
    const scored = await scoreForm(form.value.token, steps.value.map((s) => answers.value[s.item.id] ?? null))
    const history = loadResults()
    previous.value = history.at(-1) ?? null
    result.value = {
      taken_at: new Date().toISOString(),
      bank_version: scored.bank_version,
      bands: scored.bands,
      overall: scored.overall,
      form_id: scored.form_id,
      item_ids: scored.item_ids,
    }
    missed.value = scored.missed
    saveResult(result.value)
    rememberSeen(scored.item_ids)
    phase.value = 'result'
    window.scrollTo({ top: 0 })
  } catch (error) {
    failure.value = error instanceof ApiError && error.status === 410 ? 'expired' : 'score'
  }
}

const today = new Date().toISOString().slice(0, 10)

/** Ranges grouped by test for one section, in a stable order. */
function rangesByTest(level: Level, section: Section): { test: string; rows: MappingRow[] }[] {
  const rows = rangesFor(MAPPINGS, level, section, today)
  return Object.keys(TEST_NAMES)
    .map((test) => ({ test, rows: rows.filter((r) => r.test === test) }))
    .filter((g) => g.rows.length > 0)
}

function rangeText(r: MappingRow): string {
  if (r.min === null) return r.note
  const span = r.min === r.max ? String(r.min) : `${r.min}–${r.max}`
  return r.scale === 'ibt_0_120' ? t('placement.legacyScale', { span }) : span
}

function levelLabel(level: Level | undefined): string {
  return level === undefined ? '—' : level === 'below_A2' ? t('placement.belowA2') : level
}

const ORDER: Level[] = ['below_A2', 'A2', 'B1', 'B2', 'C1']
function change(skill: Skill): string {
  const now = result.value?.bands[skill]
  const before = previous.value?.bands[skill]
  if (!now || !before) return ''
  const d = ORDER.indexOf(now) - ORDER.indexOf(before)
  return d > 0 ? t('placement.up', { level: levelLabel(before) }) : d < 0 ? t('placement.down', { level: levelLabel(before) }) : t('placement.same')
}

function exportJson() {
  if (!result.value) return
  const blob = new Blob([JSON.stringify(loadResults(), null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'north-placement-results.json'
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <section v-if="phase === 'loading'" class="intro" aria-labelledby="placement-title">
    <p class="eyebrow">{{ t('placement.eyebrow') }}</p>
    <h1 id="placement-title">{{ t('placement.title') }}</h1>
    <template v-if="failure === 'load'">
      <p class="alert" role="alert">{{ t('placement.loadError') }}</p>
      <button type="button" class="primary" @click="load()">{{ t('placement.retry') }}</button>
    </template>
    <p v-else class="muted" role="status">{{ t('placement.loading') }}</p>
  </section>

  <section v-else-if="phase === 'intro' && form" class="intro" aria-labelledby="placement-title">
    <p class="eyebrow">{{ t('placement.eyebrow') }}</p>
    <h1 id="placement-title">{{ t('placement.title') }}</h1>
    <p class="lead">{{ t('placement.lead', { count: form.count, minutes: form.minutes }) }}</p>
    <ul class="facts">
      <li>{{ t('placement.factSkills') }}</li>
      <li>{{ t('placement.factEstimate') }}</li>
      <li>{{ t('placement.factChanges') }}</li>
      <li>{{ t('placement.factPrivate') }}</li>
    </ul>
    <button type="button" class="primary" @click="start">{{ t('placement.start') }}</button>
  </section>

  <section v-else-if="phase === 'scoring'" class="intro" aria-labelledby="scoring-title">
    <h1 id="scoring-title">{{ t('placement.finish') }}</h1>
    <template v-if="failure === 'expired'">
      <p class="alert" role="alert">{{ t('placement.expired') }}</p>
      <button type="button" class="primary" @click="retake">{{ t('placement.retake') }}</button>
    </template>
    <template v-else-if="failure === 'score'">
      <p class="alert" role="alert">{{ t('placement.scoreError') }}</p>
      <button type="button" class="primary" @click="finish">{{ t('placement.retry') }}</button>
    </template>
    <p v-else class="muted" role="status">{{ t('placement.scoring') }}</p>
  </section>

  <section v-else-if="phase === 'test' && step" class="test" aria-labelledby="question">
    <div class="progress">
      <span class="eyebrow">{{ t(`placement.skill.${step.skill}`) }} · {{ t('placement.sectionOf', { n: sectionIndex + 1, total: sections.length }) }}</span>
      <span class="count">{{ t('placement.questionOf', { n: position + 1, total: steps.length }) }}</span>
      <div class="bar" role="progressbar" :aria-valuenow="position + 1" aria-valuemin="1" :aria-valuemax="steps.length" :aria-label="t('placement.progress')">
        <i :style="{ inlineSize: `${((position + 1) / steps.length) * 100}%` }"></i>
      </div>
    </div>
    <article v-if="passage" class="passage" lang="en" :aria-labelledby="`passage-${passage.id}`">
      <h2 :id="`passage-${passage.id}`" ref="passageHeading" tabindex="-1">{{ passage.title }}</h2>
      <p v-for="(para, i) in paragraphs(passage)" :key="i">{{ para }}</p>
    </article>
    <h2 id="question" ref="questionHeading" tabindex="-1" class="prompt" lang="en">{{ step.item.prompt }}</h2>
    <fieldset class="options">
      <legend class="visually-hidden">{{ t('placement.chooseOne') }}</legend>
      <label v-for="(option, i) in step.item.options" :key="`${step.item.id}-${i}`" :class="['option', { selected: chosen === i }]">
        <input type="radio" :name="step.item.id" :value="i" :checked="chosen === i" @change="choose(i)" />
        <span lang="en">{{ option }}</span>
      </label>
    </fieldset>
    <div class="actions">
      <button type="button" :disabled="position === 0" @click="back">{{ t('placement.back') }}</button>
      <button type="button" class="primary" @click="next">
        {{ position === steps.length - 1 ? t('placement.finish') : chosen === undefined ? t('placement.skip') : t('placement.next') }}
      </button>
    </div>
  </section>

  <section v-else-if="result" class="result" aria-labelledby="result-title">
    <p class="eyebrow">{{ t('placement.resultEyebrow') }}</p>
    <h1 id="result-title">{{ t('placement.resultTitle', { level: levelLabel(result.overall) }) }}</h1>
    <p class="label">{{ hasListening ? t('placement.resultLabel') : t('placement.resultLabelNoListening') }}</p>

    <h2>{{ t('placement.bySkill') }}</h2>
    <dl class="skills">
      <template v-for="s in sections" :key="s.skill">
        <dt>{{ t(`placement.skill.${s.skill}`) }}</dt>
        <dd><strong>{{ levelLabel(result.bands[s.skill]) }}</strong> <span v-if="change(s.skill)" class="muted">{{ change(s.skill) }}</span></dd>
      </template>
    </dl>

    <h2>{{ t('placement.ranges') }}</h2>
    <p class="muted">{{ t('placement.rangesNote') }}</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th scope="col">{{ t('placement.test') }}</th><th scope="col">{{ t('placement.range') }}</th><th scope="col">{{ t('placement.source') }}</th></tr></thead>
        <tbody>
          <template v-for="g in rangesByTest(result.overall, 'overall')" :key="g.test">
            <tr v-for="(r, i) in g.rows" :key="r.scale">
              <th v-if="i === 0" scope="row" :rowspan="g.rows.length">{{ TEST_NAMES[g.test] }}</th>
              <td>{{ rangeText(r) }}</td>
              <td><a :href="r.sourceUrl" rel="noopener" target="_blank">{{ t('placement.checkedOn', { date: r.checkedOn }) }}</a></td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
    <p v-if="rangesByTest(result.overall, 'overall').length === 0" class="muted">{{ t('placement.noRanges') }}</p>

    <div class="actions">
      <button type="button" class="primary" @click="retake">{{ t('placement.retake') }}</button>
      <button type="button" @click="exportJson">{{ t('placement.export') }}</button>
    </div>

    <details v-if="missed.length" class="review">
      <summary>{{ t('placement.review', { count: missed.length }) }}</summary>
      <ol>
        <li v-for="m in missed" :key="m.id">
          <p v-if="passageOf(m)" class="muted">{{ t('placement.aboutText', { title: passageOf(m)!.title }) }}</p>
          <p lang="en">{{ m.prompt }}</p>
          <p><strong lang="en">{{ m.right_option }}</strong> — <span lang="en">{{ m.explanation }}</span></p>
        </li>
      </ol>
    </details>
  </section>
</template>

<style scoped>
section { max-inline-size: var(--measure); display: grid; gap: 1rem; }
h1 { margin: 0; font-size: clamp(1.75rem, 5vw, 2.25rem); }
h2 { margin-block: 1rem 0; font-size: 1.125rem; }
.lead, .label { margin: 0; }
.label { color: var(--text-muted); }
.muted { color: var(--text-muted); font-size: 0.875rem; margin: 0; }
.alert { margin: 0; padding: 0.75rem 1rem; border: 1px solid var(--accent); border-radius: var(--radius); }
.facts { margin: 0; padding-inline-start: 1.25rem; display: grid; gap: 0.25rem; }
button { font: inherit; padding: 0.6rem 1rem; border-radius: var(--radius); border: 1px solid var(--border); background: var(--surface); color: var(--text); cursor: pointer; }
button:disabled { opacity: 0.5; cursor: default; }
button.primary { background: var(--accent); border-color: var(--accent); color: var(--charcoal); font-weight: 600; justify-self: start; }
.progress { display: grid; grid-template-columns: 1fr auto; gap: 0.5rem; align-items: baseline; }
.count { font-family: var(--font-mono); font-size: 0.8125rem; color: var(--text-muted); font-variant-numeric: tabular-nums; }
.bar { grid-column: 1 / -1; block-size: 4px; background: var(--border); border-radius: 2px; overflow: hidden; }
.bar i { display: block; block-size: 100%; background: var(--accent); }
.prompt { font-family: var(--font-sans); font-size: 1.25rem; font-weight: 500; margin: 0.5rem 0 0; outline: none; }
.passage { border-inline-start: 3px solid var(--accent); padding-inline-start: 1rem; display: grid; gap: 0.75rem; }
.passage h2 { margin: 0; font-size: 1.0625rem; outline: none; }
.passage p { margin: 0; line-height: 1.6; }
.options { border: 0; margin: 0; padding: 0; display: grid; gap: 0.5rem; }
.option { display: flex; gap: 0.75rem; align-items: center; padding: 0.75rem 1rem; border: 1px solid var(--border); border-radius: var(--radius); cursor: pointer; }
.option.selected { border-color: var(--accent); }
.option input { accent-color: var(--ember); }
.actions { display: flex; flex-wrap: wrap; gap: 0.75rem; }
.skills { display: grid; grid-template-columns: max-content 1fr; gap: 0.25rem 1.5rem; margin: 0; }
.skills dt { color: var(--text-muted); }
.skills dd { margin: 0; }
.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; inline-size: 100%; font-size: 0.9375rem; }
th, td { text-align: start; padding: 0.5rem 0.75rem 0.5rem 0; border-block-end: 1px solid var(--border); vertical-align: top; }
td { font-variant-numeric: tabular-nums; }
thead th { font-family: var(--font-mono); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted); font-weight: 500; }
a { color: var(--accent-text); }
.review ol { display: grid; gap: 0.75rem; padding-inline-start: 1.25rem; }
.review p { margin: 0; }
.visually-hidden { position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
