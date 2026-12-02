<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login, register } from '../api'

const router = useRouter()
const email = ref('')
const password = ref('')
const creating = ref(false)
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await (creating.value ? register : login)(email.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="page" style="max-width: 420px; padding-top: 72px">
    <h1>Project Analytics</h1>
    <p class="muted">Delay and cost-overrun risk for public infrastructure projects. Demonstration on synthetic data.</p>
    <form class="card grid" @submit.prevent="submit">
      <label>Email<input v-model="email" type="email" autocomplete="username" required /></label>
      <label>Password<input v-model="password" type="password" minlength="8" autocomplete="current-password" required /></label>
      <div v-if="error" class="error" role="alert">{{ error }}</div>
      <button class="primary" :disabled="busy">{{ creating ? 'Create account' : 'Sign in' }}</button>
      <button type="button" @click="creating = !creating">{{ creating ? 'I already have an account' : 'Create an analyst account' }}</button>
    </form>
  </main>
</template>
