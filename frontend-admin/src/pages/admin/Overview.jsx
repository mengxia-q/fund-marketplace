import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Table, Skeleton, Button, Segmented } from 'antd'
import { TeamOutlined, FundOutlined, SwapOutlined, FileSearchOutlined, CustomerServiceOutlined, ArrowRightOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { loadFunds, loadOrders, loadCustomers, loadDocuments, loadSupportSummary, settle } from '../../lib/data'
import { can, isSupportStaff } from '../../lib/auth'
import { FundCell, OrderStatus, DocStatus, Audience, Kpi } from '../../components/bits'
import { money, signedPct, nav, dateTime, trend } from '../../lib/format'
import Sparkline from '../../components/Sparkline'
import { useFundHistories } from '../../lib/hooks'
import { getSession, roleLabel } from '../../lib/auth'

const Overview = () => {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [funds, setFunds] = useState([])
  const [orders, setOrders] = useState([])
  const [customers, setCustomers] = useState([])
  const [docs, setDocs] = useState([])
  const [support, setSupport] = useState(null)
  const [range, setRange] = useState('90 days')

  useEffect(() => {
    settle([loadFunds, loadOrders, loadCustomers, loadDocuments, loadSupportSummary]).then(([f, o, c, d, s]) => {
      setFunds(f || []); setOrders(o || []); setCustomers(c || []); setDocs(d || []); setSupport(s || null)
      setLoading(false)
    })
  }, [])

  const fundBy = useMemo(() => Object.fromEntries(funds.map(f => [f.code, f])), [funds])
  const pendingDocs = docs.filter(d => d.status === 'pending')
  const live = orders.filter(o => o.status !== 'FAILED' && o.status !== 'CANCELLED')

  // Order flow by day. The demo data stops at the last valuation, so the window ends at the newest order.
  const flow = useMemo(() => {
    if (!live.length) return null
    const days = { '30 days': 30, '90 days': 90, 'All': 100000 }[range]
    const last = new Date(live.map(o => o.createTime).sort().pop())
    const start = new Date(last); start.setDate(start.getDate() - days)
    const buckets = {}
    live.filter(o => new Date(o.createTime) >= start).forEach(o => {
      const k = o.createTime.slice(0, 10)
      buckets[k] = buckets[k] || { buy: 0, sell: 0 }
      const amt = o.confirmedAmount ?? o.amount ?? 0
      if (o.transactionType === 0) buckets[k].buy += amt; else buckets[k].sell += amt
    })
    const keys = Object.keys(buckets).sort()
    return {
      keys, buy: keys.map(k => +buckets[k].buy.toFixed(2)), sell: keys.map(k => -buckets[k].sell.toFixed(2)),
      inflow: keys.reduce((s, k) => s + buckets[k].buy, 0), outflow: keys.reduce((s, k) => s + buckets[k].sell, 0),
    }
  }, [live, range])

  const chart = flow && {
    grid: { top: 30, right: 16, bottom: 28, left: 8, containLabel: true },
    legend: { top: 0, right: 0, itemWidth: 10, itemHeight: 10, textStyle: { color: '#556274' } },
    tooltip: { trigger: 'axis', valueFormatter: v => money(Math.abs(v)) },
    xAxis: { type: 'category', data: flow.keys, axisTick: { show: false }, axisLine: { lineStyle: { color: '#e3e8ef' } }, axisLabel: { color: '#8a95a5', fontSize: 11 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#edf0f4' } }, axisLabel: { color: '#8a95a5', fontSize: 11, formatter: v => `${v < 0 ? '-' : ''}$${Math.abs(v) >= 1000 ? `${Math.round(Math.abs(v) / 1000)}k` : Math.abs(v)}` } },
    series: [
      { name: 'Purchases', type: 'bar', stack: 'flow', data: flow.buy, itemStyle: { color: '#0b2545', borderRadius: [3, 3, 0, 0] }, barMaxWidth: 14 },
      { name: 'Redemptions', type: 'bar', stack: 'flow', data: flow.sell, itemStyle: { color: '#b08d57', borderRadius: [0, 0, 3, 3] }, barMaxWidth: 14 },
    ],
  }

  const histories = useFundHistories(funds.map(f => f.code))
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
  const movers = [...funds].sort((a, b) => Math.abs(b.dailyGrowthRate) - Math.abs(a.dailyGrowthRate)).slice(0, 6)
  const recent = [...orders].sort((a, b) => (b.createTime || '').localeCompare(a.createTime || '')).slice(0, 8)

  if (loading) return <Skeleton active paragraph={{ rows: 12 }} />

  return (
    <>
      <section className="welcome">
        <div>
          <div className="welcome-eyebrow">{new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })}</div>
          <h2>{greeting}, {getSession()?.username}</h2>
          <p>{pendingDocs.length || support?.queued
            ? [pendingDocs.length ? `${pendingDocs.length} document${pendingDocs.length > 1 ? 's' : ''} waiting for review` : null,
               support?.queued ? `${support.queued} customer${support.queued > 1 ? 's' : ''} waiting for an agent` : null].filter(Boolean).join(' · ')
            : 'Nothing is waiting for you. Here is how the platform looks today.'}</p>
        </div>
        <div className="welcome-role">{roleLabel()}</div>
        <svg className="welcome-art" viewBox="0 0 600 160" preserveAspectRatio="none" aria-hidden="true">
          <path d="M0,130 C80,120 120,135 190,105 C260,75 300,95 370,70 C440,45 500,62 600,25" fill="none" stroke="#d9bf8c" strokeOpacity="0.5" strokeWidth="2" />
          <path d="M0,150 C90,142 160,150 240,128 C320,106 380,120 460,98 C520,82 560,86 600,70" fill="none" stroke="#fff" strokeOpacity="0.12" strokeWidth="1.5" />
        </svg>
      </section>

      <div className="kpis">
        {can('user:view') && <Kpi icon={<TeamOutlined />} label="Customers" num={customers.length} foot="Registered accounts" onClick={() => navigate('/admin/customers')} />}
        {can('fund:view') && <Kpi icon={<FundOutlined />} label="Funds on sale" num={funds.filter(f => f.status === 'TRADING').length} foot={`${funds.length} funds in the catalogue`} onClick={() => navigate('/admin/funds')} />}
        {can('order:view') && <Kpi icon={<SwapOutlined />} label="Net flow" num={flow ? flow.inflow - flow.outflow : undefined} value="—" format={v => `${v >= 0 ? '+' : '-'}${money(v, 0)}`}
                                   foot={flow ? `${money(flow.inflow, 0)} in · ${money(flow.outflow, 0)} out (${range})` : 'No orders'} onClick={() => navigate('/admin/orders')} />}
        {can('rag:view') && <Kpi icon={<FileSearchOutlined />} label="Awaiting review" num={pendingDocs.length} alert={pendingDocs.length > 0}
                                 foot={pendingDocs.length ? 'Documents customers cannot see yet' : 'Knowledge base is up to date'} onClick={() => navigate('/admin/knowledge')} />}
        {isSupportStaff() && support && <Kpi icon={<CustomerServiceOutlined />} label="Waiting for an agent" num={support.queued} alert={support.queued > 0}
                                             foot={`${support.active} in progress · ${support.closed_today} closed today`} onClick={() => navigate('/support')} />}
      </div>

      {can('order:view') && (
        <div className="grid-2">
          <div className="panel">
            <div className="panel-head">
              <div><h2>Order flow</h2><div className="hint">Confirmed purchases and redemptions by day</div></div>
              <Segmented size="small" options={['30 days', '90 days', 'All']} value={range} onChange={setRange} />
            </div>
            <div style={{ padding: '10px 14px' }}>
              {chart ? <ReactECharts option={chart} style={{ height: 280 }} notMerge /> : <div className="empty-note">No orders yet.</div>}
            </div>
          </div>
          <div className="panel">
            <div className="panel-head"><h2>Biggest moves today</h2><span className="hint">By 1-day NAV change</span></div>
            {movers.map(f => (
              <div key={f.code} className="list-row">
                <div style={{ flex: 1, minWidth: 0 }}><FundCell name={f.name} code={f.code} type={f.type} /></div>
                <Sparkline values={histories[f.code] || []} width={84} height={28} />
                <div style={{ textAlign: 'right', minWidth: 74 }}>
                  <div className="num" style={{ fontWeight: 600 }}>{nav(f.netValue)}</div>
                  <div className={`num ${trend(f.dailyGrowthRate)}`} style={{ fontSize: 12.5 }}>{signedPct(f.dailyGrowthRate * 100)}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid-2">
        {can('order:view') && (
          <div className="panel">
            <div className="panel-head"><div><h2>Recent orders</h2><div className="hint">Latest 8 of {orders.length}</div></div>
              <Button type="link" onClick={() => navigate('/admin/orders')}>Open orders <ArrowRightOutlined /></Button></div>
            <Table size="middle" rowKey="id" pagination={false} dataSource={recent}
                   locale={{ emptyText: <div className="empty-note">No orders yet.</div> }} columns={[
              { title: 'Time', dataIndex: 'createTime', render: v => <span className="muted" style={{ whiteSpace: 'nowrap' }}>{dateTime(v)}</span> },
              { title: 'Customer', dataIndex: 'userId', render: v => `#${v}` },
              { title: 'Fund', dataIndex: 'fundCode', render: c => fundBy[c]?.name || c },
              { title: 'Side', dataIndex: 'transactionType', render: t => (t === 0 ? 'Buy' : 'Sell') },
              { title: 'Amount', key: 'a', align: 'right', render: (_, o) => <span className="num">{money(o.confirmedAmount ?? o.amount)}</span> },
              { title: 'Status', dataIndex: 'status', render: s => <OrderStatus status={s} /> },
            ]} />
          </div>
        )}
        {can('rag:view') && (
          <div className="panel">
            <div className="panel-head"><h2>Review queue</h2><Button type="link" onClick={() => navigate('/admin/knowledge')}>Knowledge base <ArrowRightOutlined /></Button></div>
            {pendingDocs.length ? pendingDocs.slice(0, 6).map(d => (
              <div key={d.source} className="list-row">
                <div style={{ flex: 1, minWidth: 0 }}>
                  <b style={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{d.title || d.source}</b>
                  <small className="faint">Uploaded by {d.uploaded_by || 'unknown'}{d.uploaded_at ? ` · ${dateTime(d.uploaded_at)}` : ''}</small>
                </div>
                <Audience value={d.audience} /><DocStatus status={d.status} />
              </div>
            )) : <div className="empty-note">Nothing waiting for review.</div>}
          </div>
        )}
      </div>
    </>
  )
}

export default Overview
