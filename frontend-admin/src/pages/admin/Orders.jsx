import React, { useEffect, useMemo, useState } from 'react'
import { Table, Input, Select, Segmented, Dropdown, Button, App } from 'antd'
import { SearchOutlined, MoreOutlined } from '@ant-design/icons'
import api, { errorText } from '../../lib/api'
import { loadOrders, loadFunds, settle } from '../../lib/data'
import { can } from '../../lib/auth'
import { OrderStatus, Kpi, ORDER_STATUS } from '../../components/bits'
import { money, num, nav, dateTime } from '../../lib/format'

const Orders = () => {
  const { message, modal } = App.useApp()
  const [orders, setOrders] = useState([])
  const [funds, setFunds] = useState({})
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('all')
  const [side, setSide] = useState('All')

  const load = () => {
    setLoading(true)
    settle([loadOrders, loadFunds]).then(([o, f]) => {
      setOrders(o || []); setFunds(Object.fromEntries((f || []).map(x => [x.code, x]))); setLoading(false)
    })
  }
  useEffect(load, [])

  const rows = useMemo(() => orders.filter(o =>
    (status === 'all' || o.status === status) &&
    (side === 'All' || (side === 'Buy') === (o.transactionType === 0)) &&
    (!q || `${o.userId} ${o.fundCode} ${funds[o.fundCode]?.name || ''} ${o.id}`.toLowerCase().includes(q.toLowerCase()))
  ).sort((a, b) => (b.createTime || '').localeCompare(a.createTime || '')), [orders, funds, q, status, side])

  const ok = orders.filter(o => o.status === 'CONFIRMED' || o.status === 'FILLED')
  const buys = ok.filter(o => o.transactionType === 0).reduce((s, o) => s + (o.confirmedAmount ?? o.amount ?? 0), 0)
  const sells = ok.filter(o => o.transactionType !== 0).reduce((s, o) => s + (o.confirmedAmount ?? 0), 0)

  const setOrderStatus = (o, next) => modal.confirm({
    title: `Mark order as ${next.toLowerCase()}?`,
    content: `Order ${o.id.slice(0, 8)} · customer #${o.userId} · ${funds[o.fundCode]?.name || o.fundCode}`,
    onOk: async () => {
      try { await api.put(`/api/admin/order/update-status/${o.id}`, { status: next }); message.success('Order updated'); load() }
      catch (e) { message.error(errorText(e)) }
    },
  })

  return (
    <>
      <div className="kpis">
        <Kpi label="Orders" value={orders.length} foot={(n => n ? `${n} redemption${n > 1 ? 's' : ''} processing` : 'All confirmed')(orders.filter(o => o.status === 'SELL_PROCESSING').length)} />
        <Kpi label="Purchases" value={money(buys, 0)} foot={`${ok.filter(o => o.transactionType === 0).length} confirmed`} />
        <Kpi label="Redemptions" value={money(sells, 0)} foot={`${ok.filter(o => o.transactionType !== 0).length} confirmed`} />
        <Kpi label="Customers trading" value={new Set(orders.map(o => o.userId)).size} foot="Distinct accounts" />
      </div>
      <div className="panel">
        <div className="panel-head">
          <div><h2>All orders</h2><div className="hint">Newest first · {rows.length} shown</div></div>
          <div className="toolbar">
            <Segmented options={['All', 'Buy', 'Sell']} value={side} onChange={setSide} />
            <Select value={status} onChange={setStatus} style={{ width: 150 }} options={[
              { value: 'all', label: 'Any status' },
              ...[...new Set(orders.map(o => o.status))].map(v => ({ value: v, label: ORDER_STATUS[v]?.[0] || v }))]} />
            <Input allowClear prefix={<SearchOutlined className="faint" />} placeholder="Customer #, fund or order id" value={q} onChange={e => setQ(e.target.value)} style={{ width: 240 }} />
          </div>
        </div>
        <Table rowKey="id" loading={loading} dataSource={rows} size="middle" pagination={{ pageSize: 15, showSizeChanger: false, hideOnSinglePage: true }}
               locale={{ emptyText: <div className="empty-note">No orders match.</div> }} columns={[
          { title: 'Time', dataIndex: 'createTime', render: v => <span className="muted">{dateTime(v)}</span> },
          { title: 'Order', dataIndex: 'id', render: v => <span className="faint num">{v.slice(0, 8)}</span> },
          { title: 'Customer', dataIndex: 'userId', render: v => `#${v}` },
          { title: 'Fund', dataIndex: 'fundCode', render: c => <span>{funds[c]?.name || c} <span className="faint">{c}</span></span> },
          { title: 'Side', dataIndex: 'transactionType', render: t => (t === 0 ? 'Buy' : 'Sell') },
          { title: 'Shares', dataIndex: 'shares', align: 'right', render: v => <span className="num">{v ? num(v, 4) : '—'}</span> },
          { title: 'Price', dataIndex: 'transactionPrice', align: 'right', render: v => <span className="num muted">{v ? nav(v) : '—'}</span> },
          { title: 'Amount', key: 'a', align: 'right', render: (_, o) => <span className="num" style={{ fontWeight: 600 }}>{money(o.confirmedAmount ?? o.amount)}</span> },
          { title: 'Status', dataIndex: 'status', render: s => <OrderStatus status={s} /> },
          ...(can('order:edit') ? [{
            key: 'act', render: (_, o) => o.status === 'PENDING' ? (
              <Dropdown trigger={['click']} menu={{ items: [
                { key: 'c', label: 'Mark confirmed', onClick: () => setOrderStatus(o, 'CONFIRMED') },
                { key: 'x', label: 'Cancel order', danger: true, onClick: () => setOrderStatus(o, 'CANCELLED') }] }}>
                <Button size="small" type="text" icon={<MoreOutlined />} />
              </Dropdown>) : null,
          }] : []),
        ]} />
      </div>
    </>
  )
}

export default Orders
