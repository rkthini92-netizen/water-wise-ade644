import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { animate, stagger } from 'animejs'
import { ExternalLink, Moon, Sun } from 'lucide-react'
import { AnimatedNumber } from '@/components/animated-number'
import { EChart } from '@/components/echart'
import { FieldScene } from '@/components/field-scene'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useChannel, useNow } from '@/hooks/use-channel'
import { decisionsOption, deliveredOption, eventsOption, levelOption, type Mode } from '@/lib/charts'
import { calm } from '@/lib/motion'
import { CHANNEL_ID, CHANNEL_URL, clock, DECISIONS, GAP_MS, signed, type Reading } from '@/lib/thingspeak'

const RANGES = { m15: '15 min', m60: '1 hour', all: 'All' }
type Range = keyof typeof RANGES
const RANGE_MS: Record<Range, number> = { m15: 15 * 60_000, m60: 60 * 60_000, all: Infinity }

const TONES = {
  plain: 'bg-muted text-foreground',
  active: 'bg-primary text-primary-foreground',
  alert: 'bg-alert text-alert-foreground',
}

function useMode(): [Mode, () => void] {
  const [mode, setMode] = useState<Mode>(() => (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
  useEffect(() => {
    document.documentElement.classList.toggle('dark', mode === 'dark')
    document.documentElement.style.colorScheme = mode
  }, [mode])
  return [mode, () => setMode((m) => (m === 'dark' ? 'light' : 'dark'))]
}

function ago(ms: number) {
  const s = Math.max(0, Math.round(ms / 1000))
  if (s < 90) return `${s} s ago`
  const m = Math.round(s / 60)
  if (m < 90) return `${m} min ago`
  const h = Math.round(m / 60)
  return h < 36 ? `${h} h ago` : `${Math.round(h / 24)} days ago`
}

interface StatProps {
  label: string
  value: number | null
  format: (n: number) => string
  unit: string
  note: string
}

function Stat({ label, value, format, unit, note }: StatProps) {
  return (
    <div className="flex flex-col gap-1 py-4">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="text-3xl font-semibold tracking-tight">
        {value == null ? '–' : <AnimatedNumber value={value} format={format} />}
        <span className="ml-1.5 text-base font-normal text-muted-foreground">{unit}</span>
      </span>
      <span className="text-sm text-muted-foreground">{note}</span>
    </div>
  )
}

function Panel({ title, description, className, children }: { title: string; description: string; className?: string; children: ReactNode }) {
  return (
    <Card data-enter className={className}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

function Dashboard({ all, mode }: { all: Reading[]; mode: Mode }) {
  const [range, setRange] = useState<Range>('m15')
  const root = useRef<HTMLDivElement>(null)
  const latest = all.at(-1)!
  const decision = DECISIONS[latest.decision ?? 0] ?? DECISIONS[0]
  const Icon = decision.icon

  const shown = useMemo(() => all.filter((r) => r.time >= all.at(-1)!.time - RANGE_MS[range]), [all, range])
  const level = useMemo(() => levelOption(shown, mode), [shown, mode])
  const events = useMemo(() => eventsOption(shown, mode), [shown, mode])
  const delivered = useMemo(() => deliveredOption(shown, mode), [shown, mode])
  const decisions = useMemo(() => decisionsOption(shown, mode), [shown, mode])

  useEffect(() => {
    if (calm) return
    animate(root.current!.querySelectorAll('[data-enter]'), {
      opacity: [0, 1],
      translateY: [18, 0],
      duration: 700,
      delay: stagger(80),
      ease: 'outCubic',
    })
  }, [])

  return (
    <div ref={root} className="grid gap-4 *:min-w-0 lg:grid-cols-12">
      <Card data-enter className="lg:col-span-9">
        <CardHeader>
          <div className="flex items-start gap-3" aria-live="polite">
            <span className={`mt-0.5 grid size-11 shrink-0 place-items-center rounded-lg ${TONES[decision.tone]}`}>
              <Icon className="size-5" />
            </span>
            <div>
              <CardTitle className="text-2xl font-semibold tracking-tight text-balance">{decision.label}</CardTitle>
              <CardDescription>{decision.detail}</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <FieldScene reading={latest} />
        </CardContent>
      </Card>

      <Card data-enter className="lg:col-span-3">
        <CardContent className="grid h-full content-between sm:grid-cols-2 sm:gap-x-6 lg:grid-cols-1">
          <Stat label="Expected level in 48 h" value={latest.projectedCm} format={(n) => signed(n)} unit="cm" note="After forecast rain and crop use" />
          <Stat label="Rain forecast, 48 h" value={latest.forecastMm} format={(n) => n.toFixed(1)} unit="mm" note="Open-Meteo, Muda granary" />
          <Stat label="Soil moisture" value={latest.soilPct} format={(n) => n.toFixed(0)} unit="%" note="Worked out from the level" />
          <Stat label="Water delivered" value={latest.deliveredM3} format={(n) => Math.round(n).toLocaleString('en-GB')} unit="m³" note="Simulated, since the node started" />
        </CardContent>
      </Card>

      <div data-enter className="flex flex-wrap items-center justify-between gap-3 pt-4 lg:col-span-12">
        <h2 className="text-xl font-semibold tracking-tight">History</h2>
        <Tabs value={range} onValueChange={(v) => setRange(v as Range)}>
          <TabsList aria-label="Time range, up to the latest reading">
            {Object.entries(RANGES).map(([k, label]) => (
              <TabsTrigger key={k} value={k}>{label}</TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </div>

      <Panel title="Water level" description="The gate opens when the level is, or will soon be, 15 cm below the soil." className="lg:col-span-12">
        <EChart option={level} height={320} label="Line chart of water level and expected level in 48 hours, in centimetres" />
      </Panel>
      <Panel title="Rain and gate" description="When each one was on." className="lg:col-span-7">
        <EChart option={events} height={170} label="Timeline of when it was raining and when the gate was open" />
      </Panel>
      <Panel title="Decisions" description="Number of readings with each result." className="lg:col-span-5">
        <EChart option={decisions} height={170} label="Bar chart of readings by irrigation decision" />
      </Panel>
      <Panel title="Water delivered" description="Running total. It returns to zero when the node restarts." className="lg:col-span-5">
        <EChart option={delivered} height={300} label="Line chart of total water delivered in cubic metres" />
      </Panel>

      <Panel title="Latest readings" description={`Newest ${Math.min(50, shown.length)} of ${shown.length.toLocaleString('en-GB')} in this time range.`} className="lg:col-span-7">
        <div className="h-[300px] overflow-auto" tabIndex={0} role="region" aria-label="Latest readings">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Time</TableHead>
                <TableHead className="text-right">Level, cm</TableHead>
                <TableHead className="text-right">In 48 h, cm</TableHead>
                <TableHead>Rain</TableHead>
                <TableHead>Gate</TableHead>
                <TableHead>Decision</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shown.slice(-50).reverse().map((r) => (
                <TableRow key={r.id} className="tabular-nums">
                  <TableCell>{clock(r.time, true)}</TableCell>
                  <TableCell className="text-right">{r.levelCm == null ? '–' : signed(r.levelCm)}</TableCell>
                  <TableCell className="text-right">{r.projectedCm == null ? '–' : signed(r.projectedCm)}</TableCell>
                  <TableCell>{r.raining ? 'Wet' : 'Dry'}</TableCell>
                  <TableCell>{r.gateOpen ? 'Open' : 'Shut'}</TableCell>
                  <TableCell>{DECISIONS[r.decision ?? 0]?.label}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Panel>
    </div>
  )
}

export default function App() {
  const { channel, error } = useChannel()
  const now = useNow()
  const [mode, toggleMode] = useMode()
  const last = channel?.readings.at(-1)
  const live = !!last && !error && now - last.time < GAP_MS

  return (
    <div className="mx-auto flex min-h-svh max-w-[1320px] flex-col gap-6 px-4 py-6 sm:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Water Wise</h1>
          <p className="mt-1 text-muted-foreground">
            {channel?.name ?? 'ThingSpeak'}, channel{' '}
            <a href={CHANNEL_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-foreground underline underline-offset-4">
              {channel?.id ?? CHANNEL_ID}
              <ExternalLink className="size-3.5" />
            </a>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {last && <span className="text-sm text-muted-foreground tabular-nums">Last reading {ago(now - last.time)}</span>}
          <Badge variant={live ? 'default' : 'secondary'}>
            <span className={`size-2 rounded-full bg-current ${live ? 'animate-pulse motion-reduce:animate-none' : 'opacity-50'}`} />
            {live ? 'Live' : channel || error ? 'Node offline' : 'Connecting'}
          </Badge>
          <Button variant="outline" size="icon" onClick={toggleMode} aria-label={mode === 'dark' ? 'Use light theme' : 'Use dark theme'}>
            {mode === 'dark' ? <Sun /> : <Moon />}
          </Button>
        </div>
      </header>

      {error && <p role="alert" className="rounded-lg border bg-card px-4 py-3">{error} Trying again every 15 seconds.</p>}
      {last && channel ? (
        <Dashboard all={channel.readings} mode={mode} />
      ) : (
        !error && (
          <p className="grid flex-1 place-items-center text-muted-foreground">
            {channel ? 'This channel has no readings yet. Switch the M5Stick on to start.' : 'Loading readings from ThingSpeak…'}
          </p>
        )
      )}

      <footer className="mt-auto max-w-[85ch] pt-4 text-sm text-muted-foreground">
        Demonstration node: the M5Stick’s tilt stands in for the water level sensor, and its microphone or a button press for the
        rain sensor. Soil moisture, the gate and water delivered are simulated, with 12 seconds counted as one day of irrigation.
      </footer>
    </div>
  )
}
