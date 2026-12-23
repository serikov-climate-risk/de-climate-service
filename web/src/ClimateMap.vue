<script setup lang="ts">
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { loadRegions, mapUrl, type Indicator, type LayerKey } from './api'
import { value } from './format'

const props = defineProps<{ indicator: Indicator; layer: LayerKey }>()
const emit = defineEmits<{ pick: [lat: number, lon: number]; failed: [message: string] }>()
const box = ref<HTMLDivElement>()
let map: maplibregl.Map | undefined
let marker: maplibregl.Marker | undefined
let popup: maplibregl.Popup | undefined
let request = 0

async function show(): Promise<void> {
  if (!map) return
  const id = ++request
  const image = map.getSource('grid') as maplibregl.ImageSource | undefined
  image?.updateImage({ url: mapUrl(props.indicator.key, props.layer), coordinates: props.indicator.corners })
  try {
    const g = await loadRegions(props.indicator.key, props.layer)
    if (id === request) (map.getSource('states') as maplibregl.GeoJSONSource | undefined)?.setData(g)
  } catch (e) {
    emit('failed', (e as Error).message)
  }
}

onMounted(() => {
  if (!box.value) return
  map = new maplibregl.Map({
    container: box.value, bounds: [[5.6, 47.2], [15.3, 55.1]], fitBoundsOptions: { padding: 12 }, maxZoom: 11, dragRotate: false,
    style: { version: 8, sources: {}, layers: [{ id: 'ground', type: 'background', paint: { 'background-color': '#eef0f2' } }] },
    attributionControl: { compact: false, customAttribution: 'Daten: Deutscher Wetterdienst (umgerechnet) | Grenzen: BKG, geoBoundaries' },
  })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
  map.on('load', () => {
    map!.addSource('grid', { type: 'image', url: mapUrl(props.indicator.key, props.layer), coordinates: props.indicator.corners })
    map!.addSource('states', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    map!.addLayer({ id: 'grid', type: 'raster', source: 'grid', paint: { 'raster-fade-duration': 0, 'raster-resampling': 'nearest' } })
    map!.addLayer({ id: 'state-area', type: 'fill', source: 'states', paint: { 'fill-opacity': 0 } })
    map!.addLayer({ id: 'state-line', type: 'line', source: 'states', paint: { 'line-color': '#333', 'line-width': 0.8 } })
    void show()
  })
  popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false })
  map.on('mousemove', 'state-area', (e) => {
    const p = e.features?.[0]?.properties
    if (p && typeof p.value === 'number') popup!.setLngLat(e.lngLat).setText(`${p.name}: ${value(p.value, props.indicator.unit, props.layer === 'diff' || props.layer === 'trend')} (Mittel)`).addTo(map!)
  })
  map.on('mouseleave', 'state-area', () => popup?.remove())
  map.on('click', (e) => {
    marker ??= new maplibregl.Marker({ color: '#17365d' })
    marker.setLngLat(e.lngLat).addTo(map!)
    emit('pick', e.lngLat.lat, e.lngLat.lng)
  })
})
watch(() => [props.indicator.key, props.layer], () => void show())
onBeforeUnmount(() => map?.remove())
</script>

<template><div ref="box" class="map" /></template>
