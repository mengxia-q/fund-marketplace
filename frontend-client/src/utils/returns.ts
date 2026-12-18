// Period returns from a NAV history, the way fund platforms rank funds (1W, 1M, 3M, 6M, 1Y, YTD).

export interface NavPoint { date: string; nav: number }  // date as YYYY-MM-DD

export const PERIODS = ['1W', '1M', '3M', '6M', '1Y', 'YTD'] as const
export type Period = typeof PERIODS[number]

export const PERIOD_LABELS: Record<Period, string> = {
    '1W': '1 week', '1M': '1 month', '3M': '3 months', '6M': '6 months', '1Y': '1 year', 'YTD': 'Year to date',
}

const startDate = (latest: string, period: Period): string => {
    const d = new Date(`${latest}T00:00:00Z`)
    if (period === 'YTD') return `${d.getUTCFullYear() - 1}-12-31`
    if (period === '1W') d.setUTCDate(d.getUTCDate() - 7)
    else d.setUTCMonth(d.getUTCMonth() - { '1M': 1, '3M': 3, '6M': 6, '1Y': 12 }[period])
    return d.toISOString().slice(0, 10)
}

/**
 * Return in percent over each period: latest NAV against the last NAV on or before the period's
 * start date. null when the history does not reach back that far.
 */
export const periodReturns = (points: NavPoint[]): Record<Period, number | null> => {
    const sorted = [...points].sort((a, b) => a.date.localeCompare(b.date))
    const out = {} as Record<Period, number | null>
    const last = sorted[sorted.length - 1]
    for (const p of PERIODS) {
        if (!last) { out[p] = null; continue }
        const from = startDate(last.date, p)
        let base: NavPoint | undefined
        for (const pt of sorted) { if (pt.date <= from) base = pt; else break }
        out[p] = base && base.nav ? (last.nav / base.nav - 1) * 100 : null
    }
    return out
}
