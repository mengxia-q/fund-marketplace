export const money = (v, digits = 2) =>
  `$${Math.abs(v ?? 0).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`
export const signedMoney = (v) => `${(v ?? 0) >= 0 ? '+' : '-'}${money(v)}`
export const signedPct = (p, d = 2) => `${(p ?? 0) >= 0 ? '+' : ''}${(p ?? 0).toFixed(d)}%`
export const nav = (v) => `$${(v ?? 0).toFixed(4)}`
export const num = (v, d = 2) => (v ?? 0).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })
export const trend = (v) => ((v ?? 0) > 0 ? 'up' : (v ?? 0) < 0 ? 'down' : '')

export const dateTime = (s) => {
  if (!s) return '—'
  const d = new Date(s)
  return Number.isNaN(d.getTime()) ? s : d.toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export const timeAgo = (s) => {
  if (!s) return ''
  const sec = Math.max(0, (Date.now() - new Date(s).getTime()) / 1000)
  if (sec < 60) return 'just now'
  if (sec < 3600) return `${Math.floor(sec / 60)} min ago`
  if (sec < 86400) return `${Math.floor(sec / 3600)} h ago`
  return `${Math.floor(sec / 86400)} d ago`
}

export const RISK = { 1: 'Conservative', 2: 'Moderately conservative', 3: 'Balanced', 4: 'Growth', 5: 'Aggressive' }
export const riskText = (r) => (RISK[r] ? `R${r} · ${RISK[r]}` : r ?? '—')
