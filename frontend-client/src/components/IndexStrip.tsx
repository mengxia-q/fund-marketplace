import React from 'react'
import type { IndexSummary } from '@/types/domain'
import { signedPct, trendClass } from '@/utils/format'
import './IndexStrip.css'

const level = (v: number) => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

const Change: React.FC<{ label: string; value?: number }> = ({ label, value }) => (
    <span className="index-change">
        <span className="faint">{label}</span>{' '}
        {typeof value === 'number'
            ? <span className={`num ${trendClass(value)}`}>{signedPct(value)}</span>
            : <span className="faint">—</span>}
    </span>
)

/**
 * Market context above the fund list: the latest daily close of each index. The platform's funds
 * are simulated, so nothing here is compared with them.
 */
const IndexStrip: React.FC<{ indices: IndexSummary[] }> = ({ indices }) => {
    if (!indices.length) return null
    return (
        <section className="index-strip panel" aria-label="Market indices">
            {indices.map(i => (
                <div className="index-tile" key={i.indexCode}>
                    <div className="index-name">{i.name}</div>
                    {i.available && typeof i.latestClose === 'number' ? (
                        <>
                            <div className="index-level">
                                <span className="num">{level(i.latestClose)}</span>
                                <Change label="1D" value={i.changeFromPreviousPct} />
                            </div>
                            <div className="index-meta">
                                <Change label="1M" value={i.oneMonthChangePct} />
                                <Change label="YTD" value={i.yearToDateChangePct} />
                                <span className="faint">Close {i.latestDate}{i.stale ? ' (latest available)' : ''}</span>
                            </div>
                        </>
                    ) : (
                        <div className="index-meta faint">No data loaded</div>
                    )}
                </div>
            ))}
            <p className="index-note faint">
                Daily closes from FRED, Federal Reserve Bank of St. Louis, shown for market context.
                Not real-time. The funds on this platform are simulated and do not track these indices.
            </p>
        </section>
    )
}

export default IndexStrip
