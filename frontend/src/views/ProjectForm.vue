<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { get, post, put, REGIONS, SECTORS, STATUSES } from '../api'

const props = defineProps({ id: String })
const router = useRouter()
const editing = computed(() => !!props.id)
const form = reactive({
  name: '', sector: 'road', region: REGIONS[0], budget: 0, planned_start: '', planned_end: '',
  change_orders: 0, funding_delay_days: 0, status: 'planned', actual_end: '', actual_cost: '',
})
const error = ref('')
const busy = ref(false)

if (editing.value) {
  get(`/projects/${props.id}`).then((p) => {
    for (const k of Object.keys(form)) form[k] = p[k] ?? ''
  }).catch((e) => { error.value = e.message })
}

async function submit() {
  error.value = ''
  busy.value = true
  // Empty optional fields are sent as null so the API treats them as unset.
  const body = { ...form, actual_end: form.actual_end || null, actual_cost: form.actual_cost === '' ? null : Number(form.actual_cost) }
  try {
    const saved = editing.value ? await put(`/projects/${props.id}`, body) : await post('/projects', body)
    router.push(`/projects/${saved.id}`)
  } catch (e) {
    error.value = e.status === 409 ? 'A project with the same name, region and planned start already exists.' : e.message
  } finally { busy.value = false }
}
</script>

<template>
  <main class="page grid" style="max-width: 760px">
    <router-link :to="editing ? `/projects/${id}` : '/projects'">← Back</router-link>
    <h1>{{ editing ? 'Edit project' : 'New project' }}</h1>
    <form class="card grid cols-2" @submit.prevent="submit">
      <label style="grid-column: 1 / -1">Name<input v-model="form.name" required maxlength="255" /></label>
      <label>Sector<select v-model="form.sector"><option v-for="s in SECTORS" :key="s">{{ s }}</option></select></label>
      <label>Region<select v-model="form.region"><option v-for="r in REGIONS" :key="r">{{ r }}</option></select></label>
      <label>Budget<input v-model.number="form.budget" type="number" min="0" step="1000" required /></label>
      <label>Status<select v-model="form.status"><option v-for="s in STATUSES" :key="s">{{ s }}</option></select></label>
      <label>Planned start<input v-model="form.planned_start" type="date" required /></label>
      <label>Planned end<input v-model="form.planned_end" type="date" required /></label>
      <label>Change orders<input v-model.number="form.change_orders" type="number" min="0" /></label>
      <label>Funding delay (days)<input v-model.number="form.funding_delay_days" type="number" min="0" /></label>
      <label>Actual end <span class="muted">(completed projects)</span><input v-model="form.actual_end" type="date" /></label>
      <label>Actual cost <span class="muted">(completed projects)</span><input v-model="form.actual_cost" type="number" min="0" step="1000" /></label>
      <div v-if="error" class="error" role="alert" style="grid-column: 1 / -1">{{ error }}</div>
      <div class="row" style="grid-column: 1 / -1">
        <button class="primary" :disabled="busy">{{ busy ? 'Saving…' : 'Save' }}</button>
        <router-link :to="editing ? `/projects/${id}` : '/projects'"><button type="button">Cancel</button></router-link>
      </div>
    </form>
  </main>
</template>
