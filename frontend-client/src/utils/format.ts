// Display formatting shared by every page: money to the cent with separators, signed P/L,
// percentages, and the platform's 1-5 risk scale.

export const money = (v: number | null | undefined, digits = 2) =>
    `$${Math.abs(v ?? 0).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`

export const signedMoney = (v: number | null | undefined) => `${(v ?? 0) >= 0 ? '+' : '-'}${money(v)}`

// p is already a percentage (3.07 means 3.07%).
export const signedPct = (p: number | null | undefined, digits = 2) =>
    `${(p ?? 0) >= 0 ? '+' : ''}${(p ?? 0).toFixed(digits)}%`

// dailyGrowthRate from the product service is a fraction: -0.028 means -2.80%.
export const rateToPct = (rate: number | null | undefined) => (rate ?? 0) * 100

export const nav = (v: number | null | undefined) => `$${(v ?? 0).toFixed(4)}`

export const shares = (v: number | null | undefined) =>
    (v ?? 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 4 })

export const RISK_LABELS: Record<number, string> = {
    1: 'Conservative', 2: 'Moderately conservative', 3: 'Balanced', 4: 'Growth', 5: 'Aggressive',
}

export const riskText = (level: number | string | null | undefined) => {
    if (level === null || level === undefined || level === '') return '—'
    const n = typeof level === 'number' ? level : Number(String(level).replace(/^R/i, ''))
    return Number.isFinite(n) && RISK_LABELS[n] ? `R${n} · ${RISK_LABELS[n]}` : String(level)
}

export const trendClass = (v: number | null | undefined) => ((v ?? 0) > 0 ? 'up' : (v ?? 0) < 0 ? 'down' : 'flat')

export const dateTime = (s: string | null | undefined) => {
    if (!s) return '—'
    const d = new Date(s)
    return Number.isNaN(d.getTime()) ? s : d.toLocaleString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export const dateOnly = (s: string | null | undefined) => {
    if (!s) return '—'
    const d = new Date(s)
    return Number.isNaN(d.getTime()) ? s : d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
}

// The backend sometimes wraps results as {code: 200, data}, sometimes returns them directly.
export const unwrap = <T = any>(res: any): T => (res && typeof res === 'object' && 'code' in res && 'data' in res ? res.data : res)
