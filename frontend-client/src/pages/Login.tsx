import React, { useState } from 'react'
import { Form, Input, Button, Toast } from 'antd-mobile'
import { useNavigate } from 'react-router-dom'
import { login } from '@/api/user'
import { useAuthStore } from '@/store/auth'
import './Login.css'

const Login: React.FC = () => {
    const navigate = useNavigate()
    const setTokens = useAuthStore(state => state.setTokens)
    const setUser = useAuthStore(state => state.setUser)
    const [loading, setLoading] = useState(false)

    const onFinish = async (values: any) => {
        setLoading(true)
        try {
            const res: any = await login(values)
            // Backend returns the LoginResponse object directly, not wrapped in { code: 200, data: ... }
            if (res && res.token) {
                const { token, refreshToken, id, username, email, riskLevel } = res
                setTokens(token, refreshToken)
                setUser({ id, username, email, riskLevel })
                Toast.show({
                    content: 'Login successful',
                    icon: 'success'
                })
                navigate('/')
            } else {
                Toast.show({
                    content: res.message || 'Login failed',
                    icon: 'fail'
                })
            }
        } catch (error) {
            console.error(error)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="login-page">
            <div className="login-header">
                <h1>Welcome Back</h1>
                <p>Sign in to continue to Fund Marketplace</p>
            </div>

            <Form
                layout="horizontal"
                onFinish={onFinish}
                footer={
                    <Button block type="submit" color="primary" size="large" loading={loading}>
                        Sign In
                    </Button>
                }
            >
                <Form.Item
                    name="username"
                    label="Username"
                    rules={[{ required: true, message: 'Username is required' }]}
                >
                    <Input placeholder="Enter username" />
                </Form.Item>
                <Form.Item
                    name="password"
                    label="Password"
                    rules={[{ required: true, message: 'Password is required' }]}
                >
                    <Input placeholder="Enter password" type="password" />
                </Form.Item>
            </Form>

            <div className="login-footer">
                Don't have an account? <span onClick={() => navigate('/register')}>Sign Up</span>
            </div>
        </div>
    )
}

export default Login
