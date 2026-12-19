import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Segmented, Button, Input, Tag, Empty, Skeleton, Tooltip, App, Avatar, Badge, Radio } from 'antd'
import {
  SendOutlined, CheckOutlined, PoweroffOutlined, LockOutlined, RobotOutlined, UserOutlined, ClockCircleOutlined, WarningOutlined,
  BulbOutlined, ReloadOutlined,
} from '@ant-design/icons'
import api, { errorText, freshToken } from '../../lib/api'
import { getSession } from '../../lib/auth'
import { money, signedMoney, signedPct, trend, timeAgo, dateTime } from '../../lib/format'
import './Inbox.css'

// How long a customer has been waiting, and when that becomes a problem (service level: 2 and 5 minutes).
const waitInfo = (since, now) => {
  const mins = Math.max(0, (now - new Date(since).getTime()) / 60000)
  const text = mins < 1 ? 'under 1 min' : mins < 60 ? `${Math.floor(mins)} min` : `${Math.floor(mins / 60)} h ${Math.floor(mins % 60)} min`
  return { text, level: mins >= 5 ? 'late' : mins >= 2 ? 'soon' : 'ok' }
}

// Priority comes from the support service (fixed rules over what the customer wrote); a normal
// conversation becomes high once the customer has waited five minutes.
const PRIORITY = { urgent: ['Urgent', 'red', 0], high: ['High', 'orange', 1], normal: ['Normal', 'default', 2] }
const priorityOf = (s, now) => {
  const level = PRIORITY[s.priority] ? s.priority : 'normal'
  if (level === 'normal' && waitInfo(s.updated_at, now).level === 'late') return { level: 'high', reason: 'Waiting over 5 min' }
  return { level, reason: s.priority_reason || '' }
}
const PriorityTag = ({ p }) => <Tag bordered={false} color={PRIORITY[p.level][1]} style={{ marginInlineEnd: 0 }}>{PRIORITY[p.level][0]}</Tag>

const CLOSE_REASONS = [
  ['resolved', 'Resolved'],
  ['follow_up', 'Needs follow-up'],
  ['escalated', 'Escalated to another team'],
  ['customer_left', 'Customer left'],
]

// Judged once per conversation and stored by the AI service. 'unknown': the model gave no valid label.
const MOOD = { calm: ['Calm', 'default'], confused: ['Confused', 'blue'], frustrated: ['Frustrated', 'orange'], urgent: ['Urgent', 'red'], unknown: ['Unknown', 'default'] }

const QUICK_REPLIES = [
  "Hi, I'm from the support team. I've read your conversation with the assistant — let me look into this for you.",
  'Thanks for waiting. I can see your account now.',
  "I can't recommend whether to buy or sell, but I can explain how the fund works and what the fees are.",
  'Is there anything else I can help you with today?',
]

// The AI's answers end with source footnotes and a disclaimer; agents need the answer, not the boilerplate.
const stripFootnotes = (t) => (t || '').split(/\n+(?=Sources:)/)[0].replace(/\n*This is not financial advice[^\n]*$/i, '').trim()

