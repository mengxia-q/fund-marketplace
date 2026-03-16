import React from 'react'
import { TabBar } from 'antd-mobile'
import { useNavigate, useLocation } from 'react-router-dom'
import { HistogramOutline, UnorderedListOutline, PieOutline } from 'antd-mobile-icons'
import './BottomTabBar.css'

const BottomTabBar: React.FC = () => {
    const navigate = useNavigate()
    const location = useLocation()
    const { pathname } = location

    const setRouteActive = (value: string) => {
        navigate(value)
    }

    const tabs = [
        {
            key: '/',
            title: 'Markets',
            icon: <HistogramOutline />,
        },
        {
            key: '/orders',
            title: 'Orders',
            icon: <UnorderedListOutline />,
        },
        {
            key: '/portfolio',
            title: 'Portfolio',
            icon: <PieOutline />,
        },
    ]

    return (
        <div className="bottom-tab-bar">
            <TabBar activeKey={pathname} onChange={value => setRouteActive(value)}>
                {tabs.map(item => (
                    <TabBar.Item key={item.key} icon={item.icon} title={item.title} />
                ))}
            </TabBar>
        </div>
    )
}

export default BottomTabBar
