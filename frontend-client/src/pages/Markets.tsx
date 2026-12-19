import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Input, Segmented, Table, Skeleton, Button } from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { SearchOutlined, ArrowRightOutlined, MessageOutlined } from '@ant-design/icons'
import FundCard from '@/components/FundCard'
import Sparkline from '@/components/Sparkline'
import { useFundHistories, useFundReturns } from '@/hooks/useFundHistories'
import { PERIODS, PERIOD_LABELS, type Period } from '@/utils/returns'
import { useCountUp } from '@/hooks/useCountUp'
import { FundIdentity, RiskMeter, DailyChange } from '@/components/FundBits'
import IndexStrip from '@/components/IndexStrip'
import type { Fund, IndexSummary } from '@/types/domain'
import { getProductList, getMarketIndices } from '@/api/product'
import { nav, signedPct, unwrap, dateTime, trendClass } from '@/utils/format'
import { useIsMobile } from '@/hooks/useIsMobile'
import { useAuthStore } from '@/store/auth'
import './Markets.css'

const TYPES = ['All', 'Index', 'Equity', 'Hybrid', 'Bond']

const Ret: React.FC<{ value: number | null | undefined; big?: boolean }> = ({ value, big }) =>
    typeof value === 'number'
        ? <span className={`num ${trendClass(value)}`} style={{ fontWeight: 600, fontSize: big ? 17 : undefined }}>{signedPct(value)}</span>
        : <span className="faint">—</span>

