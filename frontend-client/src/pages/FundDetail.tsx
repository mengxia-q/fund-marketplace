import React, { useEffect, useMemo, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { Breadcrumb, Segmented, Skeleton, Tag, Result, Button } from 'antd'
import { MessageOutlined } from '@ant-design/icons'
import TrendChart from '@/components/TrendChart'
import TradePanel from '@/components/TradePanel'
import { RiskMeter, DailyChange } from '@/components/FundBits'
import { getProductDetail, getProductHistory, getProductByCode } from '@/api/product'
import { getUserHoldings } from '@/api/asset'
import { useAuthStore } from '@/store/auth'
import type { Fund, Asset } from '@/types/domain'
import { nav, money, signedMoney, signedPct, shares, trendClass, riskText, unwrap, dateTime, dateOnly } from '@/utils/format'
import './FundDetail.css'

const PERIODS = ['1M', '3M', '6M', '1Y', 'All']

const FundDetail: React.FC = () => {
    const { id } = useParams()
    const navigate = useNavigate()
    const loggedIn = useAuthStore(s => !!s.token)
    const [fund, setFund] = useState<Fund | null>(null)
    const [history, setHistory] = useState<{ date: string; value: number }[]>([])
    const [period, setPeriod] = useState('1Y')
    const [loading, setLoading] = useState(true)
    const [position, setPosition] = useState<Asset | null>(null)

    useEffect(() => {
        if (!id) return
        setLoading(true)
        const load = /^\d{6}$/.test(id) ? getProductByCode(id) : getProductDetail(id)
        load.then(res => { const d = unwrap<Fund>(res); setFund(d && d.id ? d : null) })
            .catch(() => setFund(null))
            .finally(() => setLoading(false))
    }, [id])

    useEffect(() => {
        if (!fund) return
        getProductHistory(fund.code).then(res => {
            const d = unwrap<any[]>(res)
            if (Array.isArray(d)) {
                setHistory(d.map(i => ({ date: i.valueDate, value: i.netValue }))
                    .sort((a, b) => a.date.localeCompare(b.date)))
            }
        }).catch(() => setHistory([]))
        if (loggedIn) {
            getUserHoldings().then(res => {
                const list = unwrap<Asset[]>(res)
                setPosition(Array.isArray(list) ? list.find(a => a.fundCode === fund.code) ?? null : null)
            }).catch(() => setPosition(null))
        }
    }, [fund, loggedIn])

    const series = useMemo(() => {
        if (period === 'All' || !history.length) return history
        const months = { '1M': 1, '3M': 3, '6M': 6, '1Y': 12 }[period] ?? 3
        // Measured back from the latest NAV date, so a stale feed still shows a full window.
        const end = new Date(history[history.length - 1].date)
        const start = new Date(end)
        start.setMonth(start.getMonth() - months)
        return history.filter(p => new Date(p.date) >= start)
    }, [history, period])

    const periodReturn = series.length > 1 ? (series[series.length - 1].value / series[0].value - 1) * 100 : null

    if (loading) return <div className="page"><Skeleton active paragraph={{ rows: 10 }} /></div>
    if (!fund) return (
        <div className="page">
            <Result status="404" title="Fund not found" subTitle="This fund code does not exist or is no longer offered."
                    extra={<Button type="primary" onClick={() => navigate('/')}>Back to Markets</Button>} />
        </div>
    )

    const lineColor = (periodReturn ?? 0) >= 0 ? '#0f8a5f' : '#c2410c'

    return (
        <div className="page fund-detail">
            <Breadcrumb items={[{ title: <Link to="/">Markets</Link> }, { title: fund.name }]} style={{ marginBottom: 16 }} />

            <div className="fd-head">
                <div>
                    <div className="fd-tags">
                        <Tag bordered={false} className={`fund-type-tag ${fund.type}`}>{fund.type}</Tag>
                        <span className="faint">{fund.code}</span>
                        {fund.status && <Tag bordered={false} color={fund.status === 'TRADING' ? 'green' : 'default'}>{fund.status === 'TRADING' ? 'Open for trading' : fund.status}</Tag>}
                    </div>
                    <h1>{fund.name}</h1>
                    <div className="faint">{fund.issuingCompany || 'Issuer not stated'}</div>
                </div>
                <div className="fd-price">
                    <div className="faint" style={{ fontSize: 12 }}>NAV · {dateOnly(fund.updateTime)}</div>
                    <div className="fd-nav num">{nav(fund.netValue)}</div>
                    <div><DailyChange rate={fund.dailyGrowthRate} strong /> <span className="faint">today</span></div>
                </div>
            </div>

            <div className="fd-grid">
                <div className="fd-main">
                    <div className="panel">
                        <div className="panel-head">
                            <div>
                                <h2>NAV history</h2>
                                {periodReturn !== null && (
                                    <div style={{ fontSize: 13, marginTop: 2 }}>
                                        <span className={`num ${trendClass(periodReturn)}`} style={{ fontWeight: 600 }}>{signedPct(periodReturn)}</span>
                                        <span className="faint"> over {period === 'All' ? 'all available history' : period}</span>
                                    </div>
                                )}
                            </div>
                            <Segmented size="small" options={PERIODS} value={period} onChange={v => setPeriod(String(v))} />
                        </div>
                        <div style={{ padding: '8px 12px 4px' }}>
                            {series.length > 1
                                ? <TrendChart data={series} color={lineColor} height={320} />
                                : <div className="empty-note" style={{ height: 320, display: 'grid', placeItems: 'center' }}>
                                    Not enough NAV history in this period. Try a longer range.</div>}
                        </div>
                    </div>

                    {position && (
                        <div className="panel" style={{ marginTop: 20 }}>
                            <div className="panel-head"><h2>Your position</h2><Link to="/portfolio">View portfolio</Link></div>
                            <div className="fd-facts four">
                                <div><dt>Shares held</dt><dd className="num">{shares(position.totalShares)}</dd></div>
                                <div><dt>Market value</dt><dd className="num">{money(position.currentValue)}</dd></div>
                                <div><dt>Average cost</dt><dd className="num">{position.averageCost ? nav(position.averageCost) : '—'}</dd></div>
                                <div><dt>Profit / loss</dt><dd className={`num ${trendClass(position.totalProfitLoss)}`}>
                                    {signedMoney(position.totalProfitLoss)} ({signedPct(position.profitLossPercentage)})</dd></div>
                            </div>
                        </div>
                    )}

                    <div className="panel" style={{ marginTop: 20 }}>
                        <div className="panel-head"><h2>Key facts</h2></div>
                        <dl className="fd-facts">
                            <div><dt>Fund code</dt><dd>{fund.code}</dd></div>
                            <div><dt>Fund type</dt><dd>{fund.type}</dd></div>
                            <div><dt>Risk level</dt><dd><RiskMeter level={fund.riskLevel} showText={false} /> {riskText(fund.riskLevel)}</dd></div>
                            <div><dt>Issuer</dt><dd>{fund.issuingCompany || '—'}</dd></div>
                            <div><dt>Latest NAV</dt><dd className="num">{nav(fund.netValue)}</dd></div>
                            <div><dt>Valuation time</dt><dd>{dateTime(fund.updateTime)}</dd></div>
                        </dl>
                    </div>
                </div>

                <aside className="fd-side">
                    <TradePanel fund={fund} position={position} />
                    <div className="panel fd-ask">
                        <div className="panel-body">
                            <div className="fd-ask-title"><MessageOutlined /> Questions about this fund?</div>
                            <p>Our assistant can explain the fund's factsheet (fees, minimums, holdings) and your position in it, with sources. It does not give buy or sell recommendations.</p>
                            <Button block onClick={() => navigate(`/chat?topic=fund&code=${fund.code}&name=${encodeURIComponent(fund.name)}`)}>Ask the assistant</Button>
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    )
}

export default FundDetail
