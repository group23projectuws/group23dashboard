<script setup>
defineProps({ label: String, value: String, sub: String })
</script>
<template>
  <div class="card kpi">
    <div class="label">{{ label }}</div>
    <div class="value">{{ value }}</div>
    <div class="sub">{{ sub }}</div>
  </div>
</template>
