<script setup>
defineProps({ tip: Object })
</script>
<template>
  <div v-if="tip" class="tip" :style="{ left: tip.x + 14 + 'px', top: tip.y + 14 + 'px' }">{{ tip.text }}</div>
</template>
