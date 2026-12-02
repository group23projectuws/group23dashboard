<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { session, signOut } from './api'

const router = useRouter()
const loggedIn = computed(() => !!session.token)
const leave = () => { signOut(); router.push('/login') }
function toggleTheme() {
  const root = document.documentElement
  const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches
  root.dataset.theme = dark ? 'light' : 'dark'
}
</script>

<template>
  <header v-if="loggedIn" class="bar">
    <nav class="page nav">
      <strong>Group 23 Analytics</strong>
      <router-link to="/">Dashboard</router-link>
      <router-link to="/projects">Projects</router-link>
      <router-link v-if="session.role === 'admin'" to="/import">Import</router-link>
      <router-link v-if="session.role === 'admin'" to="/users">Users</router-link>
      <span class="spacer" />
      <span class="muted small">{{ session.email }} · {{ session.role }}</span>
      <button @click="toggleTheme" aria-label="Toggle light or dark theme">Theme</button>
      <button @click="leave">Sign out</button>
    </nav>
  </header>
  <router-view />
</template>

<style>
.bar { background: var(--card); border-bottom: 1px solid var(--line); }
.nav { display: flex; align-items: center; gap: 16px; padding-top: 10px; padding-bottom: 10px; flex-wrap: wrap; }
.nav a.router-link-exact-active { font-weight: 650; text-decoration: underline; }
.spacer { flex: 1; }
</style>
