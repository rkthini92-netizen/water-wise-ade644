import { CircleCheck, CloudRain, Droplets, OctagonAlert, TriangleAlert, WifiOff, type LucideIcon } from 'lucide-react'

// Default channel: GroupK Water Wise. Another public channel can be opened with ?channel=ID
export const CHANNEL_ID = new URLSearchParams(location.search).get('channel')?.match(/^\d+$/)?.[0] ?? '3621155'
export const CHANNEL_URL = `https://thingspeak.mathworks.com/channels/${CHANNEL_ID}`

export const POLL_MS = 15_000 // the node uploads every 20 s
export const GAP_MS = 90_000 // longer silence than this = node was off, so charts show a break
export const TRIGGER_CM = -15
export const REFILL_CM = 5

export interface Reading {
  id: number
  time: number
  levelCm: number | null
  soilPct: number | null
  raining: boolean | null
  gateOpen: boolean | null
  deliveredM3: number | null
  forecastMm: number | null
  projectedCm: number | null
  decision: number | null
}

export interface Channel {
  id: number
  name: string
  lastEntryId: number
  readings: Reading[]
}

type RawFeed = { created_at: string; entry_id: number } & Record<`field${number}`, string | null>

const num = (v: string | null | undefined, by = 1) => {
  const n = v == null || v.trim() === '' ? NaN : Number(v)
  return Number.isFinite(n) ? n / by : null
}
const flag = (v: string | null) => {
  const n = num(v)
  return n == null ? null : n === 1
}

export async function fetchChannel(results: number, signal: AbortSignal): Promise<Channel> {
  const url = `https://api.thingspeak.com/channels/${CHANNEL_ID}/feeds.json?results=${results}`
  const res = await fetch(url, { signal, cache: 'no-store' })
  if (!res.ok) {
    throw new Error(
      res.status === 400 || res.status === 404
        ? `Channel ${CHANNEL_ID} is private or does not exist. Make it public under Sharing in ThingSpeak.`
        : `ThingSpeak answered with error ${res.status}.`,
    )
  }
  const { channel, feeds } = (await res.json()) as {
    channel: { id: number; name: string; last_entry_id: number | null }
    feeds: RawFeed[]
  }
  return {
    id: channel.id,
    name: channel.name,
    lastEntryId: channel.last_entry_id ?? 0,
    readings: feeds
      .map((f) => ({
        id: f.entry_id,
        time: Date.parse(f.created_at),
        levelCm: num(f.field1, 10),
        soilPct: num(f.field2),
        raining: flag(f.field3),
        gateOpen: flag(f.field4),
        deliveredM3: num(f.field5, 1000),
        forecastMm: num(f.field6),
        projectedCm: num(f.field7, 10),
        decision: num(f.field8),
      }))
      .filter((r) => r.levelCm != null), // skips key-check entries without a level
  }
}

interface Decision {
  label: string
  detail: string
  icon: LucideIcon
  tone: 'plain' | 'active' | 'alert'
}

// Decision codes sent by the node in field 8
export const DECISIONS: Record<number, Decision> = {
  0: { label: 'No action needed', detail: 'The water level is fine for the next 48 hours.', icon: CircleCheck, tone: 'plain' },
  1: { label: 'Irrigating', detail: 'The gate is open until the water reaches 5 cm.', icon: Droplets, tone: 'active' },
  2: { label: 'Skipped for rain', detail: 'Rain is falling or forecast, so the gate stays shut.', icon: CloudRain, tone: 'plain' },
  3: { label: 'Gate was open too long', detail: 'Shut for safety. Clears once the level reaches 5 cm.', icon: TriangleAlert, tone: 'alert' },
  4: { label: 'Water at the bund limit', detail: 'The field is full, so the gate stays shut.', icon: OctagonAlert, tone: 'alert' },
  5: { label: 'Level sensor fault', detail: 'No level reading, so the gate stays shut.', icon: WifiOff, tone: 'alert' },
}

export const clock = (t: number, seconds = false) =>
  new Date(t).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', ...(seconds && { second: '2-digit' }) })

export const signed = (n: number, digits = 1) => {
  const s = Math.abs(n).toFixed(digits)
  return Number(s) === 0 ? s : `${n < 0 ? '−' : '+'}${s}`
}
