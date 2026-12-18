import React, { useState } from 'react'
import { Form, Input, Button, Alert } from 'antd'
import { UserOutlined, LockOutlined, DashboardOutlined, CustomerServiceOutlined, SafetyCertificateOutlined } from '@ant-design/icons'
import axios from 'axios'
import { saveLogin } from '../lib/auth'
import { errorText } from '../lib/api'
import { Logo } from '../components/Shell'

const Login = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const onFinish = async (values) => {
    setLoading(true); setError('')
    try {
      const { data } = await axios.post('/api/admin/user/login', values)
      if (!data?.accessToken) throw new Error('Sign-in failed')
      saveLogin(data)
    } catch (e) {
      setError(e?.response?.status === 401 || e?.response?.status === 500 ? 'Wrong username or password.' : errorText(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="staff-login">
      <aside className="staff-login-brand">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}><Logo /><b style={{ fontSize: 16 }}>Fund Marketplace</b></div>
        <div>
          <h2>Staff console</h2>
          <p>One sign-in for the people who run the platform. What you see depends on your role.</p>
          <div className="ws-cards">
            <div className="ws-card"><DashboardOutlined /><div><b>Admin workspace</b><span>Funds, orders, customers, and the knowledge base the assistant answers from, with document review.</span></div></div>
            <div className="ws-card"><CustomerServiceOutlined /><div><b>Support workspace</b><span>Customers the assistant handed over, with the full AI conversation and their account.</span></div></div>
            <div className="ws-card"><SafetyCertificateOutlined /><div><b>Least privilege</b><span>Agents see an account only while serving that customer. Every lookup is logged.</span></div></div>
          </div>
        </div>
        <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.45)' }}>Authorized staff only.</div>
      </aside>
      <main className="staff-login-main">
        <div className="staff-login-form">
          <h1>Sign in</h1>
          <p className="muted" style={{ marginTop: 0 }}>Use your staff account.</p>
          {error && <Alert type="error" showIcon message={error} style={{ margin: '16px 0' }} />}
          <Form layout="vertical" size="large" requiredMark={false} onFinish={onFinish} style={{ marginTop: 20 }}>
            <Form.Item name="username" label="Username" rules={[{ required: true, message: 'Enter your username' }]}>
              <Input prefix={<UserOutlined className="faint" />} autoComplete="username" />
            </Form.Item>
            <Form.Item name="password" label="Password" rules={[{ required: true, message: 'Enter your password' }]}>
              <Input.Password prefix={<LockOutlined className="faint" />} autoComplete="current-password" />
            </Form.Item>
            <Button type="primary" htmlType="submit" block loading={loading}>Sign in</Button>
          </Form>
        </div>
      </main>
    </div>
  )
}

export default Login
