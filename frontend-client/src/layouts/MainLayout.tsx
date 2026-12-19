import React from 'react'
import { Outlet, useLocation, useNavigate, Link } from 'react-router-dom'
import { Avatar, Button, Dropdown } from 'antd'
import type { MenuProps } from 'antd'
import {
    LineChartOutlined, PieChartOutlined, UnorderedListOutlined, MessageOutlined,
    UserOutlined, LogoutOutlined, DownOutlined,
} from '@ant-design/icons'
import { useAuthStore } from '@/store/auth'
import { BRAND, DISPLAY_NAME } from '@/constants/account'
import './MainLayout.css'

const NAV = [
    { key: '/', label: 'Markets', icon: <LineChartOutlined /> },
    { key: '/portfolio', label: 'Portfolio', icon: <PieChartOutlined /> },
    { key: '/orders', label: 'Orders', icon: <UnorderedListOutlined /> },
    { key: '/chat', label: 'Assistant', icon: <MessageOutlined /> },
]

export const BrandMark: React.FC<{ light?: boolean }> = ({ light }) => (
    <span className={`brand${light ? ' light' : ''}`}>
        <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
            <rect width="28" height="28" rx="7" fill={light ? '#ffffff' : '#0b2545'} />
            <path d="M7 18.5 L11.5 13.5 L15 16.5 L21 9.5" stroke={light ? '#0b2545' : '#ffffff'} strokeWidth="2.2"
                  fill="none" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="21" cy="9.5" r="2" fill="#b08d57" />
        </svg>
        <span className="brand-name">{BRAND}</span>
    </span>
)

const activeKey = (pathname: string) => {
    if (pathname.startsWith('/fund/') || pathname === '/') return '/'
    return NAV.find(n => n.key !== '/' && pathname.startsWith(n.key))?.key ?? ''
}

const MainLayout: React.FC = () => {
    const { pathname } = useLocation()
    const navigate = useNavigate()
    const { token, user, logout } = useAuthStore()
    const current = activeKey(pathname)
    const isChat = pathname === '/chat'

    const userMenu: MenuProps['items'] = [
        { key: 'who', label: <div className="menu-who"><b>{DISPLAY_NAME}</b><span>{user?.email || user?.username}</span></div>, disabled: true },
        { type: 'divider' },
        { key: 'profile', icon: <UserOutlined />, label: 'Profile & settings', onClick: () => navigate('/profile') },
        { key: 'logout', icon: <LogoutOutlined />, label: 'Log out', onClick: () => { logout(); navigate('/login') } },
    ]

    return (
        <div className={`shell${isChat ? ' shell-chat' : ''}`}>
            <header className="topbar">
                <div className="topbar-inner">
                    <Link to="/" className="brand-link"><BrandMark light /></Link>
                    <nav className="topnav">
                        {NAV.map(item => (
                            <Link key={item.key} to={item.key} className={current === item.key ? 'active' : ''}>
                                {item.label}
                            </Link>
                        ))}
                    </nav>
                    <div className="topbar-right">
                        {token ? (
                            <Dropdown menu={{ items: userMenu }} placement="bottomRight" trigger={['click']}>
                                <button className="user-chip" type="button">
                                    <Avatar size={30} style={{ background: '#b08d57', fontSize: 13 }}>
                                        {DISPLAY_NAME.split(' ').map(s => s[0]).join('')}
                                    </Avatar>
                                    <span className="user-name">{DISPLAY_NAME}</span>
                                    <DownOutlined style={{ fontSize: 10, color: 'rgba(255,255,255,0.6)' }} />
                                </button>
                            </Dropdown>
                        ) : (
                            <div style={{ display: 'flex', gap: 8 }}>
                                <Button type="text" onClick={() => navigate('/login')}>Sign in</Button>
                                <Button type="primary" className="topbar-register" onClick={() => navigate('/register')}>Open an account</Button>
                            </div>
                        )}
                    </div>
                </div>
            </header>

            <main className="shell-main">
                <Outlet />
            </main>

            {!isChat && (
                <footer className="site-footer">
                    <div className="site-footer-inner">
                        <span>© 2026 {BRAND}. Demonstration platform; fund data is synthetic.</span>
                        <span>Investing involves risk. Past performance does not guarantee future results.</span>
                    </div>
                </footer>
            )}

            <nav className="bottomnav">
                {NAV.map(item => (
                    <Link key={item.key} to={item.key} className={current === item.key ? 'active' : ''}>
                        {item.icon}
                        <span>{item.label}</span>
                    </Link>
                ))}
            </nav>
        </div>
    )
}

export default MainLayout
