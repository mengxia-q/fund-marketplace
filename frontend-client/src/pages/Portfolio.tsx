import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Table, Skeleton, Button, Empty } from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { MessageOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { getUserHoldings, getUserTotalAsset } from '@/api/asset'
import { getProductList } from '@/api/product'
import { FundIdentity } from '@/components/FundBits'
import Sparkline from '@/components/Sparkline'
import { useFundHistories } from '@/hooks/useFundHistories'
import { useCountUp } from '@/hooks/useCountUp'
import type { Asset, Fund } from '@/types/domain'
import { money, signedMoney, signedPct, shares, nav, trendClass, unwrap, dateTime } from '@/utils/format'
import { useIsMobile } from '@/hooks/useIsMobile'
import './Portfolio.css'

interface Total { totalAssets: number; totalCost: number; totalProfitLoss: number; profitLossPercentage: number; fundCount: number }

const TYPE_COLORS: Record<string, string> = { Index: '#1d4ed8', Equity: '#6d28d9', Hybrid: '#b45309', Bond: '#0f766e', Other: '#8a95a5' }

const Portfolio: React.FC = () => {
    const navigate = useNavigate()
    const isMobile = useIsMobile()
    const [assets, setAssets] = useState<Asset[]>([])
    const [total, setTotal] = useState<Total | null>(null)
    const [funds, setFunds] = useState<Record<string, Fund>>({})
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        Promise.all([getUserHoldings(), getUserTotalAsset(), getProductList().catch(() => [])])
            .then(([h, t, p]) => {
                const list = unwrap<Asset[]>(h)
                setAssets(Array.isArray(list) ? list : [])
                setTotal(unwrap<Total>(t))
                const products = unwrap<Fund[]>(p)
                if (Array.isArray(products)) setFunds(Object.fromEntries(products.map(f => [f.code, f])))
            })
            .catch(err => console.error(err))
            .finally(() => setLoading(false))
    }, [])

    const totalValue = total?.totalAssets ?? assets.reduce((s, a) => s + a.currentValue, 0)
    const totalPL = total?.totalProfitLoss ?? assets.reduce((s, a) => s + a.totalProfitLoss, 0)
    const totalCost = total?.totalCost ?? totalValue - totalPL
    const totalPct = total?.profitLossPercentage ?? (totalCost > 0 ? totalPL / totalCost * 100 : 0)
    const asOf = assets.map(a => a.updateTime || '').sort().pop()

    const histories = useFundHistories(assets.map(a => a.fundCode))
    const valueAnimated = useCountUp(totalValue)
    const plAnimated = useCountUp(totalPL)

    const rows = useMemo(() => [...assets].sort((a, b) => b.currentValue - a.currentValue), [assets])
    const winners = assets.filter(a => a.totalProfitLoss > 0).length

    const byType = useMemo(() => {
        const m: Record<string, number> = {}
        assets.forEach(a => { const t = funds[a.fundCode]?.type ?? 'Other'; m[t] = (m[t] ?? 0) + a.currentValue })
        return Object.entries(m).sort((a, b) => b[1] - a[1])
    }, [assets, funds])

    const donut = {
        tooltip: { trigger: 'item', valueFormatter: (v: number) => money(v), backgroundColor: '#fff', borderColor: '#e3e8ef', textStyle: { color: '#14202e' } },
        series: [{
            type: 'pie', radius: ['62%', '86%'], center: ['50%', '50%'], avoidLabelOverlap: true,
            itemStyle: { borderColor: '#fff', borderWidth: 2 },
            label: { show: false }, labelLine: { show: false },
            data: byType.map(([t, v]) => ({ name: t, value: v, itemStyle: { color: TYPE_COLORS[t] ?? '#8a95a5' } })),
        }],
    }

    const columns: ColumnsType<Asset> = [
        {
            title: 'Fund', key: 'fund',
            render: (_, a) => <FundIdentity name={a.fundName} code={a.fundCode} type={funds[a.fundCode]?.type ?? ''} />,
        },
        { title: 'Shares', dataIndex: 'totalShares', align: 'right', render: v => <span className="num">{shares(v)}</span>, responsive: ['lg'] },
        { title: 'NAV', dataIndex: 'currentNetValue', align: 'right', render: v => <span className="num">{v ? nav(v) : '—'}</span>, responsive: ['lg'] },
        {
            title: 'Market value', dataIndex: 'currentValue', align: 'right',
            render: v => <span className="num" style={{ fontWeight: 600 }}>{money(v)}</span>,
            sorter: (a, b) => a.currentValue - b.currentValue,
        },
        {
            title: 'Recent trend', key: 'trend', responsive: ['lg'],
            render: (_, a) => <Sparkline values={histories[a.fundCode] || []} width={88} height={28} />,
        },
        {
            title: 'Weight', key: 'weight', align: 'right', width: 140,
            render: (_, a) => {
                const w = totalValue ? a.currentValue / totalValue * 100 : 0
                return <div className="weight"><span className="num">{w.toFixed(1)}%</span><i style={{ width: `${Math.min(w * 3, 100)}%` }} /></div>
            },
        },
        {
            title: 'Profit / loss', key: 'pl', align: 'right',
            render: (_, a) => (
                <div className={`num ${trendClass(a.totalProfitLoss)}`} style={{ lineHeight: 1.35 }}>
                    <div style={{ fontWeight: 600 }}>{signedMoney(a.totalProfitLoss)}</div>
                    <div style={{ fontSize: 12 }}>{signedPct(a.profitLossPercentage)}</div>
                </div>
            ),
            sorter: (a, b) => a.totalProfitLoss - b.totalProfitLoss,
        },
    ]

    if (loading) return <div className="page"><Skeleton active paragraph={{ rows: 12 }} /></div>

    return (
        <div className="page portfolio">
            <div className="page-head">
                <div>
                    <h1>Portfolio</h1>
                    <div className="sub">Valued at the latest NAV{asOf ? ` · ${dateTime(asOf)}` : ''}</div>
                </div>
                <Button icon={<MessageOutlined />} onClick={() => navigate('/chat?topic=portfolio')}>
                    Ask about my portfolio
                </Button>
            </div>

            {!assets.length ? (
                <div className="panel" style={{ padding: 48 }}>
                    <Empty description="You don't hold any funds yet.">
                        <Button type="primary" onClick={() => navigate('/')}>Explore funds</Button>
                    </Empty>
                </div>
            ) : (
                <>
                    <div className="kpis">
                        <div className="panel kpi hero">
                            <div className="label">Total value</div>
                            <div className="value">{money(valueAnimated)}</div>
                            <div className="foot">Invested {money(totalCost)}</div>
                        </div>
                        <div className="panel kpi">
                            <div className="label">Total profit / loss</div>
                            <div className={`value ${trendClass(totalPL)}`}>{signedMoney(plAnimated)}</div>
                            <div className="foot">Since purchase</div>
                        </div>
                        <div className="panel kpi">
                            <div className="label">Return</div>
                            <div className={`value ${trendClass(totalPct)}`}>{signedPct(totalPct)}</div>
                            <div className="foot">On amount invested</div>
                        </div>
                        <div className="panel kpi">
                            <div className="label">Holdings</div>
                            <div className="value">{assets.length}</div>
                            <div className="foot">{winners} in profit · {assets.length - winners} at a loss</div>
                        </div>
                    </div>

                    <div className="pf-grid">
                        <div className="panel">
                            <div className="panel-head"><h2>Holdings</h2><span className="faint" style={{ fontSize: 12 }}>{assets.length} funds</span></div>
                            {isMobile ? (
                                <div className="pf-list">
                                    {rows.map(a => (
                                        <div key={a.fundCode} className="pf-item" onClick={() => navigate(`/fund/${a.fundCode}`)}>
                                            <FundIdentity name={a.fundName} code={a.fundCode} type={funds[a.fundCode]?.type ?? ''} />
                                            <div style={{ textAlign: 'right', flexShrink: 0 }}>
                                                <div className="num" style={{ fontWeight: 600 }}>{money(a.currentValue)}</div>
                                                <div className={`num ${trendClass(a.totalProfitLoss)}`} style={{ fontSize: 12 }}>{signedMoney(a.totalProfitLoss)}</div>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <Table<Asset> rowKey="fundCode" columns={columns} dataSource={rows} pagination={false} size="middle"
                                              onRow={a => ({ onClick: () => navigate(`/fund/${a.fundCode}`), style: { cursor: 'pointer' } })} />
                            )}
                        </div>

                        <div className="panel pf-alloc">
                            <div className="panel-head"><h2>Allocation by fund type</h2></div>
                            <div className="panel-body">
                                <div className="donut-wrap">
                                    <ReactECharts option={donut} style={{ height: 220 }} />
                                    <div className="donut-center">
                                        <span className="faint">Total</span>
                                        <b className="num">{money(totalValue, 0)}</b>
                                    </div>
                                </div>
                                <ul className="legend">
                                    {byType.map(([t, v]) => (
                                        <li key={t}>
                                            <span className="sw" style={{ background: TYPE_COLORS[t] ?? '#8a95a5' }} />
                                            <span className="t">{t}</span>
                                            <span className="num muted">{money(v, 0)}</span>
                                            <span className="num pct">{(v / totalValue * 100).toFixed(1)}%</span>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        </div>
                    </div>
                    <p className="disclaimer-note">Profit and loss compare the current market value with the amount you paid, including fees. Values change with each valuation.</p>
                </>
            )}
        </div>
    )
}

export default Portfolio
