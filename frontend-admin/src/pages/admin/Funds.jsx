import React, { useEffect, useMemo, useState } from 'react'
import { Table, Input, Segmented, Button, Modal, InputNumber, Tag, App } from 'antd'
import { SearchOutlined, EditOutlined } from '@ant-design/icons'
import api, { errorText } from '../../lib/api'
import { loadFunds } from '../../lib/data'
import { can } from '../../lib/auth'
import { FundCell } from '../../components/bits'
import Sparkline from '../../components/Sparkline'
import { useFundHistories } from '../../lib/hooks'
import { nav, signedPct, trend, riskText, dateTime } from '../../lib/format'

const Funds = () => {
  const { message } = App.useApp()
  const [funds, setFunds] = useState([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [type, setType] = useState('All')
  const [editing, setEditing] = useState(null)
  const [newNav, setNewNav] = useState(null)
  const [saving, setSaving] = useState(false)

  const load = () => { setLoading(true); loadFunds().then(setFunds).catch(e => message.error(errorText(e))).finally(() => setLoading(false)) }
  useEffect(load, [])

  const histories = useFundHistories(funds.map(f => f.code))
  const rows = useMemo(() => funds.filter(f => (type === 'All' || f.type === type) &&
    (!q || `${f.name} ${f.code}`.toLowerCase().includes(q.toLowerCase()))), [funds, q, type])

  const save = async () => {
    setSaving(true)
    try {
      await api.put('/api/admin/product/update-net-value', { fundCode: editing.code, netValue: newNav })
      message.success(`NAV of ${editing.code} updated`)
      setEditing(null); load()
    } catch (e) { message.error(errorText(e)) } finally { setSaving(false) }
  }

  const change = editing && newNav ? (newNav / editing.netValue - 1) * 100 : 0

  return (
    <div className="panel">
      <div className="panel-head">
        <div><h2>Fund catalogue</h2><div className="hint">{funds.length} funds · prices as of {dateTime(funds.map(f => f.updateTime).sort().pop())}</div></div>
        <div className="toolbar">
          <Segmented options={['All', 'Index', 'Equity', 'Hybrid', 'Bond']} value={type} onChange={setType} />
          <Input allowClear prefix={<SearchOutlined className="faint" />} placeholder="Name or code" value={q} onChange={e => setQ(e.target.value)} style={{ width: 220 }} />
        </div>
      </div>
      <Table rowKey="id" loading={loading} dataSource={rows} pagination={false} size="middle" columns={[
        { title: 'Fund', key: 'f', render: (_, f) => <FundCell name={f.name} code={f.code} type={f.type} />, sorter: (a, b) => a.code.localeCompare(b.code) },
        { title: 'Risk', dataIndex: 'riskLevel', render: r => <span style={{ whiteSpace: 'nowrap' }}>{riskText(r)}</span>, sorter: (a, b) => a.riskLevel - b.riskLevel },
        { title: 'NAV', dataIndex: 'netValue', align: 'right', render: v => <span className="num" style={{ fontWeight: 600 }}>{nav(v)}</span>, sorter: (a, b) => a.netValue - b.netValue },
        { title: '1-day', dataIndex: 'dailyGrowthRate', align: 'right', render: r => <span className={`num ${trend(r)}`}>{signedPct(r * 100)}</span>, sorter: (a, b) => a.dailyGrowthRate - b.dailyGrowthRate },
        { title: 'Recent trend', key: 'trend', render: (_, f) => <Sparkline values={histories[f.code] || []} width={96} height={28} /> },
        { title: 'Status', dataIndex: 'status', render: s => <Tag bordered={false} color={s === 'TRADING' ? 'green' : 'default'}>{s === 'TRADING' ? 'Trading' : s}</Tag> },
        ...(can('fund:edit') ? [{ key: 'act', align: 'right', render: (_, f) => <Button size="small" icon={<EditOutlined />} onClick={() => { setEditing(f); setNewNav(f.netValue) }}>NAV</Button> }] : []),
      ]} />

      <Modal open={!!editing} title={editing ? `Update NAV · ${editing.name}` : ''} okText="Publish NAV" onOk={save} confirmLoading={saving}
             onCancel={() => setEditing(null)} okButtonProps={{ disabled: !newNav || newNav <= 0 }}>
        {editing && (
          <>
            <p className="muted">The new NAV is shown to customers at once and used to value their holdings. Current NAV: <b>{nav(editing.netValue)}</b>.</p>
            <InputNumber size="large" style={{ width: '100%' }} min={0.0001} step={0.0001} precision={4} prefix="$" value={newNav} onChange={setNewNav} />
            <p style={{ marginTop: 10 }} className={Math.abs(change) > 10 ? 'down' : 'muted'}>
              Change {signedPct(change)}{Math.abs(change) > 10 ? ' — unusually large; check the figure before publishing.' : ''}
            </p>
          </>
        )}
      </Modal>
    </div>
  )
}

export default Funds
