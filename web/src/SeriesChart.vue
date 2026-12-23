<script setup lang="ts">
import { computed } from 'vue'
import type { Series } from './api'
import { linePoints, value } from './format'

const props = defineProps<{ series: Series }>()
const W = 300
const H = 130
const line = computed(() => linePoints(props.series.years, props.series.values, W, H, props.series.unit !== '°C'))
const level = (v: number) => H - ((v - line.value.low) / (line.value.high - line.value.low)) * H
const at = (year: number) => ((year - props.series.years[0]) / (props.series.years[props.series.years.length - 1] - props.series.years[0])) * W
</script>

<template>
  <figure>
    <svg :viewBox="`-34 -8 ${W + 44} ${H + 30}`" role="img" :aria-label="`Jahreswerte ${series.years[0]} bis ${series.years[series.years.length - 1]}`">
      <line x1="0" :x2="W" :y1="H" :y2="H" class="axis" />
      <text x="-6" :y="H + 4" class="end">{{ line.low }}</text>
      <text x="-6" y="4" class="end">{{ line.high }}</text>
      <text x="0" :y="H + 18">{{ series.years[0] }}</text>
      <text :x="W" :y="H + 18" class="end">{{ series.years[series.years.length - 1] }}</text>
      <line :x1="at(1961)" :x2="at(1990)" :y1="level(series.ref)" :y2="level(series.ref)" class="mean" />
      <line :x1="at(1991)" :x2="at(2020)" :y1="level(series.new)" :y2="level(series.new)" class="mean" />
      <polyline :points="line.points" class="line" />
    </svg>
    <dl>
      <dt>1961-1990</dt><dd>{{ value(series.ref, series.unit) }}</dd>
      <dt>1991-2020</dt><dd>{{ value(series.new, series.unit) }}</dd>
      <dt>Änderung</dt><dd>{{ value(series.diff, series.unit, true) }}</dd>
      <dt>Trend pro Jahrzehnt</dt><dd>{{ value(series.trend, series.unit, true) }}</dd>
    </dl>
  </figure>
</template>
