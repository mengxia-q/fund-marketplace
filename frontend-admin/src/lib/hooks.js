import { useEffect, useRef, useState } from 'react'
import api, { unwrap } from './api'

// Animates a number towards its target (ease-out), for headline figures.
export const useCountUp = (target, duration = 900) => {
  const [value, setValue] = useState(0)
  const from = useRef(0)
  useEffect(() => {
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    if (reduce || !Number.isFinite(target)) { setValue(target); return }
    const start = performance.now(), begin = from.current
    let raf = 0
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration)
      setValue(begin + (target - begin) * (1 - Math.pow(1 - t, 3)))
      if (t < 1) raf = requestAnimationFrame(tick); else from.current = target
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, duration])
  return value
}

// Last `points` NAV values per fund code (public price history), cached for the session.
const cache = new Map()
const loadHistory = (code) => {
  if (!cache.has(code)) {
    cache.set(code, api.get(`/api/public/product/${code}/history`)
      .then(res => {
        const rows = unwrap(res)
        return Array.isArray(rows) ? [...rows].sort((a, b) => String(a.valueDate).localeCompare(String(b.valueDate))).map(r => Number(r.netValue)) : []
      })
      .catch(() => { cache.delete(code); return [] }))
  }
  return cache.get(code)
}

export const useFundHistories = (codes, points = 30) => {
  const [data, setData] = useState({})
  const key = codes.join(',')
  useEffect(() => {
    let alive = true
    Promise.all(codes.map(c => loadHistory(c).then(v => [c, v.slice(-points)])))
      .then(entries => { if (alive) setData(Object.fromEntries(entries)) })
    return () => { alive = false }
  }, [key, points])
  return data
}
