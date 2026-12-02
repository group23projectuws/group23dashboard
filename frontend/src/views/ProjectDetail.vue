<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { del, get, money, pct, post, session } from '../api'
import Band from '../components/Band.vue'

const props = defineProps({ id: String })
const router = useRouter()
const project = ref(null)
const preds = reactive({ delay: null, cost: null })
const error = ref('')
const scenario = reactive({ change_orders: 0, funding_delay_days: 0, budget: 0 })
const result = ref(null)
const scenarioError = ref('')

async function load() {
  try {
    project.value = await get(`/projects/${props.id}`)
    Object.assign(scenario, { change_orders: project.value.change_orders, funding_delay_days: project.value.funding_delay_days, budget: project.value.budget })
    for (const k of ['delay', 'cost']) preds[k] = await get(`/predictions/${k}/${props.id}`).catch(() => null)
  } catch (e) { error.value = e.message }
}
load()

async function remove() {
  if (!confirm(`Delete "${project.value.name}"? This also deletes its predictions and cannot be undone.`)) return
  try { await del(`/projects/${props.id}`); router.push('/projects') } catch (e) { error.value = e.message }
}
const finished = computed(() => project.value?.status === 'completed')
async function run() {
  scenarioError.value = ''
  try { result.value = await post('/scenarios/cost', { project_id: Number(props.id), ...scenario }) } catch (e) { scenarioError.value = e.message }
}
const label = { change_orders: 'Change orders', funding_delay_days: 'Funding delay', budget: 'Budget', sector: 'Sector', region: 'Region', duration_days: 'Planned duration', log_budget: 'Budget' }
</script>

<template>
  <main class="page grid">
    <router-link to="/projects">← Projects</router-link>
    <div v-if="error" class="error" role="alert">{{ error }}</div>
    <template v-if="project">
      <div>
        <h1>{{ project.name }}</h1>
        <p class="muted">{{ project.sector }} · {{ project.region }} · {{ project.status }}</p>
        <div v-if="session.role === 'admin'" class="row">
          <router-link :to="`/projects/${id}/edit`"><button>Edit</button></router-link>
          <button @click="remove">Delete</button>
        </div>
      </div>

      <section class="grid cols-2">
        <div class="card">
          <h2>Details</h2>
          <table>
            <tbody>
              <tr><th>Budget</th><td class="num">{{ money(project.budget) }}</td></tr>
              <tr><th>Planned</th><td class="num">{{ project.planned_start }} to {{ project.planned_end }}</td></tr>
              <tr><th>Change orders</th><td class="num">{{ project.change_orders }}</td></tr>
              <tr><th>Funding delay</th><td class="num">{{ project.funding_delay_days }} days</td></tr>
              <template v-if="finished">
                <tr><th>Actual end</th><td class="num">{{ project.actual_end }} ({{ project.delay_days > 0 ? project.delay_days + ' days late' : Math.abs(project.delay_days) + ' days early' }})</td></tr>
                <tr><th>Actual cost</th><td class="num">{{ money(project.actual_cost) }} ({{ pct(project.cost_overrun_pct) }})</td></tr>
              </template>
            </tbody>
          </table>
        </div>

        <div class="card">
          <h2>Risk predictions</h2>
          <p v-if="finished" class="muted">This project is finished, so it has outcomes instead of predictions.</p>
          <p v-else-if="!preds.delay && !preds.cost" class="muted">No predictions yet.</p>
          <template v-for="k in ['delay', 'cost']" :key="k">
            <div v-if="preds[k]" style="margin-bottom: 14px">
              <div class="row" style="align-items: center">
                <strong>{{ k === 'delay' ? 'Delay risk' : 'Cost overrun risk' }}</strong>
                <Band :band="preds[k].band" />
                <span class="muted small">{{ (preds[k].score * 100).toFixed(0) }}% · {{ preds[k].model_version }}</span>
              </div>
              <ul class="small" style="margin: 6px 0 0; padding-left: 18px">
                <li v-for="r in preds[k].reasons" :key="r.feature">
                  {{ label[r.feature] || r.feature }}: {{ r.impact > 0 ? 'pushes risk up' : 'pushes risk down' }}
                </li>
              </ul>
            </div>
          </template>
        </div>
      </section>

      <section v-if="!finished" class="card">
        <h2>What-if: cost</h2>
        <p class="muted small">Change the inputs and see the predicted cost risk. This is an estimate from synthetic data.</p>
        <form class="row" @submit.prevent="run">
          <label>Change orders<input v-model.number="scenario.change_orders" type="number" min="0" /></label>
          <label>Funding delay (days)<input v-model.number="scenario.funding_delay_days" type="number" min="0" /></label>
          <label>Budget<input v-model.number="scenario.budget" type="number" min="0" step="1000" /></label>
          <button class="primary">Predict</button>
        </form>
        <div v-if="scenarioError" class="error" role="alert" style="margin-top: 10px">{{ scenarioError }}</div>
        <div v-if="result" class="row" style="margin-top: 14px; align-items: center">
          <Band :band="result.band" />
          <span>{{ (result.score * 100).toFixed(0) }}% chance of more than 5% over budget</span>
          <span class="muted">· expected overrun {{ pct(result.expected_overrun_pct) }} · expected cost {{ money(result.expected_cost) }}</span>
        </div>
      </section>
    </template>
  </main>
</template>