const Markets: React.FC = () => {
    const navigate = useNavigate()
    const isMobile = useIsMobile()
    const loggedIn = useAuthStore(s => !!s.token)
    const [search, setSearch] = useState('')
    const [type, setType] = useState('All')
    const [funds, setFunds] = useState<Fund[]>([])
    const [loading, setLoading] = useState(true)
    const [indices, setIndices] = useState<IndexSummary[]>([])

    useEffect(() => {
        // Market context is optional: if it fails, the page simply shows no index strip.
        getMarketIndices()
            .then(res => { const data = unwrap<IndexSummary[]>(res); if (Array.isArray(data)) setIndices(data) })
            .catch(() => setIndices([]))
        getProductList()
            .then(res => { const data = unwrap<Fund[]>(res); if (Array.isArray(data)) setFunds(data) })
            .catch(err => console.error(err))
            .finally(() => setLoading(false))
    }, [])

    const histories = useFundHistories(funds.map(f => f.code))
    const returns = useFundReturns(funds.map(f => f.code))
    const [period, setPeriod] = useState<Period>('3M')
    const countAnimated = useCountUp(funds.length)

    // Performance ranking for the chosen period, as fund platforms show it.
    const ranking = useMemo(() => funds
        .map(f => ({ fund: f, ret: returns[f.code]?.[period] }))
        .filter((r): r is { fund: Fund; ret: number } => typeof r.ret === 'number')
        .sort((a, b) => b.ret - a.ret)
        .slice(0, 5), [funds, returns, period])
    const maxRet = Math.max(...ranking.map(r => Math.abs(r.ret)), 0.01)

    const filtered = useMemo(() => {
        const q = search.trim().toLowerCase()
        return funds.filter(f => (type === 'All' || f.type === type) &&
            (!q || f.name.toLowerCase().includes(q) || f.code.toLowerCase().includes(q)))
    }, [funds, search, type])

    const stats = useMemo(() => {
        if (!funds.length) return null
        const types = new Set(funds.map(f => f.type)).size
        const yearly = funds.map(f => returns[f.code]?.['1Y']).filter((v): v is number => typeof v === 'number')
        const avg1y = yearly.length ? yearly.reduce((a, b) => a + b, 0) / yearly.length : null
        const asOf = funds.map(f => f.updateTime || '').sort().pop()
        return { types, avg1y, asOf }
    }, [funds, returns])
    const avgAnimated = useCountUp(stats?.avg1y ?? 0)

    const retColumn = (p: Period, title: string): ColumnsType<Fund>[number] => ({
        title, key: p, align: 'right', width: 110,
        render: (_, f) => <Ret value={returns[f.code]?.[p]} />,
        sorter: (a, b) => (returns[a.code]?.[p] ?? -1e9) - (returns[b.code]?.[p] ?? -1e9),
    })

    const columns: ColumnsType<Fund> = [
        {
            title: 'Fund', key: 'fund',
            render: (_, f) => <FundIdentity name={f.name} code={f.code} type={f.type} />,
            sorter: (a, b) => a.name.localeCompare(b.name),
        },
        {
            title: 'Risk', dataIndex: 'riskLevel', width: 140,
            render: (r) => <RiskMeter level={r} />,
            sorter: (a, b) => Number(a.riskLevel) - Number(b.riskLevel),
        },
        {
            title: 'NAV', dataIndex: 'netValue', align: 'right', width: 120,
            render: (v, f) => (
                <div style={{ lineHeight: 1.35 }}>
                    <div className="num" style={{ fontWeight: 600 }}>{nav(v)}</div>
                    <div style={{ fontSize: 12 }}><DailyChange rate={f.dailyGrowthRate} /> <span className="faint">1D</span></div>
                </div>
            ),
            sorter: (a, b) => a.netValue - b.netValue,
        },
        retColumn('1M', '1 month'),
        retColumn('3M', '3 months'),
        retColumn('1Y', '1 year'),
        {
            title: 'Last 30 NAVs', key: 'trend', width: 130, responsive: ['xl'],
            render: (_, f) => <Sparkline values={histories[f.code] || []} width={104} height={30} />,
        },
        {
            key: 'go', width: 56, align: 'right',
            render: () => <ArrowRightOutlined className="row-go" />,
        },
    ]

    return (
        <div className="markets">
            <section className="markets-hero">
                <svg className="hero-art" viewBox="0 0 1200 320" preserveAspectRatio="none" aria-hidden="true">
                    <defs>
                        <linearGradient id="heroFill" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#d9bf8c" stopOpacity="0.18" />
                            <stop offset="100%" stopColor="#d9bf8c" stopOpacity="0" />
                        </linearGradient>
                    </defs>
                    <path d="M0,250 C120,230 180,260 280,215 C380,170 430,205 530,160 C630,115 700,150 800,105 C900,60 980,95 1080,55 C1140,32 1180,40 1200,30 L1200,320 L0,320 Z" fill="url(#heroFill)" />
                    <path d="M0,250 C120,230 180,260 280,215 C380,170 430,205 530,160 C630,115 700,150 800,105 C900,60 980,95 1080,55 C1140,32 1180,40 1200,30" fill="none" stroke="#d9bf8c" strokeOpacity="0.45" strokeWidth="2" />
                    <path d="M0,280 C150,270 230,285 340,255 C450,225 520,250 640,215 C760,180 860,205 980,170 C1080,140 1150,150 1200,135" fill="none" stroke="#ffffff" strokeOpacity="0.12" strokeWidth="1.5" />
                </svg>
                <div className="markets-hero-inner">
                    <div className="hero-copy">
                        <div className="eyebrow">Fund Marketplace</div>
                        <h1>Funds for every goal, with your numbers in one place.</h1>
                        <p>Compare index, equity, hybrid and bond funds, follow your portfolio, and ask our assistant about your account at any time.</p>
                        <div className="hero-actions">
                            {loggedIn ? (
                                <>
                                    <Button type="primary" size="large" onClick={() => navigate('/portfolio')}>View my portfolio</Button>
                                    <Button size="large" ghost icon={<MessageOutlined />} onClick={() => navigate('/chat?topic=general')}>Ask the assistant</Button>
                                </>
                            ) : (
                                <>
                                    <Button type="primary" size="large" onClick={() => navigate('/register')}>Open an account</Button>
                                    <Button size="large" ghost onClick={() => navigate('/login')}>Sign in</Button>
                                </>
                            )}
                        </div>
                    </div>
                    {stats && (
                        <div className="hero-stats">
                            <div className="hero-stat">
                                <span className="label">Funds available</span>
                                <span className="value num">{Math.round(countAnimated)}</span>
                            </div>
                            <div className="hero-stat">
                                <span className="label">Fund types</span>
                                <span className="value num">{stats.types}</span>
                            </div>
                            <div className="hero-stat">
                                <span className="label">Average 1-year return</span>
                                <span className="value num">{stats.avg1y === null ? '—' : signedPct(avgAnimated)}</span>
                            </div>
                            <div className="hero-stat">
                                <span className="label">Prices as of</span>
                                <span className="value small wrap">{stats.asOf ? dateTime(stats.asOf) : '—'}</span>
                                <span className="note plain">Updated after each valuation</span>
                            </div>
                        </div>
                    )}
                </div>
            </section>

            <div className="page">
                <div className="panel ranking-panel">
                    <div className="ranking-head">
                        <div>
                            <h2>Performance ranking</h2>
                            <div className="faint" style={{ fontSize: 12 }}>Top 5 funds by return over {PERIOD_LABELS[period].toLowerCase()}, to the latest NAV</div>
                        </div>
                        <Segmented options={[...PERIODS]} value={period} onChange={v => setPeriod(v as Period)} />
                    </div>
                    {ranking.length ? ranking.map((r, i) => (
                        <button key={r.fund.code} className="rank-row" onClick={() => navigate(`/fund/${r.fund.code}`)}>
                            <span className={`rank-no${i < 3 ? ' top' : ''}`}>{i + 1}</span>
                            <span className="rank-id"><FundIdentity name={r.fund.name} code={r.fund.code} type={r.fund.type} /></span>
                            <span className="rank-bar"><i className={r.ret >= 0 ? 'up-bar' : 'down-bar'} style={{ width: `${Math.max(4, Math.abs(r.ret) / maxRet * 100)}%` }} /></span>
                            <span className="rank-ret"><Ret value={r.ret} big /></span>
                            <span className="num rank-nav faint">{nav(r.fund.netValue)}</span>
                        </button>
                    )) : <div className="empty-note">{loading ? 'Loading…' : 'Not enough price history for this period.'}</div>}
                </div>
                <IndexStrip indices={indices} />
                <div className="panel">
                    <div className="markets-toolbar">
                        <div>
                            <h2>All funds</h2>
                            <div className="faint" style={{ fontSize: 12 }}>{funds.length} funds · click a row for details</div>
                        </div>
                        <div className="markets-filters">
                            <Segmented options={TYPES} value={type} onChange={v => setType(String(v))} />
                            <Input
                                allowClear
                                prefix={<SearchOutlined className="faint" />}
                                placeholder="Search name or code"
                                value={search}
                                onChange={e => setSearch(e.target.value)}
                                style={{ width: isMobile ? '100%' : 240 }}
                            />
                        </div>
                    </div>

                    {isMobile ? (
                        <div style={{ padding: 12 }}>
                            {loading ? <Skeleton active /> : filtered.map(f => (
                                <FundCard key={f.id} fund={f} trend={histories[f.code]} onClick={() => navigate(`/fund/${f.code}`)} />
                            ))}
                            {!loading && !filtered.length && <div className="empty-note">No funds match your search.</div>}
                        </div>
                    ) : (
                        <Table<Fund>
                            rowKey="id"
                            columns={columns}
                            dataSource={filtered}
                            loading={loading}
                            pagination={false}
                            onRow={f => ({ onClick: () => navigate(`/fund/${f.code}`), style: { cursor: 'pointer' } })}
                            locale={{ emptyText: <div className="empty-note">No funds match your search.</div> }}
                        />
                    )}
                </div>
                <p className="disclaimer-note">
                    NAV is the net asset value per share at the last valuation. Daily change compares the latest NAV with the previous one.
                    Recent trend shows the last 30 valuations.
                    Fund information is for illustration on a demonstration platform and is not investment advice.
                </p>
            </div>
        </div>
    )
}

export default Markets
