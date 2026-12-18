import api, { unwrap } from './api'
import { can, isSupportStaff } from './auth'

// Loaders return [] / null when the role has no access, so pages can render what they may show.
export const loadFunds = async () => (can('fund:view') ? unwrap(await api.get('/api/admin/product/list')) || [] : [])
export const loadOrders = async () => (can('order:view') ? unwrap(await api.get('/api/admin/order/all')) || [] : [])
export const loadCustomers = async () => (can('user:view') ? unwrap(await api.get('/api/admin/user/customer-list')) || [] : [])
export const loadDocuments = async () => (can('rag:view') ? (await api.get('/api/v1/reports'))?.documents || [] : [])
export const loadSupportSummary = async () => (isSupportStaff() ? await api.get('/api/support/summary') : null)

export const settle = async (loaders) => {
  const res = await Promise.allSettled(loaders.map(f => f()))
  return res.map(r => (r.status === 'fulfilled' ? r.value : undefined))
}
