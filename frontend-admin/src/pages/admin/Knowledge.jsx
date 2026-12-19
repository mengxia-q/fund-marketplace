import React, { useEffect, useMemo, useState } from 'react'
import {
  Table, Button, Segmented, Drawer, Upload, Select, Input, Tooltip, Popconfirm, Descriptions, Alert, Skeleton, Switch, App, Empty,
} from 'antd'
import {
  UploadOutlined, InboxOutlined, CheckOutlined, CloseOutlined, DeleteOutlined, FileTextOutlined, SearchOutlined, SafetyCertificateOutlined,
} from '@ant-design/icons'
import api, { errorText } from '../../lib/api'
import { loadDocuments } from '../../lib/data'
import { can, getSession } from '../../lib/auth'
import { DocStatus, Audience, AUDIENCE, Kpi } from '../../components/bits'
import { dateTime } from '../../lib/format'

const docTitle = (d) => d.title || d.source

const Knowledge = () => {
  const { message } = App.useApp()
  const me = getSession()?.username
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(true)
  const [view, setView] = useState('queue')
  const [q, setQ] = useState('')

  const [uploadOpen, setUploadOpen] = useState(false)
  const [audience, setAudience] = useState('internal')
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)

  const [reviewing, setReviewing] = useState(null)
  const [content, setContent] = useState(null)
  const [note, setNote] = useState('')
  const [deciding, setDeciding] = useState('')

  const [query, setQuery] = useState('')
  const [customerView, setCustomerView] = useState(true)
  const [resultView, setResultView] = useState(true)
  const [results, setResults] = useState(null)
  const [searching, setSearching] = useState(false)

  const load = () => { setLoading(true); loadDocuments().then(setDocs).catch(e => message.error(errorText(e))).finally(() => setLoading(false)) }
  useEffect(load, [])

  const pending = docs.filter(d => d.status === 'pending')
  const visible = docs.filter(d => d.status === 'approved' && (d.audience === 'public' || d.audience === 'customer'))
  useEffect(() => { if (!loading && !pending.length && view === 'queue') setView('all') }, [loading])

  const rows = useMemo(() => (view === 'queue' ? pending : docs)
    .filter(d => !q || `${docTitle(d)} ${d.source} ${d.fund_code || ''}`.toLowerCase().includes(q.toLowerCase()))
    .sort((a, b) => (b.uploaded_at || '').localeCompare(a.uploaded_at || '') || docTitle(a).localeCompare(docTitle(b))), [docs, view, q])

  const upload = async () => {
    const form = new FormData()
    form.append('file', file)
    form.append('audience', audience)
    setUploading(true)
    try {
      await api.post('/api/v1/reports/upload', form, { timeout: 180000 })
      message.success(`${file.name} uploaded. It is waiting for review.`)
      setUploadOpen(false); setFile(null); setView('queue'); load()
    } catch (e) { message.error(errorText(e)) } finally { setUploading(false) }
  }

  const openReview = async (d) => {
    setReviewing(d); setNote(''); setContent(null)
    try { setContent((await api.get(`/api/v1/reports/${encodeURIComponent(d.source)}/content`)).chunks) }
    catch (e) { setContent([]); message.error(errorText(e)) }
  }

  const decide = async (decision) => {
    setDeciding(decision)
    try {
      await api.post(`/api/v1/reports/${encodeURIComponent(reviewing.source)}/review`, { decision, note })
      message.success(decision === 'approve' ? 'Approved: the assistant can now use it for customers.' : 'Rejected: customers will not see it.')
      setReviewing(null); load()
    } catch (e) { message.error(errorText(e)) } finally { setDeciding('') }
  }

  const remove = async (d) => {
    try { await api.delete(`/api/v1/reports/${encodeURIComponent(d.source)}`); message.success('Document deleted'); load() }
    catch (e) { message.error(errorText(e)) }
  }

  const search = async () => {
    if (!query.trim()) return
    setSearching(true)
    try {
      setResults((await api.post('/api/v1/reports/search', { query, rerank: true, customer_view: customerView })).results || [])
      setResultView(customerView)
    }
    catch (e) { message.error(errorText(e)) } finally { setSearching(false) }
  }

  const ownUpload = reviewing && reviewing.uploaded_by === me

  return (
    <>
      <div className="kpis">
        <Kpi label="Documents" value={docs.length} foot="Indexed for retrieval" />
        <Kpi label="Awaiting review" value={pending.length} alert={pending.length > 0} foot="Not used for customers yet" onClick={() => setView('queue')} />
        <Kpi label="Visible to customers" value={visible.length} foot="Approved · public or customer" />
        <Kpi label="Internal only" value={docs.filter(d => d.audience === 'internal').length} foot="Staff search only" />
      </div>

      <Alert type="info" showIcon icon={<SafetyCertificateOutlined />} style={{ marginBottom: 20 }}
             message="Every document is reviewed before the assistant may quote it to customers."
             description="New uploads start as Pending review. A second person with review rights approves or rejects them; you cannot approve your own upload. Internal documents never reach the customer chat, approved or not." />

      <div className="panel">
        <div className="panel-head">
          <Segmented value={view} onChange={setView} options={[
            { value: 'queue', label: `Review queue (${pending.length})` }, { value: 'all', label: `All documents (${docs.length})` }]} />
          <div className="toolbar">
            <Input allowClear prefix={<SearchOutlined className="faint" />} placeholder="Title, file or fund code" value={q} onChange={e => setQ(e.target.value)} style={{ width: 240 }} />
            {can('rag:upload') && <Button type="primary" icon={<UploadOutlined />} onClick={() => setUploadOpen(true)}>Upload document</Button>}
          </div>
        </div>
        <Table rowKey="source" loading={loading} dataSource={rows} size="middle" pagination={{ pageSize: 12, hideOnSinglePage: true }}
               locale={{ emptyText: <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={view === 'queue' ? 'Nothing waiting for review' : 'No documents'} /> }}
               columns={[
                 { title: 'Document', key: 'd', render: (_, d) => (
                   <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                     <FileTextOutlined style={{ color: '#8a95a5', fontSize: 18 }} />
                     <div style={{ minWidth: 0 }}>
                       <b style={{ display: 'block' }}>{docTitle(d)}</b>
                       <small className="faint">{d.source}{d.fund_code ? ` · fund ${d.fund_code}` : ''}{d.as_of ? ` · as of ${d.as_of}` : ''}</small>
                     </div>
                   </div>) },
                 { title: 'Audience', dataIndex: 'audience', render: v => <Audience value={v} /> },
                 { title: 'Status', dataIndex: 'status', render: s => <DocStatus status={s} /> },
                 { title: 'Uploaded', key: 'u', render: (_, d) => <span className="muted">{d.uploaded_by || '—'}<br /><small className="faint">{d.uploaded_at ? dateTime(d.uploaded_at) : ''}</small></span> },
                 { title: 'Reviewed', key: 'r', render: (_, d) => d.reviewed_by
                   ? <Tooltip title={d.review_note || undefined}><span className="muted">{d.reviewed_by}<br /><small className="faint">{dateTime(d.reviewed_at)}</small></span></Tooltip>
                   : <span className="faint">—</span> },
                 { key: 'act', align: 'right', render: (_, d) => (
                   <div style={{ display: 'flex', gap: 6, justifyContent: 'flex-end' }}>
                     <Button size="small" type={d.status === 'pending' && can('rag:approve') ? 'primary' : 'default'} onClick={() => openReview(d)}>
                       {d.status === 'pending' && can('rag:approve') ? 'Review' : 'Open'}
                     </Button>
                     {can('rag:delete') && (
                       <Popconfirm title="Delete this document?" description="It is removed from the index and from storage." okText="Delete" okButtonProps={{ danger: true }} onConfirm={() => remove(d)}>
                         <Button size="small" type="text" danger icon={<DeleteOutlined />} />
                       </Popconfirm>)}
                   </div>) },
               ]} />
      </div>

      {can('rag:search') && (
        <div className="panel">
          <div className="panel-head">
            <div><h2>Test retrieval</h2><div className="hint">Ask a question the way a customer would, and see which passages come back</div></div>
            <span className="muted" style={{ fontSize: 13 }}><Switch size="small" checked={customerView} onChange={setCustomerView} /> As a customer would see it</span>
          </div>
          <div className="panel-body">
            <Input.Search enterButton="Search" placeholder="e.g. What is the minimum investment for fund 000004?" value={query}
                          onChange={e => setQuery(e.target.value)} onSearch={search} loading={searching} />
            <div className="faint" style={{ fontSize: 12.5, marginTop: 8 }}>
              {customerView
                ? 'Customer view: the same search the assistant runs in the customer chat (approved Public and Customer documents only, re-ranked, top 4 passages). Use it to check that an approved document is found, and that a pending one is not.'
                : 'Staff view: every document, whatever its status or audience, re-ranked, top 5 passages.'}
            </div>
            {results && (results.length ? results.map((r, i) => (
              <div key={i} style={{ marginTop: 14, paddingTop: 14, borderTop: i ? '1px solid #edf0f4' : 0 }}>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                  <span className="rank-pill">#{i + 1}</span>
                  <b>{r.metadata?.title || r.metadata?.source}</b><Audience value={r.metadata?.audience} /><DocStatus status={r.metadata?.status} />
                  <span className="faint" style={{ marginLeft: 'auto', fontSize: 12 }}>relevance {Number(r.score).toFixed(2)}</span>
                </div>
                <div className="muted" style={{ fontSize: 13, lineHeight: 1.55 }}>{r.page_content.slice(0, 360)}{r.page_content.length > 360 ? '…' : ''}</div>
              </div>)) : <div className="empty-note">No passages{resultView ? ' visible to customers' : ''} match. {resultView ? 'The assistant would answer that it does not have this information.' : ''}</div>)}
          </div>
        </div>
      )}

      <Drawer title="Upload a document" width={480} open={uploadOpen} onClose={() => setUploadOpen(false)}
              extra={<Button type="primary" disabled={!file} loading={uploading} onClick={upload}>Upload for review</Button>}>
        <p className="muted" style={{ marginTop: 0 }}>PDF or TXT, up to 20 MB. A TXT file may start with <code>Title:</code>, <code>Fund code:</code>, <code>As of:</code> and <code>Publisher:</code> lines; they are used in citations.</p>
        <div style={{ fontWeight: 500, margin: '16px 0 6px' }}>Who may read it</div>
        <Select value={audience} onChange={setAudience} style={{ width: '100%' }} size="large"
                options={Object.entries(AUDIENCE).map(([v, [label, , desc]]) => ({ value: v, label: <span><b>{label}</b> <span className="faint">· {desc}</span></span> }))} />
        <div style={{ marginTop: 18 }}>
          <Upload.Dragger accept=".pdf,.txt" maxCount={1} beforeUpload={f => { setFile(f); return false }} onRemove={() => setFile(null)}
                          fileList={file ? [{ uid: '1', name: file.name, status: 'done' }] : []}>
            <p className="ant-upload-drag-icon"><InboxOutlined style={{ color: '#0b2545' }} /></p>
            <p className="ant-upload-text">Click or drag a file here</p>
          </Upload.Dragger>
        </div>
        <Alert style={{ marginTop: 18 }} type="warning" showIcon message="The document starts as Pending review"
               description="The assistant will not use it for customers until someone else approves it." />
      </Drawer>

      <Drawer width={640} open={!!reviewing} onClose={() => setReviewing(null)}
              title={reviewing ? docTitle(reviewing) : ''}
              extra={reviewing && can('rag:approve') ? (
                <div style={{ display: 'flex', gap: 8 }}>
                  <Tooltip title={ownUpload ? 'You uploaded this document; another reviewer must decide.' : ''}>
                    <Button danger icon={<CloseOutlined />} disabled={ownUpload || reviewing?.status === 'rejected'} loading={deciding === 'reject'} onClick={() => decide('reject')}>Reject</Button>
                  </Tooltip>
                  <Tooltip title={ownUpload ? 'You uploaded this document; another reviewer must decide.' : ''}>
                    <Button type="primary" icon={<CheckOutlined />} disabled={ownUpload || reviewing?.status === 'approved'} loading={deciding === 'approve'} onClick={() => decide('approve')}>Approve</Button>
                  </Tooltip>
                </div>) : null}>
        {reviewing && (
          <>
            {ownUpload && <Alert type="warning" showIcon style={{ marginBottom: 16 }} message="You uploaded this document, so you cannot review it (four-eyes rule)." />}
            <Descriptions size="small" column={2} bordered items={[
              { label: 'Status', children: <DocStatus status={reviewing.status} /> },
              { label: 'Audience', children: <Audience value={reviewing.audience} /> },
              { label: 'File', children: reviewing.source, span: 2 },
              ...(reviewing.fund_code ? [{ label: 'Fund code', children: reviewing.fund_code }] : []),
              ...(reviewing.as_of ? [{ label: 'As of', children: reviewing.as_of }] : []),
              ...(reviewing.publisher ? [{ label: 'Publisher', children: reviewing.publisher, span: 2 }] : []),
              { label: 'Uploaded by', children: `${reviewing.uploaded_by || '—'}${reviewing.uploaded_at ? ` · ${dateTime(reviewing.uploaded_at)}` : ''}`, span: 2 },
              ...(reviewing.reviewed_by ? [{ label: 'Reviewed by', children: `${reviewing.reviewed_by} · ${dateTime(reviewing.reviewed_at)}${reviewing.review_note ? ` · “${reviewing.review_note}”` : ''}`, span: 2 }] : []),
            ]} />
            {can('rag:approve') && !ownUpload && (
              <Input.TextArea style={{ marginTop: 16 }} rows={2} maxLength={500} placeholder="Review note (optional): what you checked, or why you rejected it"
                              value={note} onChange={e => setNote(e.target.value)} />
            )}
            <div style={{ margin: '20px 0 8px', fontWeight: 600 }}>Indexed text{content ? ` · ${content.length} chunk${content.length === 1 ? '' : 's'}` : ''}</div>
            <p className="faint" style={{ marginTop: 0, fontSize: 12.5 }}>The document as stored for retrieval: about 1,000 characters per chunk, neighbouring chunks overlap. The assistant only ever sees these chunks, so check facts, dates and any instructions hidden in the text here.</p>
            {content === null ? <Skeleton active /> : content.map((c, i) => (
              <div key={i} style={{ padding: '10px 12px', marginBottom: 8, background: '#f7f9fb', border: '1px solid #edf0f4', borderRadius: 8, fontSize: 13, lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
                <div className="faint" style={{ fontSize: 11, marginBottom: 4 }}>Chunk {i + 1} of {content.length}{c.page !== null && c.page !== undefined ? ` · page ${c.page + 1}` : ''}</div>
                {c.text}
              </div>
            ))}
          </>
        )}
      </Drawer>
    </>
  )
}

export default Knowledge
