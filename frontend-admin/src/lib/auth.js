// Staff session: tokens from the admin service, kept in localStorage. Permissions are read from
// the access token's `authorities` claim (roles and permission strings), which is what every
// backend checks; the UI only uses them to decide what to show.

const KEY = 'staff-session'

const decode = (token) => {
  try {
    const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    return JSON.parse(decodeURIComponent(escape(atob(payload))))
  } catch {
    return {}
  }
}

let listeners = []
export const onAuthChange = (fn) => { listeners.push(fn); return () => { listeners = listeners.filter(l => l !== fn) } }

export const getSession = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || null } catch { return null }
}

export const setSession = (s) => {
  if (s) localStorage.setItem(KEY, JSON.stringify(s)); else localStorage.removeItem(KEY)
  listeners.forEach(l => l(s))
}

export const saveLogin = (res) => setSession({
  accessToken: res.accessToken,
  refreshToken: res.refreshToken,
  username: res.username || res.user?.username,
  roles: (res.user?.roles || []).map(r => r.name),
})

export const authorities = () => {
  const s = getSession()
  return s?.accessToken ? (decode(s.accessToken).authorities || []) : []
}

export const can = (perm) => authorities().includes(perm)
export const canAny = (perms) => perms.some(can)

export const SUPPORT_AUTH = ['ROLE_ADMIN', 'ROLE_SUPPORT', 'support:chat']
export const ADMIN_AUTH = ['fund:view', 'order:view', 'user:view', 'rag:view']
export const isSupportStaff = () => canAny(SUPPORT_AUTH)
export const isAdminStaff = () => canAny(ADMIN_AUTH)

export const roleLabel = () => {
  const a = authorities()
  if (a.includes('ROLE_ADMIN')) return 'Administrator'
  if (a.includes('ROLE_COMPLIANCE')) return 'Compliance reviewer'
  if (a.includes('ROLE_SUPPORT')) return 'Support agent'
  if (a.includes('ROLE_PRODUCT_MANAGER')) return 'Product manager'
  return 'Staff'
}
