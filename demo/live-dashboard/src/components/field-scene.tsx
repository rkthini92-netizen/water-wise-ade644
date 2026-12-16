import { useEffect, useRef } from 'react'
import { animate, stagger } from 'animejs'
import { calm } from '@/lib/motion'
import { REFILL_CM, signed, TRIGGER_CM, type Reading } from '@/lib/thingspeak'

// Cross-section of the plot: canal, gate in the bund, flooded field and level tube. 1 cm = 5 units.
const SURFACE = 130
const BOTTOM = 290
const yOf = (cm: number) => SURFACE - Math.max(-30, Math.min(15, cm)) * 5

const PLANTS = [244, 276, 308, 340, 372, 404, 584, 612]
const DROPS = Array.from({ length: 26 }, (_, i) => ({ x: 222 + ((i * 67) % 400), y: (i * 37) % 30 }))

function Mark({ cm, label }: { cm: number; label: string }) {
  return (
    <g>
      <line x1={214} x2={640} y1={yOf(cm)} y2={yOf(cm)} className="stroke-foreground/45" strokeDasharray="3 5" />
      <text x={648} y={yOf(cm) + 4} className="fill-muted-foreground text-[12px]">{label}</text>
    </g>
  )
}

export function FieldScene({ reading }: { reading: Reading }) {
  const root = useRef<SVGSVGElement>(null)
  const level = reading.levelCm ?? 0
  const drawn = useRef({ y: yOf(level) })

  // Water moves to the new level in the field, the soil and the tube together
  useEffect(() => {
    const svg = root.current!
    const place = () => {
      const y = drawn.current.y
      for (const el of svg.querySelectorAll<SVGRectElement>('[data-water]')) {
        el.setAttribute('y', String(y))
        el.setAttribute('height', String(Math.max(0, Number(el.dataset.water) - y)))
      }
      svg.querySelector('[data-readout]')!.setAttribute('transform', `translate(0 ${y})`)
    }
    if (calm) drawn.current.y = yOf(level)
    place()
    if (calm) return
    const a = animate(drawn.current, { y: yOf(level), duration: 1600, ease: 'inOutQuad', onUpdate: place, onComplete: place })
    return () => void a.pause()
  }, [level])

  // Gate plate slides up to open; water then runs through the inlet
  useEffect(() => {
    const svg = root.current!
    const plate = svg.querySelector<SVGElement>('[data-gate]')!
    const flow = svg.querySelector<SVGElement>('[data-flow]')!
    const lift = reading.gateOpen ? -30 : 0
    flow.style.opacity = reading.gateOpen ? '1' : '0'
    if (calm) {
      plate.style.transform = `translateY(${lift}px)`
      return
    }
    const a = [animate(plate, { translateY: lift, duration: 1400, ease: 'inOutCubic' })]
    if (reading.gateOpen) a.push(animate(flow, { strokeDashoffset: [0, -40], duration: 900, loop: true, ease: 'linear' }))
    return () => a.forEach((x) => x.pause())
  }, [reading.gateOpen])

  useEffect(() => {
    if (calm || !reading.raining) return
    const a = animate(root.current!.querySelectorAll('[data-drop]'), {
      translateY: [0, 100],
      opacity: [0, 1, 0],
      duration: 900,
      delay: stagger(70),
      loop: true,
      ease: 'inQuad',
    })
    return () => void a.pause()
  }, [reading.raining])

  useEffect(() => {
    if (calm) return
    const a = animate(root.current!.querySelectorAll('[data-plant]'), {
      rotate: [-2.5, 2.5],
      duration: 2600,
      delay: stagger(180),
      loop: true,
      alternate: true,
      ease: 'inOutSine',
    })
    return () => void a.pause()
  }, [])

  return (
    <svg
      ref={root}
      viewBox="0 0 740 296"
      className="h-auto w-full min-w-[540px]"
      role="img"
      aria-label={`Field cross-section. Water level ${signed(level)} centimetres from the soil surface, gate ${reading.gateOpen ? 'open' : 'shut'}, ${reading.raining ? 'raining' : 'dry'}.`}
    >
      {/* canal */}
      <rect x={0} y={78} width={152} height={BOTTOM - 78} className="fill-water" opacity={0.75} />
      <rect x={0} y={210} width={152} height={BOTTOM - 210} className="fill-soil-deep" />
      <text x={12} y={66} className="fill-muted-foreground text-[12px]">Canal</text>

      {/* soil, darker where it is wet, and standing water above it */}
      <rect x={206} y={SURFACE} width={434} height={BOTTOM - SURFACE} className="fill-soil" />
      <rect x={206} width={434} data-water={BOTTOM} className="fill-soil-deep" opacity={0.6} />
      <rect x={206} width={434} data-water={SURFACE} className="fill-water" opacity={0.6} />

      {PLANTS.map((x) => (
        <g key={x} data-plant style={{ transformBox: 'fill-box', transformOrigin: '50% 100%' }}>
          <path
            d={`M${x} ${SURFACE} q-3 -34 -13 -50 M${x} ${SURFACE} q0 -36 1 -62 M${x} ${SURFACE} q4 -34 14 -48`}
            className="fill-none stroke-crop"
            strokeWidth={2.5}
            strokeLinecap="round"
          />
        </g>
      ))}

      {/* bund, inlet pipe and slide gate */}
      <path d={`M150 ${BOTTOM} V52 Q150 46 156 46 H196 Q204 46 206 54 L214 ${SURFACE} V${BOTTOM} Z`} className="fill-soil-deep" />
      <rect x={146} y={100} width={70} height={22} rx={3} className="fill-background stroke-border" />
      <line data-flow x1={149} x2={214} y1={111} y2={111} className="stroke-water" strokeWidth={14} strokeDasharray="14 6" />
      <g data-gate>
        <rect x={174} y={96} width={9} height={30} rx={2} className="fill-foreground" />
        <rect x={177} y={54} width={3} height={44} className="fill-foreground" />
      </g>
      <text x={178} y={16} textAnchor="middle" className="fill-foreground text-[13px] font-medium">
        Gate {reading.gateOpen ? 'open' : 'shut'}
      </text>

      <Mark cm={REFILL_CM} label="+5 refill to" />
      <Mark cm={0} label="0 soil surface" />
      <Mark cm={TRIGGER_CM} label="−15 gate opens" />

      {/* level tube with the readout */}
      <rect x={440} y={40} width={34} height={240} rx={3} className="fill-background/85 stroke-foreground/60" strokeWidth={1.5} />
      <rect x={443} width={28} data-water={278} className="fill-water" />
      {[150, 170, 190, 210, 230, 250].map((y) => (
        <g key={y} className="fill-foreground/50">
          <circle cx={440} cy={y} r={2} />
          <circle cx={474} cy={y} r={2} />
        </g>
      ))}
      <text x={457} y={28} textAnchor="middle" className="fill-muted-foreground text-[12px]">Level tube</text>
      <g data-readout>
        <path d="M479 0 l9 -6 v12 z" className="fill-foreground" />
        <rect x={487} y={-13} width={78} height={26} rx={5} className="fill-foreground" />
        <text x={526} y={5} textAnchor="middle" className="fill-background text-[14px] font-semibold tabular-nums">
          {signed(level)} cm
        </text>
      </g>

      {reading.raining &&
        DROPS.map((d, i) => (
          <line key={i} data-drop x1={d.x} x2={d.x - 2} y1={d.y} y2={d.y + 11} className="stroke-water" strokeWidth={2} strokeLinecap="round" />
        ))}
    </svg>
  )
}