const wsBase = () => {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${window.location.hostname}:8002`
}

const Inbox = () => {
  const { message, modal } = App.useApp()
  const me = getSession()?.username
  const [queue, setQueue] = useState([])
  const [active, setActive] = useState([])
  const [tab, setTab] = useState('waiting')
  const [selected, setSelected] = useState(null)
  const [history, setHistory] = useState(null)
  const [customer, setCustomer] = useState(null)
  const [customerErr, setCustomerErr] = useState('')
  const [draft, setDraft] = useState('')
  const [connected, setConnected] = useState(false)
  const [assist, setAssist] = useState(null)       // { loading } | { error } | the summary
  const [now, setNow] = useState(Date.now())
  const closeReason = useRef('resolved')
  const wsRef = useRef(null)
  const endRef = useRef(null)
  const selectedRef = useRef(null)
  selectedRef.current = selected

  const loadLists = useCallback(async () => {
    try {
      const [q, a] = await Promise.all([api.get('/api/support/queue'), api.get('/api/support/active')])
      setQueue(q || []); setActive(a || [])
      return { q: q || [], a: a || [] }
    } catch (e) { /* shown by the connection badge */ }
  }, [])

  const session = useMemo(() => [...queue, ...active].find(s => s.session_id === selected) || null, [queue, active, selected])
  const mine = session?.status === 'HUMAN_SERVICING' && session?.admin_id === me

  const loadHistory = useCallback(async (sid) => {
    try { setHistory(await api.get(`/api/support/history/${encodeURIComponent(sid)}`)) } catch (e) { setHistory([]); message.error(errorText(e)) }
  }, [message])

  // refresh: new summary and suggestions; the stored mood is kept.
  const loadAssist = useCallback(async (sid, refresh = false) => {
    setAssist({ loading: true })
    try {
      const r = await api.post(`/api/v1/assist/${encodeURIComponent(sid)}${refresh ? '?refresh=true' : ''}`)
      if (selectedRef.current === sid) setAssist(r)
    } catch (e) { if (selectedRef.current === sid) setAssist({ error: errorText(e) }) }
  }, [])

  const loadCustomer = useCallback(async (sid) => {
    setCustomer(null); setCustomerErr('')
    try { setCustomer(await api.get(`/api/support/sessions/${encodeURIComponent(sid)}/customer`)) }
    catch (e) { setCustomerErr(errorText(e)) }
  }, [])

  // Live updates: new sessions, sessions taken by others, customer messages.
  useEffect(() => {
    let closed = false
    let retry
    const connect = async () => {
      const token = await freshToken()
      if (closed || !token) return
      const ws = new WebSocket(`${wsBase()}/ws/support/admin?token=${encodeURIComponent(token)}`)
      wsRef.current = ws
      ws.onopen = () => {
        setConnected(true)
        if (selectedRef.current) ws.send(JSON.stringify({ type: 'SUBSCRIBE', session_id: selectedRef.current }))
      }
      ws.onclose = () => { setConnected(false); if (!closed) retry = setTimeout(connect, 4000) }
      ws.onmessage = (ev) => {
        let data
        try { data = JSON.parse(ev.data) } catch { return }
        if (data.type === 'NEW_SESSION') {
          loadLists()
          message.info({ content: `Customer #${data.user_id} is waiting for an agent`, icon: <Badge status="processing" /> })
        } else if (data.type === 'SESSION_ACCEPTED') {
          loadLists()
        } else if (data.type === 'MESSAGE' && data.session_id === selectedRef.current) {
          setHistory(h => [...(h || []), { sender_type: 'USER', content: data.content, created_at: new Date().toISOString(), is_human: false }])
        } else if (data.type === 'MESSAGE') {
          message.info(`New message in another conversation`)
        }
      }
    }
    connect()
    // Open on the agent's own conversations when nobody is waiting.
    loadLists().then(r => { if (r && !r.q.length && r.a.some(x => x.admin_id === me)) setTab('mine') })
    const poll = setInterval(loadLists, 10000)
    return () => { closed = true; clearTimeout(retry); clearInterval(poll); wsRef.current?.close() }
  }, [loadLists, message])

  useEffect(() => {
    if (!selected) return
    setHistory(null)
    loadHistory(selected)
    loadAssist(selected)
    if (wsRef.current?.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify({ type: 'SUBSCRIBE', session_id: selected }))
  }, [selected, loadHistory, loadAssist])

  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 15000); return () => clearInterval(t) }, [])

  useEffect(() => { if (selected && mine) loadCustomer(selected); else { setCustomer(null); setCustomerErr('') } }, [selected, mine, loadCustomer])
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [history])

  const accept = async (sid) => {
    try {
      await api.post('/api/support/accept', null, { params: { session_id: sid } })
      message.success('You are now serving this customer')
      setSelected(sid); setTab('mine'); await loadLists(); loadHistory(sid)
    } catch (e) {
      message.error(e?.response?.status === 409 ? 'Another agent already took this customer.' : errorText(e)); loadLists()
    }
  }

  const close = () => { closeReason.current = 'resolved'; modal.confirm({
    title: 'End this support session?',
    icon: null,
    content: (
      <div>
        <p className="muted" style={{ marginTop: 0 }}>The customer goes back to the AI assistant. The transcript is kept.</p>
        <div style={{ fontWeight: 500, marginBottom: 6 }}>Outcome</div>
        <Radio.Group defaultValue="resolved" onChange={e => { closeReason.current = e.target.value }}
                     style={{ display: 'flex', flexDirection: 'column', gap: 6 }}
                     options={CLOSE_REASONS.map(([value, label]) => ({ value, label }))} />
      </div>
    ),
    okText: 'End session',
    onOk: async () => {
      try {
        await api.post('/api/support/close', null, { params: { session_id: selected, reason: closeReason.current } })
        message.success('Session closed'); setSelected(null); loadLists()
      }
      catch (e) { message.error(errorText(e)) }
    },
  }) }

  const send = (text) => {
    const content = (text ?? draft).trim()
    if (!content || !mine) return
    if (wsRef.current?.readyState !== WebSocket.OPEN) { message.error('Not connected to the support service. Retrying…'); return }
    wsRef.current.send(JSON.stringify({ type: 'MESSAGE', session_id: selected, content }))
    setHistory(h => [...(h || []), { sender_type: 'ADMIN', content, created_at: new Date().toISOString(), is_human: true }])
    setDraft('')
  }

  const myActive = active.filter(s => s.admin_id === me)
  const others = active.filter(s => s.admin_id !== me)
  // Most urgent first; within a level, whoever has waited longest.
  const sortedQueue = useMemo(() => [...queue].sort((a, b) =>
    PRIORITY[priorityOf(a, now).level][2] - PRIORITY[priorityOf(b, now).level][2] ||
    new Date(a.updated_at) - new Date(b.updated_at)), [queue, now])
  const urgentCount = queue.filter(s => priorityOf(s, now).level === 'urgent').length
  const list = tab === 'waiting' ? sortedQueue : tab === 'mine' ? myActive : others

  // Where the AI conversation ends and the human one begins, and what the customer asked last.
  const firstHuman = (history || []).findIndex(m => m.sender_type === 'ADMIN')
  const lastAi = (history || []).map(m => m.sender_type).lastIndexOf('AI')
  const aiPart = (history || []).slice(0, lastAi + 1)
  const lastAsk = [...aiPart].reverse().find(m => m.sender_type === 'USER')?.content
  const aiTurns = aiPart.filter(m => m.sender_type === 'USER').length

  const holdings = customer?.holdings || []
  const total = holdings.reduce((s, h) => s + (h.currentValue || 0), 0)
  const pl = holdings.reduce((s, h) => s + (h.totalProfitLoss || 0), 0)
  const cost = holdings.reduce((s, h) => s + (h.totalCost || 0), 0)

  return (
    <div className="inbox">
      {/* ---------- sessions ---------- */}
      <section className="inbox-list panel">
        <div className="inbox-list-head">
          <div className="inbox-counters">
            <div><b className={queue.length ? 'warn' : ''}>{queue.length}</b><span>{urgentCount ? `${urgentCount} urgent` : 'Waiting'}</span></div>
            <div><b>{myActive.length}</b><span>Mine</span></div>
            <div><b>{others.length}</b><span>Colleagues</span></div>
          </div>
          <Segmented block size="small" value={tab} onChange={setTab}
                     options={[{ value: 'waiting', label: 'Waiting' }, { value: 'mine', label: 'Mine' }, { value: 'others', label: 'Others' }]} />
        </div>
        <div className="inbox-items">
          {list.length ? list.map(s => (
            <button key={s.session_id} className={`inbox-item${selected === s.session_id ? ' on' : ''}`} onClick={() => setSelected(s.session_id)}>
              <Avatar size={36} style={{ background: s.status === 'QUEUED_FOR_HUMAN' ? '#b08d57' : '#0b2545', flexShrink: 0 }}>#{s.user_id}</Avatar>
              <div className="inbox-item-main">
                <div className="row"><b>Customer #{s.user_id}</b>
                  {s.status === 'QUEUED_FOR_HUMAN'
                    ? <span className={`wait ${waitInfo(s.updated_at, now).level}`}><ClockCircleOutlined /> {waitInfo(s.updated_at, now).text}</span>
                    : <span className="faint">{timeAgo(s.updated_at)}</span>}
                </div>
                {s.status === 'QUEUED_FOR_HUMAN' ? (
                  <div className="row">
                    <span className={priorityOf(s, now).reason ? 'prio-reason' : 'faint mono'}>{priorityOf(s, now).reason || s.session_id.slice(0, 8)}</span>
                    <PriorityTag p={priorityOf(s, now)} />
                  </div>
                ) : (
                  <div className="row">
                    <span className="faint mono">{s.session_id.slice(0, 8)}</span>
                    <Tag bordered={false} color="blue">{s.admin_id === me ? 'You' : s.admin_id}</Tag>
                  </div>
                )}
              </div>
            </button>
          )) : <div className="empty-note">{tab === 'waiting' ? 'No customers waiting.' : 'No conversations.'}</div>}
        </div>
        <div className={`inbox-conn${connected ? ' ok' : ''}`}><span className="dot" />{connected ? 'Live updates on' : 'Reconnecting to live updates…'}</div>
      </section>

      {/* ---------- conversation ---------- */}
      <section className="inbox-chat panel">
        {!session ? (
          <div className="inbox-placeholder">
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={queue.length ? `${queue.length} customer${queue.length > 1 ? 's are' : ' is'} waiting. Pick one from the list.` : 'Pick a conversation from the list.'} />
          </div>
        ) : (
          <>
            <header className="inbox-chat-head">
              <div>
                <b>Customer #{session.user_id}</b>
                <div className="faint" style={{ fontSize: 12 }}>
                  Session {session.session_id.slice(0, 8)} · handed over {timeAgo(session.updated_at)}
                </div>
              </div>
              <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
                {session.status === 'QUEUED_FOR_HUMAN' && <Button type="primary" icon={<CheckOutlined />} onClick={() => accept(session.session_id)}>Accept</Button>}
                {mine && <Button icon={<PoweroffOutlined />} onClick={close}>End session</Button>}
                {session.status === 'HUMAN_SERVICING' && !mine && <Tag bordered={false}>Being served by {session.admin_id}</Tag>}
              </div>
            </header>

            <div className="inbox-thread">
              {history === null ? <Skeleton active /> : history.map((m, i) => (
                <React.Fragment key={i}>
                  {i === firstHuman && <div className="handover"><span>Support agent joined</span></div>}
                  {m.sender_type === 'USER' ? (
                    <div className="msg user"><div className="bubble">{m.content}</div><div className="meta">Customer · {dateTime(m.created_at)}</div></div>
                  ) : m.sender_type === 'AI' ? (
                    <div className="msg ai"><div className="who"><RobotOutlined /> Assistant</div><div className="bubble">{stripFootnotes(m.content)}</div><div className="meta">{dateTime(m.created_at)}</div></div>
                  ) : (
                    <div className="msg agent"><div className="bubble">{m.content}</div><div className="meta">You / support · {dateTime(m.created_at)}</div></div>
                  )}
                </React.Fragment>
              ))}
              {history && firstHuman < 0 && session.status === 'QUEUED_FOR_HUMAN' && (
                <div className="handover pending"><span>Waiting for an agent · accept to reply</span></div>
              )}
              <div ref={endRef} />
            </div>

            <footer className="inbox-composer">
              {mine && assist?.suggestions?.length > 0 && (
                <div className="suggest">
                  <div className="suggest-head"><BulbOutlined /><span>Suggested replies</span><span className="faint">AI drafts · edit before sending</span>
                    <Button size="small" type="text" icon={<ReloadOutlined />} loading={assist.loading} onClick={() => loadAssist(selected, true)}>New suggestions</Button>
                  </div>
                  {assist.suggestions.map(t => <button key={t} onClick={() => setDraft(t)}>{t}</button>)}
                </div>
              )}
              {mine && (
                <div className="quick">
                  <span className="faint" style={{ fontSize: 12, alignSelf: 'center' }}>Templates</span>
                  {QUICK_REPLIES.map(t => <button key={t} onClick={() => setDraft(t)} title={t}>{t.length > 44 ? `${t.slice(0, 44)}…` : t}</button>)}
                </div>
              )}
              <div className="composer-box">
                <Input.TextArea variant="borderless" autoSize={{ minRows: 1, maxRows: 5 }} disabled={!mine}
                                placeholder={mine ? 'Reply to the customer… (Enter to send, Shift+Enter for a new line)' : 'Accept the session to reply'}
                                value={draft} onChange={e => setDraft(e.target.value)}
                                onPressEnter={e => { if (!e.shiftKey) { e.preventDefault(); send() } }} />
                <Button type="primary" shape="circle" icon={<SendOutlined />} disabled={!mine || !draft.trim()} onClick={() => send()} />
              </div>
            </footer>
          </>
        )}
      </section>

      {/* ---------- customer ---------- */}
      <aside className="inbox-side">
        {session ? (
          <>
            <div className="panel">
              <div className="panel-head">
                <h2><RobotOutlined /> AI summary</h2>
                <Tooltip title="Summarise again"><Button size="small" type="text" icon={<ReloadOutlined />} onClick={() => loadAssist(selected, true)} disabled={assist?.loading} /></Tooltip>
              </div>
              <div className="panel-body" style={{ fontSize: 13 }}>
                {!assist || assist.loading ? <Skeleton active paragraph={{ rows: 4 }} title={false} /> : assist.error ? (
                  <>
                    <div className="faint" style={{ marginBottom: 8 }}>Summary not available ({assist.error}). Read the transcript instead.</div>
                    <div className="faint" style={{ marginBottom: 4 }}>Last question to the assistant</div>
                    <div className="ask">{lastAsk || '—'}</div>
                  </>
                ) : (
                  <div className="summary">
                    <div><span className="faint">Customer needs</span><p>{assist.question || '—'}</p></div>
                    <div><span className="faint">Assistant tried</span><p>{assist.tried || '—'}</p></div>
                    <div><span className="faint">Why it reached you</span><p>{assist.handoff_reason || '—'}</p></div>
                    <div className="summary-row">
                      <span className="faint">Mood</span><Tag bordered={false} color={MOOD[assist.mood]?.[1]}>{MOOD[assist.mood]?.[0] || assist.mood}</Tag>
                    </div>
                    {assist.next_step && <div className="next-step"><BulbOutlined /> {assist.next_step}</div>}
                  </div>
                )}
                <div className="side-facts">
                  {session.status === 'QUEUED_FOR_HUMAN' && (
                    <div><span className="faint">Priority</span>
                      <span><PriorityTag p={priorityOf(session, now)} />{priorityOf(session, now).reason && <span className="faint" style={{ marginLeft: 6, fontSize: 12 }}>{priorityOf(session, now).reason}</span>}</span></div>
                  )}
                  <div><span className="faint">AI turns before handover</span><b>{aiTurns}</b></div>
                  <div><span className="faint">{session.status === 'QUEUED_FOR_HUMAN' ? 'Waiting' : 'Handed over'}</span>
                    <b className={session.status === 'QUEUED_FOR_HUMAN' ? `wait ${waitInfo(session.updated_at, now).level}` : ''}>
                      {session.status === 'QUEUED_FOR_HUMAN' ? waitInfo(session.updated_at, now).text : dateTime(session.updated_at)}</b></div>
                </div>
                <div className="faint" style={{ fontSize: 11.5, marginTop: 10 }}>Written by AI from the transcript, without account data. Check it against the conversation.</div>
              </div>
            </div>

            <div className="panel">
              <div className="panel-head"><h2>Account</h2>{customer && <span className="hint">Customer #{customer.user_id}</span>}</div>
              {!mine ? (
                <div className="locked"><LockOutlined /><div><b>Hidden until you accept</b><span>Agents see a customer's account only while serving them. Each lookup is logged.</span></div></div>
              ) : customerErr ? (
                <div className="locked"><WarningOutlined /><div><b>Account not available</b><span>{customerErr}</span></div></div>
              ) : !customer ? <div className="panel-body"><Skeleton active paragraph={{ rows: 3 }} /></div> : (
                <>
                  <div className="acct-kpis">
                    <div><span className="faint">Total value</span><b className="num">{money(total)}</b></div>
                    <div><span className="faint">Profit / loss</span><b className={`num ${trend(pl)}`}>{signedMoney(pl)}</b>
                      <small className={trend(pl)}>{cost ? signedPct(pl / cost * 100) : ''}</small></div>
                  </div>
                  <div className="acct-list">
                    {[...holdings].sort((a, b) => b.currentValue - a.currentValue).map(h => (
                      <div key={h.fundCode} className="acct-row">
                        <div><b>{h.fundName || h.fundCode}</b><small className="faint">{h.fundCode}</small></div>
                        <div style={{ textAlign: 'right' }}>
                          <div className="num">{money(h.currentValue)}</div>
                          <small className={`num ${trend(h.totalProfitLoss)}`}>{signedMoney(h.totalProfitLoss)}</small>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>

            <div className="panel guidance">
              <div className="panel-body">
                <b><UserOutlined /> Agent guidance</b>
                <ul>
                  <li>Confirm what the customer needs; the AI transcript is above.</li>
                  <li>No personal buy or sell recommendations. Explain facts, fees and processes.</li>
                  <li>Never ask for a password or one-time code.</li>
                  <li>Account changes and complaints follow the standard process.</li>
                </ul>
              </div>
            </div>
          </>
        ) : (
          <div className="panel"><div className="empty-note">Customer details appear here.</div></div>
        )}
      </aside>
    </div>
  )
}

export default Inbox
