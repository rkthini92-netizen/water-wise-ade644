import { useEffect, useRef } from 'react'
import { animate } from 'animejs'
import { calm } from '@/lib/motion'

// Counts from the previous value to the new one
export function AnimatedNumber({ value, format }: { value: number; format: (n: number) => string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const state = useRef({ n: 0 })

  useEffect(() => {
    const show = () => {
      if (ref.current) ref.current.textContent = format(state.current.n)
    }
    if (calm) {
      state.current.n = value
      show()
      return
    }
    show()
    const a = animate(state.current, { n: value, duration: 900, ease: 'outExpo', onUpdate: show, onComplete: show })
    return () => void a.pause()
    // format is a fixed formatter per tile
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value])

  return <span ref={ref} className="tabular-nums" />
}
