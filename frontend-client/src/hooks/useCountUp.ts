import { useEffect, useRef, useState } from 'react'

// Animates a number from its previous value to the new one (ease-out), for headline figures.
export const useCountUp = (target: number, duration = 900) => {
    const [value, setValue] = useState(0)
    const from = useRef(0)
    useEffect(() => {
        const reduce = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
        if (reduce || !Number.isFinite(target)) { setValue(target); return }
        const start = performance.now()
        const begin = from.current
        let raf = 0
        const tick = (now: number) => {
            const t = Math.min(1, (now - start) / duration)
            const eased = 1 - Math.pow(1 - t, 3)
            setValue(begin + (target - begin) * eased)
            if (t < 1) raf = requestAnimationFrame(tick)
            else from.current = target
        }
        raf = requestAnimationFrame(tick)
        return () => cancelAnimationFrame(raf)
    }, [target, duration])
    return value
}
