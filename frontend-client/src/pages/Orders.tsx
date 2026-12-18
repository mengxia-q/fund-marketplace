import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Table, Segmented, Tag, Skeleton, Button } from 'antd'
import { MessageOutlined } from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import type { Fund } from '@/types/domain'
import { getOrderList } from '@/api/order'
import { getProductList } from '@/api/product'
import { money, shares, nav, unwrap, dateTime } from '@/utils/format'
import { useIsMobile } from '@/hooks/useIsMobile'

interface OrderRow {
    id: string
    fundCode: string
    fundName: string
    side: 'BUY' | 'SELL'
    amount?: number
    shares?: number
    price?: number
    confirmedAmount?: number
    status: string
    createTime: string
}

const STATUS: Record<string, { label: string; color: string }> = {
    CONFIRMED: { label: 'Confirmed', color: 'green' },
    FILLED: { label: 'Confirmed', color: 'green' },
    PENDING: { label: 'Pending', color: 'processing' },
    FAILED: { label: 'Failed', color: 'error' },
    CANCELLED: { label: 'Cancelled', color: 'default' },
}

const FILTERS = ['All', 'Pending', 'Confirmed', 'Failed / cancelled']

const Orders: React.FC = () => {
    const navigate = useNavigate()
    const isMobile = useIsMobile()
    const [orders, setOrders] = useState<OrderRow[]>([])
    const [loading, setLoading] = useState(true)
    const [filter, setFilter] = useState('All')

    useEffect(() => {
        Promise.all([getOrderList(), getProductList().catch(() => [])])
            .then(([o, p]) => {
                const products = unwrap<Fund[]>(p)
                const names: Record<string, string> = Array.isArray(products) ? Object.fromEntries(products.map(f => [f.code, f.name])) : {}
                const list = unwrap<any[]>(o)
                setOrders((Array.isArray(list) ? list : []).map(i => ({
                    id: i.id,
                    fundCode: i.fundCode,
                    fundName: i.fundName || names[i.fundCode] || `Fund ${i.fundCode}`,
                    side: (i.transactionType === 0 ? 'BUY' : 'SELL') as OrderRow['side'],
                    amount: i.amount,
                    shares: i.shares,
                    price: i.transactionPrice,
                    confirmedAmount: i.confirmedAmount,
                    status: i.status,
                    createTime: i.createTime,
                })).sort((a, b) => (b.createTime || '').localeCompare(a.createTime || '')))
            })
            .catch(err => console.error(err))
            .finally(() => setLoading(false))
    }, [])

    const filtered = useMemo(() => orders.filter(o => {
        if (filter === 'Pending') return o.status === 'PENDING'
        if (filter === 'Confirmed') return o.status === 'CONFIRMED' || o.status === 'FILLED'
        if (filter === 'Failed / cancelled') return o.status === 'FAILED' || o.status === 'CANCELLED'
        return true
    }), [orders, filter])

    const bought = orders.filter(o => o.side === 'BUY' && o.status !== 'FAILED' && o.status !== 'CANCELLED').reduce((s, o) => s + (o.confirmedAmount ?? o.amount ?? 0), 0)
    const sold = orders.filter(o => o.side === 'SELL' && o.status !== 'FAILED' && o.status !== 'CANCELLED').reduce((s, o) => s + (o.confirmedAmount ?? 0), 0)
    const pending = orders.filter(o => o.status === 'PENDING').length

    const columns: ColumnsType<OrderRow> = [
        { title: 'Date', dataIndex: 'createTime', width: 190, render: v => <span className="muted">{dateTime(v)}</span> },
        {
            title: 'Fund', key: 'fund',
            render: (_, o) => <a onClick={() => navigate(`/fund/${o.fundCode}`)} style={{ fontWeight: 600, color: 'var(--text)' }}>
                {o.fundName}<div className="faint" style={{ fontSize: 12, fontWeight: 400 }}>{o.fundCode}</div></a>,
        },
        {
            title: 'Side', dataIndex: 'side', width: 90,
            render: v => <Tag bordered={false} color={v === 'BUY' ? 'blue' : 'orange'}>{v === 'BUY' ? 'Buy' : 'Sell'}</Tag>,
        },
        { title: 'Shares', dataIndex: 'shares', align: 'right', render: v => <span className="num">{v ? shares(v) : '—'}</span> },
        { title: 'Price', dataIndex: 'price', align: 'right', render: v => <span className="num muted">{v ? nav(v) : '—'}</span>, responsive: ['lg'] },
        {
            title: 'Amount', key: 'amt', align: 'right',
            render: (_, o) => <span className="num" style={{ fontWeight: 600 }}>{(o.confirmedAmount ?? o.amount) ? money(o.confirmedAmount ?? o.amount) : '—'}</span>,
        },
        {
            title: 'Status', dataIndex: 'status', width: 120,
            render: v => <Tag bordered={false} color={STATUS[v]?.color ?? 'default'}>{STATUS[v]?.label ?? v}</Tag>,
        },
    ]

    if (loading) return <div className="page"><Skeleton active paragraph={{ rows: 10 }} /></div>

    return (
        <div className="page">
            <div className="page-head">
                <div>
                    <h1>Orders</h1>
                    <div className="sub">Your purchases and redemptions. Orders are priced at the next NAV, not the one shown when you order.</div>
                </div>
                <Button icon={<MessageOutlined />} onClick={() => navigate('/chat?topic=orders')}>Ask about my orders</Button>
            </div>

            <div className="kpis" style={{ gridTemplateColumns: isMobile ? 'repeat(2, 1fr)' : 'repeat(3, 1fr)' }}>
                <div className="panel kpi"><div className="label">Total bought</div><div className="value">{money(bought)}</div><div className="foot">{orders.filter(o => o.side === 'BUY').length} buy orders</div></div>
                <div className="panel kpi"><div className="label">Total sold</div><div className="value">{money(sold)}</div><div className="foot">{orders.filter(o => o.side === 'SELL').length} sell orders</div></div>
                <div className="panel kpi"><div className="label">Pending</div><div className="value">{pending}</div><div className="foot">Awaiting the next valuation</div></div>
            </div>

            <div className="panel">
                <div className="panel-head">
                    <h2>Order history</h2>
                    <Segmented size="small" options={FILTERS} value={filter} onChange={v => setFilter(String(v))} />
                </div>
                {isMobile ? (
                    <div className="pf-list" style={{ padding: '4px 14px' }}>
                        {filtered.map(o => (
                            <div key={o.id} className="pf-item" style={{ display: 'flex', justifyContent: 'space-between', padding: '12px 0', borderBottom: '1px solid var(--border-soft)' }}>
                                <div>
                                    <div style={{ fontWeight: 600 }}>{o.fundName}</div>
                                    <div className="faint" style={{ fontSize: 12 }}>{dateTime(o.createTime)}</div>
                                </div>
                                <div style={{ textAlign: 'right' }}>
                                    <div className="num" style={{ fontWeight: 600 }}>{o.side === 'BUY' ? 'Buy' : 'Sell'} {money(o.confirmedAmount ?? o.amount)}</div>
                                    <Tag bordered={false} color={STATUS[o.status]?.color ?? 'default'} style={{ marginRight: 0 }}>{STATUS[o.status]?.label ?? o.status}</Tag>
                                </div>
                            </div>
                        ))}
                        {!filtered.length && <div className="empty-note">No orders.</div>}
                    </div>
                ) : (
                    <Table<OrderRow> rowKey="id" columns={columns} dataSource={filtered} size="middle"
                                     pagination={{ pageSize: 12, hideOnSinglePage: true }}
                                     locale={{ emptyText: <div className="empty-note">No orders.</div> }} />
                )}
            </div>
        </div>
    )
}

export default Orders
