<script setup lang="ts">
// Placement bank (record 0011, FR-40): items with their counters and review flags, and passages.
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { errorText, get } from '../api'
import type { PlacementBand, PlacementItem, PlacementPassage, PlacementSkill, PlacementStatus } from '../types'

const { t } = useI18n()
const SKILLS: PlacementSkill[] = ['grammar', 'vocabulary', 'reading', 'listening']
const BANDS: PlacementBand[] = ['A2', 'B1', 'B2', 'C1']
const STATUSES: PlacementStatus[] = ['draft', 'approved', 'retired']

const filters = ref({ skill: '', band: '', status: 'approved', flagged: false })
const items = ref<PlacementItem[]>([])
const summary = ref<Record<string, Record<string, Partial<Record<PlacementStatus, number>>>>>({})
const passages = ref<PlacementPassage[]>([])
const error = ref('')
const loading = ref(true)

async function load() {
  error.value = ''
  loading.value = true
  const qs = new URLSearchParams()
  for (const [k, v] of Object.entries(filters.value)) if (v) qs.set(k, String(v))
  try {
    const [list, ps] = await Promise.all([
      get<{ items: PlacementItem[]; summary: typeof summary.value }>(`/placement/items?${qs}`),
      get<PlacementPassage[]>('/placement/passages'),
    ])
    items.value = list.items
    summary.value = list.summary
    passages.value = ps
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)
watch(filters, load, { deep: true })

function pct(n: number, d: number): string {
  return d ? `${Math.round((n / d) * 100)}%` : '—'
}

const skillsInSummary = computed(() => SKILLS.filter((s) => summary.value[s]))
</script>

<template>
  <section>
    <h1>{{ t('admin.placement.heading') }}</h1>
    <p class="muted">{{ t('admin.placement.help') }}</p>
    <p v-if="error" class="alert" role="alert">{{ error }}</p>

    <h2>{{ t('admin.placement.summary') }}</h2>
    <p v-if="!skillsInSummary.length && !loading" class="muted">{{ t('admin.placement.emptyBank') }}</p>
    <div v-else class="table-wrap">
      <table>
        <thead>
          <tr><th>{{ t('admin.placement.skill') }}</th><th v-for="b in BANDS" :key="b">{{ b }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="s in skillsInSummary" :key="s">
            <th scope="row">{{ t(`admin.placement.skills.${s}`) }}</th>
            <td v-for="b in BANDS" :key="b" class="mono">
              {{ summary[s]?.[b]?.approved ?? 0 }}
              <span v-if="summary[s]?.[b]?.draft" class="muted"> +{{ summary[s]?.[b]?.draft }} {{ t('admin.placement.statuses.draft') }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <h2>{{ t('admin.placement.items') }}</h2>
    <div class="row">
      <RouterLink class="btn btn-primary" to="/admin/placement/items/new">{{ t('admin.placement.newItem') }}</RouterLink>
    </div>
    <form class="row filters" @submit.prevent>
      <label>{{ t('admin.placement.skill') }}
        <select v-model="filters.skill">
          <option value="">{{ t('admin.jobs.all') }}</option>
          <option v-for="s in SKILLS" :key="s" :value="s">{{ t(`admin.placement.skills.${s}`) }}</option>
        </select>
      </label>
      <label>{{ t('admin.placement.band') }}
        <select v-model="filters.band">
          <option value="">{{ t('admin.jobs.all') }}</option>
          <option v-for="b in BANDS" :key="b" :value="b">{{ b }}</option>
        </select>
      </label>
      <label>{{ t('admin.placement.status') }}
        <select v-model="filters.status">
          <option value="">{{ t('admin.jobs.all') }}</option>
          <option v-for="s in STATUSES" :key="s" :value="s">{{ t(`admin.placement.statuses.${s}`) }}</option>
        </select>
      </label>
      <label class="check"><input v-model="filters.flagged" type="checkbox" /> {{ t('admin.placement.onlyFlagged') }}</label>
    </form>
    <p v-if="loading" class="muted">{{ t('admin.common.loading') }}</p>
    <div v-else class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{{ t('admin.placement.item') }}</th>
            <th>{{ t('admin.placement.prompt') }}</th>
            <th>{{ t('admin.placement.status') }}</th>
            <th>{{ t('admin.placement.served') }}</th>
            <th>{{ t('admin.placement.answered') }}</th>
            <th>{{ t('admin.placement.correct') }}</th>
            <th>{{ t('admin.placement.skipped') }}</th>
            <th>{{ t('admin.placement.flags') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="i in items" :key="`${i.id}@${i.version}`">
            <td class="mono"><RouterLink :to="`/admin/placement/items/${i.id}`">{{ i.id }}</RouterLink> <span class="muted">v{{ i.version }}</span></td>
            <td lang="en">{{ i.prompt }}</td>
            <td>{{ t(`admin.placement.statuses.${i.status}`) }}</td>
            <td class="mono">{{ i.stats.served }}</td>
            <td class="mono">{{ i.stats.answered }}</td>
            <td class="mono">{{ pct(i.stats.correct, i.stats.answered) }}</td>
            <td class="mono">{{ i.stats.skipped }}</td>
            <td>
              <span v-for="f in i.stats.flags" :key="f" class="flag">{{ t(`admin.placement.flag.${f}`) }}</span>
            </td>
          </tr>
          <tr v-if="!items.length"><td colspan="8" class="muted">{{ t('admin.common.none') }}</td></tr>
        </tbody>
      </table>
    </div>

    <h2>{{ t('admin.placement.passages') }}</h2>
    <div class="row">
      <RouterLink class="btn" to="/admin/placement/passages/new">{{ t('admin.placement.newPassage') }}</RouterLink>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{{ t('admin.placement.passage') }}</th>
            <th>{{ t('admin.placement.band') }}</th>
            <th>{{ t('admin.placement.title') }}</th>
            <th>{{ t('admin.placement.status') }}</th>
            <th>{{ t('admin.placement.approvedItems') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in passages" :key="p.id">
            <td class="mono"><RouterLink :to="`/admin/placement/passages/${p.id}`">{{ p.id }}</RouterLink> <span class="muted">v{{ p.version }}</span></td>
            <td class="mono">{{ p.band }}</td>
            <td lang="en">{{ p.title }}</td>
            <td>{{ t(`admin.placement.statuses.${p.status}`) }}</td>
            <td class="mono">{{ p.approved_items ?? 0 }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.filters { align-items: end; flex-wrap: wrap; margin-block: 1rem; }
.filters label { display: grid; gap: 0.25rem; }
.filters .check { display: flex; gap: 0.5rem; align-items: center; }
.flag { display: inline-block; margin-inline-end: 0.25rem; padding: 0 0.4rem; border: 1px solid var(--accent); border-radius: var(--radius); font-size: 0.75rem; }
</style>
