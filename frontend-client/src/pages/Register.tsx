import React, { useState } from 'react'
import { Form, Input, Button, App } from 'antd'
import { useNavigate, Link } from 'react-router-dom'
import { register } from '@/api/user'
import AuthLayout from './AuthLayout'

const Register: React.FC = () => {
    const navigate = useNavigate()
    const { message } = App.useApp()
    const [loading, setLoading] = useState(false)

    const onFinish = async (values: any) => {
        setLoading(true)
        try {
            const res: any = await register(values)
            // The user service returns the new User object directly.
            if (res && res.id) {
                message.success('Account created. Please sign in.')
                navigate('/login')
            } else {
                message.error(res?.message || 'Registration failed')
            }
        } catch (error) {
            console.error(error)
        } finally {
            setLoading(false)
        }
    }

    return (
        <AuthLayout title="Open an account" subtitle="It takes a minute. You can explore funds before you invest.">
            <Form layout="vertical" size="large" onFinish={onFinish} requiredMark={false} style={{ marginTop: 28 }}>
                <Form.Item name="username" label="Username" rules={[{ required: true, message: 'Choose a username' }]}>
                    <Input autoComplete="username" />
                </Form.Item>
                <Form.Item name="email" label="Email" rules={[{ required: true, type: 'email', message: 'Enter a valid email' }]}>
                    <Input autoComplete="email" />
                </Form.Item>
                <Form.Item name="password" label="Password" rules={[{ required: true, message: 'Choose a password' }]}>
                    <Input.Password autoComplete="new-password" />
                </Form.Item>
                <Form.Item name="confirmPassword" label="Confirm password" dependencies={['password']}
                           rules={[{ required: true, message: 'Confirm your password' },
                                   ({ getFieldValue }) => ({ validator: (_, v) => !v || getFieldValue('password') === v ? Promise.resolve() : Promise.reject(new Error('The passwords do not match')) })]}>
                    <Input.Password autoComplete="new-password" />
                </Form.Item>
                <Button block type="primary" htmlType="submit" loading={loading}>Create account</Button>
            </Form>
            <div className="auth-switch">Already have an account? <Link to="/login">Sign in</Link></div>
        </AuthLayout>
    )
}

export default Register
