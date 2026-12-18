import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Avatar, Button, Tag } from 'antd'
import { UserOutlined, SafetyOutlined, BankOutlined, BellOutlined, LogoutOutlined, RightOutlined } from '@ant-design/icons'
import { useAuthStore } from '@/store/auth'
import { DISPLAY_NAME } from '@/constants/account'
import { riskText } from '@/utils/format'
import './Profile.css'

const SECTIONS = [
    { icon: <UserOutlined />, title: 'Personal information', text: 'Name, contact details and address' },
    { icon: <SafetyOutlined />, title: 'Security & password', text: 'Password and sign-in activity' },
    { icon: <BankOutlined />, title: 'Bank accounts', text: 'Linked accounts for deposits and withdrawals' },
    { icon: <BellOutlined />, title: 'Notifications', text: 'Order confirmations and statements' },
]

const Profile: React.FC = () => {
    const navigate = useNavigate()
    const { user, logout } = useAuthStore()
    const initials = DISPLAY_NAME.split(' ').map(s => s[0]).join('')

    return (
        <div className="page" style={{ maxWidth: 880 }}>
            <div className="page-head"><div><h1>Profile & settings</h1></div></div>

            <div className="panel profile-card">
                <Avatar size={64} style={{ background: '#0b2545', fontSize: 22 }}>{initials}</Avatar>
                <div className="profile-who">
                    <div className="profile-name">{DISPLAY_NAME}</div>
                    <div className="muted">{user?.email || user?.username}</div>
                    <div style={{ marginTop: 8, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        <Tag bordered={false} color="blue">Username: {user?.username}</Tag>
                        {user?.riskLevel ? <Tag bordered={false} color="gold">Risk profile: {riskText(user.riskLevel)}</Tag> : null}
                    </div>
                </div>
            </div>

            <div className="panel" style={{ marginTop: 20 }}>
                <div className="panel-head"><h2>Account</h2></div>
                {SECTIONS.map(s => (
                    <div key={s.title} className="profile-row">
                        <span className="profile-icon">{s.icon}</span>
                        <div style={{ flex: 1 }}>
                            <div style={{ fontWeight: 550 }}>{s.title}</div>
                            <div className="faint" style={{ fontSize: 13 }}>{s.text}</div>
                        </div>
                        <Tag bordered={false}>Coming soon</Tag>
                        <RightOutlined className="faint" />
                    </div>
                ))}
            </div>

            <div style={{ marginTop: 24 }}>
                <Button danger icon={<LogoutOutlined />} onClick={() => { logout(); navigate('/login') }}>Log out</Button>
            </div>
        </div>
    )
}

export default Profile
