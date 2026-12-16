import type { CustomSeriesRenderItemAPI, CustomSeriesRenderItemParams, EChartsOption } from 'echarts'
import { clock, DECISIONS, GAP_MS, REFILL_CM, signed, TRIGGER_CM, type Reading } from './thingspeak'

// Series colours keep their meaning in both themes (checked for colour-blind separation)
const THEMES = {
  light: { level: '#257de0', projected: '#f47230', gate: '#00b894', rain: '#6a4ce2', ink: '#17231f', muted: '#56655f', grid: '#e1e8e4', surface: '#ffffff' },
  dark: { level: '#338ced', projected: '#e76624', gate: '#00a888', rain: '#9887ef', ink: '#eaf2ee', muted: '#9db0a8', grid: '#253631', surface: '#12211e' },
}
export type Mode = keyof typeof THEMES

const fontFamily = "'Geist Variable', sans-serif"

const base = (mode: Mode) => {
  const t = THEMES[mode]
  return {
    t,
    textStyle: { fontFamily, color: t.muted },
    tooltip: {
      backgroundColor: t.surface,
      borderColor: t.grid,
      padding: [8, 12],
      textStyle: { color: t.ink, fontFamily, fontSize: 13 },
    },
    timeAxis: {
      type: 'time' as const,
      axisLine: { lineStyle: { color: t.grid } },
      axisTick: { show: false },
      splitLine: { show: false },
      axisLabel: { color: t.muted, hideOverlap: true, formatter: (v: number) => clock(v) },
    },
    valueAxis: {
      type: 'value' as const,
      axisLabel: { color: t.muted },
      splitLine: { lineStyle: { color: t.grid } },
      nameTextStyle: { color: t.muted, align: 'left' as const },
    },
  }
}

const timeTitle = (t: number) => `${new Date(t).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}, ${clock(t, true)}`

// [time, value] pairs with a null where the node was silent, so the line breaks instead of guessing
function line(readings: Reading[], pick: (r: Reading) => number | null) {
  const out: [number, number | null][] = []
  readings.forEach((r, i) => {
    const prev = readings[i - 1]
    if (prev && r.time - prev.time > GAP_MS) out.push([prev.time + 1, null])
    out.push([r.time, pick(r)])
  })
  return out
}

export function levelOption(readings: Reading[], mode: Mode): EChartsOption {
  const { t, textStyle, tooltip, timeAxis, valueAxis } = base(mode)
  const mark = (y: number, text: string) => ({ yAxis: y, label: { formatter: text } })
  return {
    textStyle,
    tooltip: {
      ...tooltip,
      trigger: 'axis',
      axisPointer: { lineStyle: { color: t.muted }, label: { formatter: (p) => timeTitle(Number(p.value)) } },
      valueFormatter: (v) => (typeof v === 'number' ? `${signed(v)} cm` : 'no reading'),
    },
    legend: { top: 0, left: 0, icon: 'roundRect', itemWidth: 14, itemHeight: 4, textStyle: { color: t.muted } },
    grid: { top: 36, left: 4, right: 104, bottom: 4, outerBoundsMode: 'same' },
    xAxis: timeAxis,
    yAxis: {
      ...valueAxis,
      name: 'cm from soil surface',
      min: (v) => Math.min(-20, Math.floor(v.min / 10) * 10),
      max: (v) => Math.max(10, Math.ceil(v.max / 10) * 10),
    },
    series: [
      {
        name: 'Water level now',
        type: 'line',
        data: line(readings, (r) => r.levelCm),
        showSymbol: readings.length < 3,
        symbolSize: 8,
        color: t.level,
        lineStyle: { width: 2.5 },
        areaStyle: { color: t.level, opacity: 0.1, origin: 'start' },
        markLine: {
          symbol: 'none',
          silent: true,
          lineStyle: { color: t.muted, type: 'dashed', width: 1 },
          label: { color: t.muted, position: 'end', fontSize: 12 },
          data: [mark(REFILL_CM, '+5 refill to'), mark(0, 'Soil surface'), mark(TRIGGER_CM, '−15 gate opens')],
        },
      },
      {
        name: 'Expected in 48 h',
        type: 'line',
        data: line(readings, (r) => r.projectedCm),
        showSymbol: false,
        color: t.projected,
        lineStyle: { width: 2, type: [6, 4] },
      },
    ],
  }
}

