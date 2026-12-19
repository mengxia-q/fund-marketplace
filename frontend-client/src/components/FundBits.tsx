import React from 'react'
import { rateToPct, signedPct, trendClass, riskText } from '@/utils/format'

const TYPE_ABBR: Record<string, string> = { Index: 'IDX', Equity: 'EQ', Hybrid: 'HY', Bond: 'BD' }

export const FundIdentity: React.FC<{ name: string; code: string; type: string }> = ({ name, code, type }) => (
    <div className="fund-cell">
        <span className={`fund-mark ${type}`}>{TYPE_ABBR[type] ?? type?.slice(0, 2).toUpperCase()}</span>
        <div style={{ minWidth: 0 }}>
            <div className="name">{name}</div>
            <div className="code">{code} · {type}</div>
        </div>
    </div>
)

export const RiskMeter: React.FC<{ level: number | string; showText?: boolean }> = ({ level, showText = true }) => {
    const n = typeof level === 'number' ? level : Number(String(level).replace(/^R/i, ''))
    return (
        <span className="num" title={riskText(level)}>
            <span className="risk-dots">{[1, 2, 3, 4, 5].map(i => <i key={i} className={i <= n ? 'on' : ''} />)}</span>
            {showText && <span className="muted" style={{ fontSize: 13 }}>R{Number.isFinite(n) ? n : '?'}</span>}
        </span>
    )
}

// Daily change of a fund; rate is a fraction (0.0144 = +1.44%).
export const DailyChange: React.FC<{ rate: number; strong?: boolean }> = ({ rate, strong }) => {
    const pct = rateToPct(rate)
    return <span className={`num ${trendClass(pct)}`} style={{ fontWeight: strong ? 600 : 500 }}>{signedPct(pct)}</span>
}
