<script setup>
// Rates (0..1) over ordered x labels, one line per series, with a hover crosshair.
import { computed, ref } from 'vue'
import Tooltip from './Tooltip.vue'

const props = defineProps({ labels: Array, series: Array /* [{ name, color, values }] */ })
const tip = ref(null)
const hover = ref(null)
const W = 560, H = 230, L = 40, R = 16, T = 12, B = 26
const top = computed(() => Math.max(0.1, Math.ceil(Math.max(...props.series.flatMap((s) => s.values.map((v) => v ?? 0)), 0.1) * 10) / 10))
const px = (i) => L + (props.labels.length < 2 ? (W - L - R) / 2 : (i / (props.labels.length - 1)) * (W - L - R))
const py = (v) => T + (1 - v / top.value) * (H - T - B)
const path = (s) => s.values.map((v, i) => (v == null ? null : `${px(i)},${py(v)}`)).filter(Boolean).map((p, i) => (i ? 'L' : 'M') + p).join(' ')
const ticks = computed(() => [0, 0.5, 1].map((f) => f * top.value))
function move(e) {
  const box = e.currentTarget.getBoundingClientRect()
  const sx = ((e.clientX - box.left) / box.width) * W
  const i = Math.min(props.labels.length - 1, Math.max(0, Math.round(((sx - L) / (W - L - R)) * (props.labels.length - 1))))
  hover.value = i
  tip.value = { x: e.clientX, y: e.clientY, text: `${props.labels[i]}\n` + props.series.map((s) => `${s.name}: ${s.values[i] == null ? 'n/a' : (s.values[i] * 100).toFixed(1) + '%'}`).join('\n') }
}
const leave = () => { hover.value = null; tip.value = null }
</script>

<template>
  <div>
    <div class="legend">
      <span v-for="s in series" :key="s.name"><span class="swatch" :style="{ background: s.color }" />{{ s.name }}</span>
    </div>
    <svg class="chart" :viewBox="`0 0 ${W} ${H}`" role="img" @mousemove="move" @mouseleave="leave">
      <g v-for="t in ticks" :key="t">
        <line class="grid-line" :x1="L" :x2="W - R" :y1="py(t)" :y2="py(t)" />
        <text :x="L - 6" :y="py(t) + 4" text-anchor="end">{{ Math.round(t * 100) }}%</text>
      </g>
      <text v-for="(l, i) in labels" :key="l" :x="px(i)" :y="H - 6" text-anchor="middle">{{ l }}</text>
      <line v-if="hover != null" :x1="px(hover)" :x2="px(hover)" :y1="T" :y2="H - B" stroke="var(--text-3)" stroke-dasharray="3 3" />
      <g v-for="s in series" :key="s.name">
        <path :d="path(s)" fill="none" :stroke="s.color" stroke-width="2" stroke-linejoin="round" />
        <template v-for="(v, i) in s.values" :key="i">
          <circle v-if="v != null" :cx="px(i)" :cy="py(v)" :r="hover === i ? 5 : 3.5" :fill="s.color" stroke="var(--card)" stroke-width="2" />
        </template>
      </g>
    </svg>
    <Tooltip :tip="tip" />
  </div>
</template>
