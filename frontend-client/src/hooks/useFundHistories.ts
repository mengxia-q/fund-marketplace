import { useEffect, useState } from 'react'
import { getProductHistory } from '@/api/product'
import { unwrap } from '@/utils/format'
import { periodReturns, type NavPoint, type Period } from '@/utils/returns'

// NAV history per fund code, shared across pages for the session.
const cache = new Map<string, Promise<NavPoint[]>>()

const loadPoints = (code: string) => {
    if (!cache.has(code)) {
        cache.set(code, getProductHistory(code)
            .then(res => {
                const rows = unwrap<any[]>(res)
                return Array.isArray(rows)
                    ? rows.map(r => ({ date: String(r.valueDate).slice(0, 10), nav: Number(r.netValue) }))
                          .sort((a, b) => a.date.localeCompare(b.date))
                    : []
            })
            .catch(() => { cache.delete(code); return [] }))
    }
    return cache.get(code)!
}

const load = (code: string) => loadPoints(code).then(pts => pts.map(p => p.nav))

/** Period returns in percent (1W ... YTD) of each fund, from its NAV history. */
export const useFundReturns = (codes: string[]) => {
    const [data, setData] = useState<Record<string, Record<Period, number | null>>>({})
    const key = codes.join(',')
    useEffect(() => {
        let alive = true
        Promise.all(codes.map(c => loadPoints(c).then(pts => [c, periodReturns(pts)] as const)))
            .then(entries => { if (alive) setData(Object.fromEntries(entries)) })
        return () => { alive = false }
    }, [key])
    return data
}

/** The last `points` NAV values of each fund (oldest first). */
export const useFundHistories = (codes: string[], points = 30) => {
    const [data, setData] = useState<Record<string, number[]>>({})
    const key = codes.join(',')
    useEffect(() => {
        let alive = true
        Promise.all(codes.map(c => load(c).then(v => [c, v.slice(-points)] as const)))
            .then(entries => { if (alive) setData(Object.fromEntries(entries)) })
        return () => { alive = false }
    }, [key, points])
    return data
}
