export type LayerKey = 'ref' | 'new' | 'diff' | 'trend'
export type Corner = [number, number]
export interface Legend { min: number; max: number; colours: string[] }
export interface Indicator {
  key: string; unit: string; name_de: string; first_year: number; last_year: number
  legend: Record<LayerKey, Legend>; corners: [Corner, Corner, Corner, Corner]
}
export interface Series { unit: string; lat: number; lon: number; years: number[]; values: number[]; ref: number; new: number; diff: number; trend: number }

const BASE: string = import.meta.env.VITE_API ?? ''

async function get<T>(path: string): Promise<T> {
  const r = await fetch(BASE + path)
  if (!r.ok) {
    const body = (await r.json().catch(() => ({}))) as { detail?: unknown }
    throw new Error(typeof body.detail === 'string' ? body.detail : `HTTP ${r.status}`)
  }
  return (await r.json()) as T
}
export const loadIndicators = () => get<Indicator[]>('/indicators')
export const loadSeries = (key: string, lat: number, lon: number) =>
  get<Series>(`/timeseries?indicator=${key}&lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}`)
export const loadRegions = (key: string, layer: LayerKey) => get<GeoJSON.FeatureCollection>(`/regions?indicator=${key}&layer=${layer}`)
export const mapUrl = (key: string, layer: LayerKey) => `${BASE}/maps/${key}/${layer}.png`
