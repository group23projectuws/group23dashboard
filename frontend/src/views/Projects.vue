<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { compact, get, session } from '../api'
import Filters from '../components/Filters.vue'

const filters = reactive({ sector: '', region: '', status: '' })
const q = ref('')
const sort = ref('id')
const desc = ref(false)
const page = ref(1)
const data = ref({ items: [], total: 0 })
const error = ref('')
const size = 25
const pages = computed(() => Math.max(1, Math.ceil(data.value.total / size)))

async function load() {
  try {
    error.value = ''
    data.value = await get('/projects', { ...filters, q: q.value, sort: sort.value, desc: desc.value, page: page.value, page_size: size })
  } catch (e) { error.value = e.message }
}
let timer
watch([filters, sort, desc], () => { page.value = 1; load() })
watch(q, () => { clearTimeout(timer); timer = setTimeout(() => { page.value = 1; load() }, 250) })
watch(page, load)
load()

function sortBy(col) {
  if (sort.value === col) desc.value = !desc.value
  else { sort.value = col; desc.value = false }
}
const cols = [['name', 'Name'], ['sector', 'Sector'], ['region', 'Region'], ['budget', 'Budget'], ['planned_end', 'Planned end'], ['status', 'Status']]
const arrow = (c) => (sort.value === c ? (desc.value ? ' ▼' : ' ▲') : '')
</script>

<template>
  <main class="page grid">
    <div class="row" style="justify-content: space-between; align-items: center">
      <h1>Projects</h1>
      <router-link v-if="session.role === 'admin'" to="/projects/new"><button class="primary">New project</button></router-link>
    </div>
    <Filters v-model="filters"><label>Search<input v-model="q" placeholder="Project name" /></label></Filters>
    <div v-if="error" class="error" role="alert">{{ error }}</div>
    <div class="card table-wrap">
      <table>
        <thead>
          <tr>
            <th v-for="[c, label] in cols" :key="c" class="sortable" :class="{ num: c === 'budget' }" tabindex="0"
                @click="sortBy(c)" @keydown.enter="sortBy(c)">{{ label }}{{ arrow(c) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in data.items" :key="p.id">
            <td><router-link :to="`/projects/${p.id}`">{{ p.name }}</router-link></td>
            <td>{{ p.sector }}</td><td>{{ p.region }}</td>
            <td class="num">{{ compact(p.budget) }}</td>
            <td>{{ p.planned_end }}</td><td>{{ p.status }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="!data.items.length" class="empty">No projects found.</div>
    </div>
    <div class="row" style="justify-content: space-between; align-items: center">
      <span class="muted small">{{ data.total.toLocaleString() }} projects</span>
      <div class="row" style="align-items: center">
        <button :disabled="page <= 1" @click="page--">Previous</button>
        <span class="small">Page {{ page }} of {{ pages }}</span>
        <button :disabled="page >= pages" @click="page++">Next</button>
      </div>
    </div>
  </main>
</template>
