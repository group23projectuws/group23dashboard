<script setup>
// Horizontal bars, one row per group, one bar per series. Values are 0..1 rates.
import { computed, ref } from 'vue'
import Tooltip from './Tooltip.vue'

const props = defineProps({
  rows: Array, // [{ label, values: [number|null, ...] }]
  series: Array, // [{ name, color }]
  max: { type: Number, default: null },
})
const tip = ref(null)
const rowH = computed(() => (props.series.length > 1 ? 34 : 24))
const barH = computed(() => (props.series.length > 1 ? 11 : 12))
const W = 560, left = 110, right = 56
const height = computed(() => props.rows.length * rowH.value + 24)
// Round the axis up to a multiple of 20% so the four tick labels are round numbers.
const top = computed(() => props.max ?? Math.max(0.2, Math.ceil(Math.max(...props.rows.flatMap((r) => r.values.map((v) => v ?? 0))) / 0.2) * 0.2))
const x = (v) => ((v ?? 0) / top.value) * (W - left - right)
const ticks = computed(() => [0, 0.25, 0.5, 0.75, 1].map((f) => f * top.value))
const show = (e, row, s, v) => { tip.value = { x: e.clientX, y: e.clientY, text: `${row.label}\n${s.name}: ${v == null ? 'n/a' : (v * 100).toFixed(1) + '%'}` } }
</script>

<template>
  <div>
    <div v-if="series.length > 1" class="legend">
      <span v-for="s in series" :key="s.name"><span class="swatch" :style="{ background: s.color }" />{{ s.name }}</span>
    </div>
    <svg class="chart" :viewBox="`0 0 ${W} ${height}`" role="img">
      <g v-for="t in ticks" :key="t">
        <line class="grid-line" :x1="left + x(t)" :x2="left + x(t)" y1="0" :y2="height - 18" />
        <text :x="left + x(t)" :y="height - 4" text-anchor="middle">{{ Math.round(t * 100) }}%</text>
      </g>
      <g v-for="(r, i) in rows" :key="r.label" :transform="`translate(0 ${i * rowH + 4})`">
        <text :x="left - 8" :y="rowH / 2 + 3" text-anchor="end">{{ r.label }}</text>
        <g v-for="(v, j) in r.values" :key="j">
          <rect v-if="v != null" :x="left" :y="j * (barH + 2) + 2" :width="Math.max(x(v), 1)" :height="barH" rx="2"
                :fill="series[j].color" @mousemove="show($event, r, series[j], v)" @mouseleave="tip = null" />
          <text :x="left + x(v) + 5" :y="j * (barH + 2) + 2 + barH - 2">{{ v == null ? 'n/a' : (v * 100).toFixed(0) + '%' }}</text>
        </g>
      </g>
    </svg>
    <Tooltip :tip="tip" />
  </div>
</template>
