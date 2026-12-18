import React, { useState } from 'react'
import { Form, Input, Button, App } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useNavigate, useLocation, Link } from 'react-router-dom'
import { login } from '@/api/user'
import { useAuthStore } from '@/store/auth'
import AuthLayout from './AuthLayout'

const Login: React.FC = () => {
    const navigate = useNavigate()
    const location = useLocation() as { state?: { from?: { pathname?: string; search?: string } } }
    const { message } = App.useApp()
    const setTokens = useAuthStore(state => state.setTokens)
    const setUser = useAuthStore(state => state.setUser)
    const [loading, setLoading] = useState(false)

    const onFinish = async (values: { username: string; password: string }) => {
        setLoading(true)
        try {
            const res: any = await login(values)
            // The user service returns the LoginResponse directly, not wrapped in { code, data }.
            if (res && res.token) {
                const { token, refreshToken, id, username, email, riskLevel } = res
                setTokens(token, refreshToken)
                setUser({ id, username, email, riskLevel })
                message.success('Signed in')
                const from = location.state?.from
                navigate(from?.pathname ? `${from.pathname}${from.search ?? ''}` : '/', { replace: true })
            } else {
                message.error(res?.message || 'Sign-in failed')
            }
        } catch (error) {
            console.error(error)
        } finally {
            setLoading(false)
        }
    }

    return (
        <AuthLayout title="Sign in" subtitle="Welcome back. Sign in to see your portfolio and talk to the assistant.">
            <Form layout="vertical" size="large" onFinish={onFinish} requiredMark={false} style={{ marginTop: 28 }}>
                <Form.Item name="username" label="Username" rules={[{ required: true, message: 'Enter your username' }]}>
                    <Input prefix={<UserOutlined className="faint" />} placeholder="Username" autoComplete="username" />
                </Form.Item>
                <Form.Item name="password" label="Password" rules={[{ required: true, message: 'Enter your password' }]}>
                    <Input.Password prefix={<LockOutlined className="faint" />} placeholder="Password" autoComplete="current-password" />
                </Form.Item>
                <Button block type="primary" htmlType="submit" loading={loading} style={{ marginTop: 8 }}>Sign in</Button>
            </Form>
            <div className="auth-switch">New to Fund Marketplace? <Link to="/register">Open an account</Link></div>
        </AuthLayout>
    )
}

export default Login
