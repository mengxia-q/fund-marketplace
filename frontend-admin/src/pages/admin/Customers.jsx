import React, { useEffect, useMemo, useState } from 'react'
import { Table, Input, Tag, App } from 'antd'
import { Kpi } from '../../components/bits'
import { SearchOutlined } from '@ant-design/icons'
import { loadCustomers } from '../../lib/data'
import { errorText } from '../../lib/api'
import { riskText, dateTime } from '../../lib/format'

// Contact details are partly masked: the list is for finding an account, not for reading PII.
const maskEmail = (e) => {
  if (!e) return '—'
  const [u, d] = e.split('@')
  return d ? `${u.slice(0, 2)}${'•'.repeat(Math.max(1, u.length - 2))}@${d}` : e
}
const maskPhone = (p) => (p ? `•••• ${String(p).slice(-4)}` : '—')

const RISK_COLOR = { 1: 'green', 2: 'cyan', 3: 'blue', 4: 'gold', 5: 'red' }

const Customers = () => {
  const { message } = App.useApp()
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')

  useEffect(() => { loadCustomers().then(setRows).catch(e => message.error(errorText(e))).finally(() => setLoading(false)) }, [])

  // Look up, don't browse: nothing is listed until the agent searches for a specific customer.
  const term = q.trim().toLowerCase().replace(/^#/, '')
  const searching = term.length >= 2 || /^\d+$/.test(term)
  const data = useMemo(() => !searching ? [] : rows.filter(c =>
    String(c.id) === term || c.username?.toLowerCase().includes(term) || (term.includes('@') && c.email?.toLowerCase() === term)
  ).slice(0, 20), [rows, term, searching])

  const month = new Date().toISOString().slice(0, 7)
  const byRisk = rows.reduce((m, c) => { if (c.riskLevel) m[c.riskLevel] = (m[c.riskLevel] || 0) + 1; return m }, {})
  const topRisk = Object.entries(byRisk).sort((a, b) => b[1] - a[1])[0]

  return (
    <>
    <div className="kpis">
      <Kpi label="Customer accounts" value={loading ? '—' : rows.length} foot="Registered" />
      <Kpi label="Joined this month" value={loading ? '—' : rows.filter(c => (c.createTime || '').startsWith(month)).length} foot={month} />
      <Kpi label="Most common risk profile" value={topRisk ? `R${topRisk[0]}` : '—'} foot={topRisk ? `${riskText(topRisk[0]).replace(/^R\d · /, '')} · ${topRisk[1]} customers` : ''} />
    </div>
    <div className="panel">
      <div className="panel-head">
        <div><h2>Find a customer</h2><div className="hint">Search by customer number, username or full email. Contact details are masked.</div></div>
        <Input allowClear autoFocus prefix={<SearchOutlined className="faint" />} placeholder="e.g. #1, user1 or name@example.com" value={q} onChange={e => setQ(e.target.value)} style={{ width: 300 }} />
      </div>
      {!searching ? (
        <div className="empty-note" style={{ padding: '40px 20px' }}>
          Accounts are looked up one at a time, not browsed. Enter a customer number, a username or a full email address.
        </div>
      ) : (
      <Table rowKey="id" loading={loading} dataSource={data} size="middle" pagination={false}
             locale={{ emptyText: <div className="empty-note">No customer matches “{q.trim()}”.</div> }} columns={[
        { title: 'Customer', dataIndex: 'id', render: v => <b>#{v}</b>, sorter: (a, b) => a.id - b.id, defaultSortOrder: 'ascend' },
        { title: 'Username', dataIndex: 'username' },
        { title: 'Email', dataIndex: 'email', render: maskEmail },
        { title: 'Phone', dataIndex: 'phone', render: maskPhone },
        { title: 'Risk profile', dataIndex: 'riskLevel', render: r => (r ? <Tag bordered={false} color={RISK_COLOR[r]}>{riskText(r)}</Tag> : '—') },
        { title: 'Joined', dataIndex: 'createTime', render: v => <span className="muted">{dateTime(v)}</span> },
      ]} />
      )}
    </div>
    </>
  )
}

export default Customers
