import React from 'react'
import { Tag } from 'antd'
import { useCountUp } from '../lib/hooks'

const ABBR = { Index: 'IDX', Equity: 'EQ', Hybrid: 'HY', Bond: 'BD' }

export const FundCell = ({ name, code, type }) => (
  <div className="fund-cell">
    <span className={`fund-mark ${type || ''}`}>{ABBR[type] || '—'}</span>
    <div><b>{name}</b><small>{code}{type ? ` · ${type}` : ''}</small></div>
  </div>
)

export const ORDER_STATUS = {
  CONFIRMED: ['Confirmed', 'green'], FILLED: ['Confirmed', 'green'], PENDING: ['Pending', 'processing'],
  FAILED: ['Failed', 'error'], CANCELLED: ['Cancelled', 'default'],
  SELL_PROCESSING: ['Processing', 'processing'],
}

export const OrderStatus = ({ status }) => {
  const [label, color] = ORDER_STATUS[status] || [status, 'default']
  return <Tag bordered={false} color={color}>{label}</Tag>
}

export const DOC_STATUS = {
  pending: ['Pending review', 'gold'], approved: ['Approved', 'green'], rejected: ['Rejected', 'red'],
}

export const DocStatus = ({ status }) => {
  const [label, color] = DOC_STATUS[status] || ['Not reviewed', 'default']
  return <Tag bordered={false} color={color}>{label}</Tag>
}

export const AUDIENCE = {
  public: ['Public', 'blue', 'Anyone, including the customer chat'],
  customer: ['Customers', 'cyan', 'Signed-in customers through the chat'],
  internal: ['Internal', 'purple', 'Staff only; never reaches customers'],
}

export const Audience = ({ value }) => {
  const [label, color] = AUDIENCE[value] || ['Unlabelled', 'default']
  return <Tag bordered={false} color={color}>{label}</Tag>
}

// `num` (+ optional `format`) counts up on load; `value` is shown as is.
export const Kpi = ({ label, value, num, format = (v) => Math.round(v).toLocaleString('en-US'), foot, icon, alert, onClick }) => {
  const animated = useCountUp(typeof num === 'number' ? num : 0)
  return (
    <div className={`panel kpi${alert ? ' alert' : ''}`} onClick={onClick} style={onClick ? { cursor: 'pointer' } : undefined}>
      <div className="label">{icon}{label}</div>
      <div className="value">{typeof num === 'number' ? format(animated) : value}</div>
      {foot && <div className="foot">{foot}</div>}
    </div>
  )
}