// Stretches of time in which a yes/no field was on: [lane, start, end]
function spans(readings: Reading[], lane: number, on: (r: Reading) => boolean | null) {
  const out: [number, number, number][] = []
  readings.forEach((r, i) => {
    if (!on(r)) return
    const next = readings[i + 1]
    const end = next && next.time - r.time <= GAP_MS ? next.time : r.time + 20_000
    const last = out.at(-1)
    if (last && last[2] === r.time) last[2] = end
    else out.push([lane, r.time, end])
  })
  return out
}

export function eventsOption(readings: Reading[], mode: Mode): EChartsOption {
  const { t, textStyle, tooltip, timeAxis } = base(mode)
  const lanes = ['Raining', 'Gate open']
  const renderItem = (_: CustomSeriesRenderItemParams, api: CustomSeriesRenderItemAPI) => {
    const from = api.coord([api.value(1), api.value(0)])
    const to = api.coord([api.value(2), api.value(0)])
    const height = 22
    return {
      type: 'rect' as const,
      shape: { x: from[0], y: from[1] - height / 2, width: Math.max(4, to[0] - from[0]), height, r: 4 },
      style: { fill: api.visual('color') as string },
    }
  }
  const series = (name: string, color: string, data: [number, number, number][]) => ({
    name,
    color,
    data,
    renderItem,
    type: 'custom' as const,
    encode: { x: [1, 2], y: 0 },
    clip: true,
  })
  return {
    textStyle,
    tooltip: {
      ...tooltip,
      trigger: 'item',
      formatter: (p) => {
        const item = Array.isArray(p) ? p[0] : p
        const [lane, start, end] = item.value as number[]
        const s = Math.round((end - start) / 1000)
        return `<b>${lanes[lane]}</b><br>${clock(start, true)} to ${clock(end, true)} (${s < 60 ? `${s} s` : `${Math.round(s / 60)} min`})`
      },
    },
    grid: { top: 8, left: 4, right: 20, bottom: 4, outerBoundsMode: 'same' },
    xAxis: { ...timeAxis, min: readings[0]?.time, max: (readings.at(-1)?.time ?? 0) + 20_000 },
    yAxis: {
      type: 'category',
      data: lanes,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: true, lineStyle: { color: t.grid } },
      axisLabel: { color: t.ink, fontSize: 13 },
    },
    series: [
      series('Raining', t.rain, spans(readings, 0, (r) => r.raining)),
      series('Gate open', t.gate, spans(readings, 1, (r) => r.gateOpen)),
    ],
  }
}

export function deliveredOption(readings: Reading[], mode: Mode): EChartsOption {
  const { t, textStyle, tooltip, timeAxis, valueAxis } = base(mode)
  return {
    textStyle,
    tooltip: {
      ...tooltip,
      trigger: 'axis',
      axisPointer: { lineStyle: { color: t.muted } },
      valueFormatter: (v) => (typeof v === 'number' ? `${Math.round(v).toLocaleString('en-GB')} m³` : 'no reading'),
    },
    grid: { top: 6, left: 4, right: 20, bottom: 4, outerBoundsMode: 'same' },
    xAxis: timeAxis,
    yAxis: { ...valueAxis, name: 'm³', min: 0, splitNumber: 3 },
    series: [
      {
        name: 'Delivered',
        type: 'line',
        data: line(readings, (r) => r.deliveredM3),
        showSymbol: false,
        color: t.gate,
        lineStyle: { width: 2.5 },
        areaStyle: { opacity: 0.12 },
      },
    ],
  }
}

export function decisionsOption(readings: Reading[], mode: Mode): EChartsOption {
  const { t, textStyle, tooltip } = base(mode)
  const rows = Object.entries(DECISIONS)
    .map(([code, d]) => ({ label: d.label, n: readings.filter((r) => r.decision === Number(code)).length }))
    .filter((r) => r.n > 0)
    .sort((a, b) => a.n - b.n)
  return {
    textStyle,
    tooltip: {
      ...tooltip,
      trigger: 'item',
      formatter: (p) => {
        const item = Array.isArray(p) ? p[0] : p
        return `<b>${item.name}</b><br>${item.value} of ${readings.length} readings`
      },
    },
    grid: { top: 4, left: 4, right: 44, bottom: 4, outerBoundsMode: 'same' },
    xAxis: { type: 'value', show: false },
    yAxis: {
      type: 'category',
      data: rows.map((r) => r.label),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: t.ink, fontSize: 13 },
    },
    series: [
      {
        type: 'bar',
        data: rows.map((r) => r.n),
        color: t.level,
        barWidth: 16,
        itemStyle: { borderRadius: [0, 4, 4, 0] },
        label: { show: true, position: 'right', color: t.ink, fontSize: 13 },
      },
    ],
  }
}
