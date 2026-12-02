<script setup>
import { REGIONS, SECTORS, STATUSES } from '../api'
const f = defineModel({ type: Object })
</script>
<template>
  <div class="row">
    <label>Sector
      <select v-model="f.sector"><option value="">All</option><option v-for="s in SECTORS" :key="s">{{ s }}</option></select>
    </label>
    <label>Region
      <select v-model="f.region"><option value="">All</option><option v-for="r in REGIONS" :key="r">{{ r }}</option></select>
    </label>
    <label v-if="'status' in f">Status
      <select v-model="f.status"><option value="">All</option><option v-for="s in STATUSES" :key="s">{{ s }}</option></select>
    </label>
    <slot />
  </div>
</template>
