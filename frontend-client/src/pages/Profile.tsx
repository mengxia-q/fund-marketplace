import React from 'react'
import { List, Button, Avatar } from 'antd-mobile'
import { UserOutline, SetOutline, BillOutline, LockOutline } from 'antd-mobile-icons'
import { useNavigate } from 'react-router-dom'
import './Profile.css'

const Profile: React.FC = () => {
    const navigate = useNavigate()

    return (
        <div className="profile-page">
            <div className="profile-header">
                <Avatar src="" style={{ '--size': '64px', '--border-radius': '50%' }} />
                <div className="profile-info">
                    <div className="profile-name">John Doe</div>
                    <div className="profile-email">john.doe@example.com</div>
                    <div className="profile-risk">Risk Level: R3-Balanced</div>
                </div>
            </div>

            <List mode="card" header="Account">
                <List.Item prefix={<UserOutline />} onClick={() => { }}>
                    Personal Information
                </List.Item>
                <List.Item prefix={<LockOutline />} onClick={() => { }}>
                    Security & Password
                </List.Item>
                <List.Item prefix={<BillOutline />} onClick={() => { }}>
                    Bank Accounts
                </List.Item>
            </List>

            <List mode="card" header="Settings">
                <List.Item prefix={<SetOutline />} onClick={() => { }}>
                    App Settings
                </List.Item>
            </List>

            <div className="logout-section">
                <Button block color="danger" fill="outline" onClick={() => navigate('/login')}>
                    Log Out
                </Button>
            </div>
        </div>
    )
}

export default Profile
