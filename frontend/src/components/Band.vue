<script setup>
defineProps({ band: String })
</script>
<template><span class="badge" :class="band">{{ band }}</span></template>
