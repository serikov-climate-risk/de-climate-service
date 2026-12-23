import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import SeriesChart from '../src/SeriesChart.vue'
import { loadSeries } from '../src/api'
import { linePoints, value } from '../src/format'

afterEach(() => vi.unstubAllGlobals())

describe('format', () => {
  it('writes German numbers with sign and unit', () => {
    expect(value(4.675, 'days', true)).toBe('+4,7 Tage')
    expect(value(9.307, '°C')).toBe('9,31 °C')
  })
  it('scales a line to the box', () => {
    const r = linePoints([2000, 2001, 2002], [0, 5, 10], 100, 50, true)
    expect(r).toEqual({ points: '0.0,50.0 50.0,25.0 100.0,0.0', low: 0, high: 10 })
  })
  it('returns no line for a broken series', () => expect(linePoints([2000], [1], 10, 10, true).points).toBe(''))
})

describe('chart', () => {
  it('shows both means and the change', () => {
    const w = mount(SeriesChart, { props: { series: { unit: 'days', lat: 50, lon: 10, years: [1961, 1990, 2020], values: [2, 4, 9], ref: 3, new: 8, diff: 5, trend: 1.2 } } })
    expect(w.text()).toContain('+5,0 Tage')
    expect(w.findAll('.mean')).toHaveLength(2)
  })
})

describe('api', () => {
  it('passes the reason of an error on', async () => {
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify({ detail: 'outside the grid' }), { status: 404 }))
    await expect(loadSeries('hot_days', 60, 10)).rejects.toThrow('outside the grid')
  })
})
