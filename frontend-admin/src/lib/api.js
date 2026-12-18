import axios from 'axios'
import { getSession, setSession } from './auth'

// Paths are written in full: /api/admin/... and /api/order/... go to the Java services (nginx strips
// /api), /api/v1/... to the AI service, /api/support/... to the support service.
const api = axios.create({ timeout: 20000 })

api.interceptors.request.use(cfg => {
  const s = getSession()
  if (s?.accessToken) cfg.headers.Authorization = `Bearer ${s.accessToken}`
  return cfg
})

let refreshing = null
const refresh = () => {
  if (!refreshing) {
    refreshing = (async () => {
      const s = getSession()
      if (!s?.refreshToken) throw new Error('no refresh token')
      const { data } = await axios.post('/api/admin/user/refresh', { refreshToken: s.refreshToken })
      if (!data?.accessToken) throw new Error('refresh failed')
      setSession({ ...s, accessToken: data.accessToken, refreshToken: data.refreshToken || s.refreshToken })
      return data.accessToken
    })().finally(() => { refreshing = null })
  }
  return refreshing
}

api.interceptors.response.use(r => r.data, async err => {
  const cfg = err.config
  if (err.response?.status === 401 && cfg && !cfg._retry) {
    cfg._retry = true
    try {
      const t = await refresh()
      cfg.headers.Authorization = `Bearer ${t}`
      return api(cfg)
    } catch {
      setSession(null)
    }
  }
  return Promise.reject(err)
})

export const errorText = (e) => e?.response?.data?.detail || e?.response?.data?.message || e?.message || 'Request failed'

export const unwrap = (res) => (res && typeof res === 'object' && 'code' in res && 'data' in res ? res.data : res)

export const freshToken = async () => {
  // WebSockets cannot refresh on 401, so make sure the token is valid before connecting.
  try { await api.get('/api/support/summary') } catch { /* refresh happens in the interceptor */ }
  return getSession()?.accessToken
}

export default api
