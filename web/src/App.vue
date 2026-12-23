<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import ClimateMap from './ClimateMap.vue'
import SeriesChart from './SeriesChart.vue'
import { loadIndicators, loadSeries, type Indicator, type LayerKey, type Series } from './api'
import { LAYERS, value } from './format'

const all = ref<Indicator[]>([])
const key = ref('')
const layer = ref<LayerKey>('diff')
const place = ref<{ lat: number; lon: number }>()
const series = ref<Series>()
const message = ref('Daten werden geladen ...')
const current = computed(() => all.value.find((i) => i.key === key.value))
const legend = computed(() => current.value?.legend[layer.value])
let request = 0

onMounted(async () => {
  try {
    all.value = await loadIndicators()
    key.value = all.value[0]?.key ?? ''
    message.value = all.value.length ? 'Auf die Karte klicken: Zeitreihe für diesen Ort.' : 'Der Server hat noch keine Daten.'
  } catch {
    message.value = 'Der Server ist nicht erreichbar.'
  }
})
watch([key, place], async () => {
  if (!place.value || !key.value) return
  const id = ++request
  try {
    const s = await loadSeries(key.value, place.value.lat, place.value.lon)
    if (id === request) { series.value = s; message.value = '' }
  } catch {
    if (id === request) { series.value = undefined; message.value = 'Für diesen Ort gibt es keine Daten. Bitte innerhalb Deutschlands klicken.' }
  }
})
</script>

<template>
  <main>
    <aside>
      <h1>Klimaindikatoren für Deutschland</h1>
      <label>Indikator<select v-model="key"><option v-for="i in all" :key="i.key" :value="i.key">{{ i.name_de }}</option></select></label>
      <label>Karte<select v-model="layer"><option v-for="(text, k) in LAYERS" :key="k" :value="k">{{ text }}</option></select></label>
      <div v-if="legend && current" class="legend">
        <div class="bar" :style="{ background: `linear-gradient(to right, ${legend.colours.join(',')})` }" />
        <span>{{ value(legend.min, current.unit) }}</span><span>{{ value(legend.max, current.unit) }}</span>
      </div>
      <p v-if="message" role="status">{{ message }}</p>
      <section v-if="series">
        <h2>{{ series.lat.toFixed(3) }}° N, {{ series.lon.toFixed(3) }}° O</h2>
        <SeriesChart :series="series" />
      </section>
    </aside>
    <ClimateMap v-if="current" :indicator="current" :layer="layer" @pick="(lat, lon) => (place = { lat, lon })" @failed="(m) => (message = m)" />
  </main>
</template>
