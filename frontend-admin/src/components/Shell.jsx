import React, { useEffect, useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Layout, Menu, Avatar, Dropdown, Badge } from 'antd'
import {
  DashboardOutlined, FundOutlined, ShoppingCartOutlined, TeamOutlined, FileSearchOutlined,
  CustomerServiceOutlined, LogoutOutlined, AuditOutlined,
} from '@ant-design/icons'
import { getSession, setSession, can, isSupportStaff, isAdminStaff, roleLabel } from '../lib/auth'
import api from '../lib/api'

const { Sider, Content } = Layout

export const Logo = () => (
  <svg width="30" height="30" viewBox="0 0 28 28" aria-hidden="true">
    <rect width="28" height="28" rx="7" fill="#ffffff" />
    <path d="M7 18.5 L11.5 13.5 L15 16.5 L21 9.5" stroke="#0b2545" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="21" cy="9.5" r="2" fill="#b08d57" />
  </svg>
)

const ADMIN_MENU = [
  { key: '/admin', icon: <DashboardOutlined />, label: 'Overview', show: () => true },
  { key: '/admin/funds', icon: <FundOutlined />, label: 'Funds', show: () => can('fund:view') },
  { key: '/admin/orders', icon: <ShoppingCartOutlined />, label: 'Orders', show: () => can('order:view') },
  { key: '/admin/customers', icon: <TeamOutlined />, label: 'Customers', show: () => can('user:view') },
  { key: '/admin/knowledge', icon: <FileSearchOutlined />, label: 'Knowledge base', show: () => can('rag:view') },
]

const TITLES = {
  '/admin': 'Overview',
  '/admin/funds': 'Funds',
  '/admin/orders': 'Orders',
  '/admin/customers': 'Customers',
  '/admin/knowledge': 'Knowledge base',
  '/support': 'Support inbox',
}

const Shell = () => {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const session = getSession()
  const inSupport = pathname.startsWith('/support')
  const [queued, setQueued] = useState(0)
  const [pending, setPending] = useState(0)

  // Badges: customers waiting for a person, documents waiting for review.
  useEffect(() => {
    let alive = true
    const load = async () => {
      if (isSupportStaff()) {
        try { const s = await api.get('/api/support/summary'); if (alive) setQueued(s?.queued ?? 0) } catch { /* ignore */ }
      }
      if (can('rag:view')) {
        try {
          const r = await api.get('/api/v1/reports')
          if (alive) setPending((r?.documents || []).filter(d => d.status === 'pending').length)
        } catch { /* ignore */ }
      }
    }
    load()
    const t = setInterval(load, 15000)
    return () => { alive = false; clearInterval(t) }
  }, [])

  const adminItems = ADMIN_MENU.filter(i => i.show()).map(i => ({
    key: i.key, icon: i.icon,
    label: i.key === '/admin/knowledge' && pending
      ? <span style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>{i.label}<Badge count={pending} size="small" color="#b08d57" /></span>
      : i.label,
  }))
  const supportItems = [{
    key: '/support', icon: <CustomerServiceOutlined />,
    label: <span style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>Inbox{queued ? <Badge count={queued} size="small" /> : null}</span>,
  }]

  const logout = () => { setSession(null); navigate('/login') }
  const initials = (session?.username || 'S').slice(0, 2).toUpperCase()

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={236} className="sider">
        <div className="sider-brand">
          <Logo />
          <div><b>Fund Marketplace</b><small>Staff console</small></div>
        </div>
        <div className="workspace-switch">
          <button className={!inSupport ? 'on' : ''} disabled={!isAdminStaff()} onClick={() => navigate('/admin')}>Admin</button>
          <button className={inSupport ? 'on' : ''} disabled={!isSupportStaff()} onClick={() => navigate('/support')}>Support</button>
        </div>
        <div className="sider-section">{inSupport ? 'Customer support' : 'Operations'}</div>
        <Menu theme="dark" mode="inline" selectedKeys={[pathname]} items={inSupport ? supportItems : adminItems}
              onClick={({ key }) => navigate(key)} style={{ borderInlineEnd: 0 }} />
        <div className="sider-foot">
          <AuditOutlined /> Actions in this console are recorded with your staff account.
        </div>
      </Sider>
      <Layout>
        <header className="topbar">
          <div>
            <div className="crumb">{inSupport ? 'Support console' : 'Admin console'}</div>
            <h1>{TITLES[pathname] || ''}</h1>
          </div>
          <div className="topbar-right">
            <Dropdown trigger={['click']} menu={{ items: [{ key: 'out', icon: <LogoutOutlined />, label: 'Sign out', onClick: logout }] }}>
              <button className="who" type="button">
                <Avatar size={30} style={{ background: '#0b2545', fontSize: 12 }}>{initials}</Avatar>
                <div style={{ textAlign: 'left', lineHeight: 1.25 }}><b>{session?.username}</b><br /><span>{roleLabel()}</span></div>
              </button>
            </Dropdown>
          </div>
        </header>
        <Content className="content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default Shell
