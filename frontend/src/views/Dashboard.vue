<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { download, get, money, pct, compact } from '../api'
import Band from '../components/Band.vue'
import BarChart from '../components/BarChart.vue'
import Filters from '../components/Filters.vue'
import Kpi from '../components/Kpi.vue'
import LineChart from '../components/LineChart.vue'

const filters = reactive({ sector: '', region: '', status: '' })
const kind = ref('delay')
const kpis = ref(null), sectors = ref([]), regions = ref([]), trends = ref([]), atRisk = ref([])
const error = ref('')
const loading = ref(true)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [k, s, r, t, a] = await Promise.all([
      get('/summary/kpis', filters), get('/summary/by-sector', filters), get('/summary/by-region', filters),
      get('/summary/trends', filters), get('/summary/at-risk', { kind: kind.value, limit: 10, sector: filters.sector, region: filters.region }),
    ])
    kpis.value = k; sectors.value = s; regions.value = r; trends.value = t; atRisk.value = a
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
watch([filters, kind], load, { immediate: true })

const SERIES = [{ name: 'Delayed', color: 'var(--series-1)' }, { name: 'Over budget by more than 5%', color: 'var(--series-2)' }]
const sectorRows = computed(() => sectors.value.map((s) => ({ label: s.group, values: [s.delay_rate, s.overrun_rate] })))
const regionRows = computed(() => regions.value.map((s) => ({ label: s.group, values: [s.delay_rate] })))
// Years with only a handful of completed projects give misleading rates, so they are left out.
const trendRows = computed(() => trends.value.filter((t) => t.completed >= 10))
const trendLabels = computed(() => trendRows.value.map((t) => t.group))
const trendSeries = computed(() => [
  { ...SERIES[0], values: trendRows.value.map((t) => t.delay_rate) },
  { ...SERIES[1], values: trendRows.value.map((t) => t.overrun_rate) },
])
const saving = ref('')
async function save(ext) {
  saving.value = ext
  try { await download(`/reports/summary.${ext}`, filters, `project-summary.${ext}`) } catch (e) { error.value = e.message } finally { saving.value = '' }
}
</script>

<template>
  <main class="page grid">
    <div>
      <h1>Portfolio dashboard</h1>
      <p class="muted small">Rates count completed projects only. Data is synthetic: it shows how the system works, not how real projects performed.</p>
    </div>

    <Filters v-model="filters">
      <button :disabled="!!saving" @click="save('xlsx')">{{ saving === 'xlsx' ? 'Preparing…' : 'Download Excel' }}</button>
      <button :disabled="!!saving" @click="save('pdf')">{{ saving === 'pdf' ? 'Preparing…' : 'Download PDF' }}</button>
    </Filters>
    <div v-if="error" class="error" role="alert">{{ error }}</div>

    <section v-if="kpis" class="grid cols-4">
      <Kpi label="Projects" :value="kpis.total_projects.toLocaleString()" :sub="`${kpis.completed_projects} completed · ${kpis.by_status.active || 0} active`" />
      <Kpi label="Total budget" :value="compact(kpis.total_budget)" :sub="money(kpis.total_budget)" />
      <Kpi label="Delay rate" :value="pct(kpis.delay_rate)" :sub="`${kpis.delayed_count} late · avg ${kpis.avg_delay_days ?? 'n/a'} days`" />
      <Kpi label="Overrun rate" :value="pct(kpis.overrun_rate)" :sub="`${kpis.overrun_count} over · avg ${pct(kpis.avg_cost_overrun_pct)}`" />
    </section>

    <section class="grid cols-2">
      <div class="card">
        <h2>Delay and overrun rate by sector</h2>
        <BarChart v-if="sectorRows.length" :rows="sectorRows" :series="SERIES" />
        <div v-else class="empty">No projects match these filters.</div>
      </div>
      <div class="card">
        <h2>Trend by planned start year</h2>
        <p class="muted small" style="margin-top: -8px">Years with fewer than 10 completed projects are left out.</p>
        <LineChart v-if="trendLabels.length" :labels="trendLabels" :series="trendSeries" />
        <div v-else class="empty">No projects match these filters.</div>
      </div>
    </section>

    <section class="grid cols-2">
      <div class="card">
        <h2>Delay rate by region, worst first</h2>
        <BarChart v-if="regionRows.length" :rows="regionRows" :series="[SERIES[0]]" />
        <div v-else class="empty">No projects match these filters.</div>
      </div>
      <div class="card">
        <div class="row" style="justify-content: space-between; align-items: center">
          <h2>Highest-risk unfinished projects</h2>
          <div class="seg" role="group" aria-label="Prediction type">
            <button :aria-pressed="kind === 'delay'" @click="kind = 'delay'">Delay</button>
            <button :aria-pressed="kind === 'cost'" @click="kind = 'cost'">Cost</button>
          </div>
        </div>
        <div v-if="!atRisk.length" class="empty">No predictions yet. Run <code>python score_projects.py</code>.</div>
        <div v-else class="table-wrap">
          <table>
            <thead><tr><th>Project</th><th>Sector</th><th class="num">Score</th><th>Band</th></tr></thead>
            <tbody>
              <tr v-for="p in atRisk" :key="p.project_id">
                <td><router-link :to="`/projects/${p.project_id}`">{{ p.name }}</router-link></td>
                <td>{{ p.sector }}</td>
                <td class="num">{{ (p.score * 100).toFixed(0) }}%</td>
                <td><Band :band="p.band" /></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
    <p v-if="loading" class="muted small">Refreshing…</p>
  </main>
</template>
