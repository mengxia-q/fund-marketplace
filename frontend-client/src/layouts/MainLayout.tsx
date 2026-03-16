import React from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import BottomTabBar from '@/components/BottomTabBar'
import { NavBar } from 'antd-mobile'
import { useNavigate } from 'react-router-dom'
import { UserOutline, MessageOutline } from 'antd-mobile-icons'

const MainLayout: React.FC = () => {
    const location = useLocation()
    const navigate = useNavigate()

    // Routes that show the bottom tab bar
    const showTabBarRoutes = ['/', '/orders', '/portfolio']
    const showTabBar = showTabBarRoutes.includes(location.pathname)

    // Routes that show the top nav bar with back button
    // For main tabs, we might want a different header or no back button
    const isMainTab = showTabBarRoutes.includes(location.pathname)

    const getPageTitle = () => {
        switch (location.pathname) {
            case '/': return 'Markets'
            case '/orders': return 'Orders'
            case '/portfolio': return 'Portfolio'
            case '/profile': return 'Profile'
            default: return ''
        }
    }

    return (
        <div style={{ minHeight: '100vh', background: 'var(--color-background)', paddingBottom: showTabBar ? '50px' : '0' }}>
            {(isMainTab || location.pathname === '/profile') && (
                <NavBar
                    backArrow={!isMainTab}
                    onBack={() => navigate(-1)}
                    right={isMainTab ? (
                        <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                            <MessageOutline fontSize={24} onClick={() => navigate('/chat')} />
                            <UserOutline fontSize={24} onClick={() => navigate('/profile')} />
                        </div>
                    ) : null}
                    style={{ background: 'var(--color-surface)', borderBottom: '1px solid var(--color-border)' }}
                >
                    {getPageTitle()}
                </NavBar>
            )}

            <div style={{ padding: '12px' }}>
                <Outlet />
            </div>

            {showTabBar && <BottomTabBar />}
        </div>
    )
}

export default MainLayout
