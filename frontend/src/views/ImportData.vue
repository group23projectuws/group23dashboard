<script setup>
import { ref } from 'vue'
import { post } from '../api'

const file = ref(null)
const report = ref(null)
const error = ref('')
const busy = ref(false)

async function upload() {
  if (!file.value) return
  busy.value = true
  error.value = ''
  report.value = null
  try {
    const body = new FormData()
    body.append('file', file.value)
    report.value = await post('/import/projects', body)
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
</script>

<template>
  <main class="page grid" style="max-width: 820px">
    <div>
      <h1>Import projects</h1>
      <p class="muted">CSV or Excel (.xlsx), up to 5 MB. Required columns: name, sector, region, budget, planned_start, planned_end. Optional: actual_end, actual_cost, change_orders, funding_delay_days, status.</p>
    </div>
    <form class="card row" @submit.prevent="upload">
      <label>File<input type="file" accept=".csv,.xlsx" @change="file = $event.target.files[0]" /></label>
      <button class="primary" :disabled="!file || busy">{{ busy ? 'Importing…' : 'Import' }}</button>
    </form>
    <div v-if="error" class="error" role="alert">{{ error }}</div>
    <template v-if="report">
      <section class="grid cols-4">
        <div class="card kpi"><div class="label">Rows</div><div class="value">{{ report.total_rows }}</div><div class="sub">{{ report.accepted }} accepted · {{ report.rejected }} rejected</div></div>
        <div class="card kpi"><div class="label">Validity</div><div class="value">{{ report.quality.validity_pct }}%</div></div>
        <div class="card kpi"><div class="label">Completeness</div><div class="value">{{ report.quality.completeness_pct }}%</div></div>
        <div class="card kpi"><div class="label">Consistency</div><div class="value">{{ report.quality.consistency_pct }}%</div></div>
      </section>
      <div v-if="report.rejections.length" class="card table-wrap">
        <h2>Rejected rows</h2>
        <table>
          <thead><tr><th>Row</th><th>Kind</th><th>Reasons</th></tr></thead>
          <tbody><tr v-for="r in report.rejections" :key="r.row"><td>{{ r.row }}</td><td>{{ r.kind }}</td><td>{{ r.reasons.join('; ') }}</td></tr></tbody>
        </table>
      </div>
      <div v-else class="notice">Every row was accepted.</div>
    </template>
  </main>
</template>
