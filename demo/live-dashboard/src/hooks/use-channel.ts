import { useEffect, useState } from 'react'
import { fetchChannel, POLL_MS, type Channel } from '@/lib/thingspeak'

const ALL = 8000 // most entries ThingSpeak returns in one request
const RECENT = 30

// Loads the channel once, then polls for new entries and merges them in
export function useChannel() {
  const [channel, setChannel] = useState<Channel | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const abort = new AbortController()
    let timer = 0
    let current: Channel | null = null

    const load = async () => {
      try {
        let next = await fetchChannel(current ? RECENT : ALL, abort.signal)
        if (current) {
          const known = current.readings.at(-1)?.id ?? 0
          const added = next.lastEntryId - current.lastEntryId
          // negative = the channel was cleared; more than RECENT = this page was asleep
          if (added < 0 || added > RECENT) next = await fetchChannel(ALL, abort.signal)
          else next = { ...next, readings: [...current.readings, ...next.readings.filter((r) => r.id > known)] }
        }
        current = next
        setChannel(next)
        setError(null)
      } catch (e) {
        if (abort.signal.aborted) return
        setError(e instanceof TypeError ? 'Cannot reach ThingSpeak. Check the internet connection.' : (e as Error).message)
      }
      if (!abort.signal.aborted) timer = window.setTimeout(load, POLL_MS)
    }
    load()
    return () => {
      abort.abort()
      clearTimeout(timer)
    }
  }, [])

  return { channel, error }
}

export function useNow(ms = 1000) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), ms)
    return () => clearInterval(t)
  }, [ms])
  return now
}
