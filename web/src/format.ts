import type { LayerKey } from './api'

export const LAYERS: Record<LayerKey, string> = {
  ref: 'Mittel 1961-1990', new: 'Mittel 1991-2020', diff: 'Änderung zwischen den Zeiträumen', trend: 'Trend pro Jahrzehnt',
}
const UNITS: Record<string, string> = { days: 'Tage' }

export function value(x: number, unit: string, signed = false): string {
  const digits = unit === '°C' ? 2 : unit === 'mm' ? 0 : 1
  const n = new Intl.NumberFormat('de-DE', { minimumFractionDigits: digits, maximumFractionDigits: digits, signDisplay: signed ? 'exceptZero' : 'auto' }).format(x)
  return `${n} ${UNITS[unit] ?? unit}`
}

/** Points of an SVG polyline; the lower end of the axis is zero for counts and the minimum for temperature. */
export function linePoints(years: number[], values: number[], width: number, height: number, fromZero: boolean): { points: string; low: number; high: number } {
  if (years.length < 2 || years.length !== values.length) return { points: '', low: 0, high: 0 }
  const low = fromZero ? 0 : Math.floor(Math.min(...values))
  const high = Math.max(Math.ceil(Math.max(...values)), low + 1)
  const span = years[years.length - 1] - years[0]
  const points = years.map((y, i) => `${(((y - years[0]) / span) * width).toFixed(1)},${(height - ((values[i] - low) / (high - low)) * height).toFixed(1)}`).join(' ')
  return { points, low, high }
}
