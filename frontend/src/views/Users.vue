<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { get, put, session, updateRole } from '../api'

const router = useRouter()

const users = ref([])
const error = ref('')
const saved = ref('')

const load = () => get('/auth/users').then((u) => { users.value = u }).catch((e) => { error.value = e.message })
load()

async function setRole(u, role) {
  error.value = saved.value = ''
  try {
    await put(`/auth/users/${u.id}/role?role=${role}`)
    saved.value = `${u.email} is now ${role}.`
    if (u.email === session.email) {
      updateRole(role)
      if (role !== 'admin') return router.push('/')
    }
  } catch (e) { error.value = e.message }
  await load() // also resets the select if the change was refused
}
</script>

<template>
  <main class="page grid" style="max-width: 720px">
    <div>
      <h1>Users</h1>
      <p class="muted">Anyone can register as an analyst. Promote people here to let them edit projects and import data. The last admin cannot be demoted.</p>
    </div>
    <div v-if="error" class="error" role="alert">{{ error }}</div>
    <div v-if="saved" class="notice" role="status">{{ saved }}</div>
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Email</th><th>Role</th></tr></thead>
        <tbody>
          <tr v-for="u in users" :key="u.id">
            <td>{{ u.email }} <span v-if="u.email === session.email" class="muted small">(you)</span></td>
            <td>
              <select :value="u.role" :aria-label="`Role for ${u.email}`" @change="setRole(u, $event.target.value)">
                <option>analyst</option><option>admin</option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </main>
</template>
