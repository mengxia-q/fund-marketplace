import React, { useState } from 'react'
import { Form, Input, Button, Toast } from 'antd-mobile'
import { useNavigate } from 'react-router-dom'
import { register } from '@/api/user'
import './Login.css' // Reuse login styles

const Register: React.FC = () => {
    const navigate = useNavigate()
    const [loading, setLoading] = useState(false)

    const onFinish = async (values: any) => {
        setLoading(true)
        try {
            const res: any = await register(values)
            // Backend returns the User object directly
            if (res && res.id) {
                Toast.show({
                    content: 'Registration successful',
                    icon: 'success'
                })
                navigate('/login')
            } else {
                Toast.show({
                    content: res.message || 'Registration failed',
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
                <h1>Create Account</h1>
                <p>Join Fund Marketplace today</p>
            </div>

            <Form
                layout="horizontal"
                onFinish={onFinish}
                footer={
                    <Button block type="submit" color="primary" size="large" loading={loading}>
                        Sign Up
                    </Button>
                }
            >
                <Form.Item
                    name="username"
                    label="Username"
                    rules={[{ required: true, message: 'Username is required' }]}
                >
                    <Input placeholder="Choose a username" />
                </Form.Item>
                <Form.Item
                    name="email"
                    label="Email"
                    rules={[{ required: true, type: 'email', message: 'Valid email is required' }]}
                >
                    <Input placeholder="Enter your email" />
                </Form.Item>
                <Form.Item
                    name="password"
                    label="Password"
                    rules={[{ required: true, message: 'Password is required' }]}
                >
                    <Input placeholder="Choose a password" type="password" />
                </Form.Item>
                <Form.Item
                    name="confirmPassword"
                    label="Confirm"
                    rules={[
                        { required: true, message: 'Please confirm password' },
                        ({ getFieldValue }) => ({
                            validator(_, value) {
                                if (!value || getFieldValue('password') === value) {
                                    return Promise.resolve()
                                }
                                return Promise.reject(new Error('Passwords do not match'))
                            },
                        }),
                    ]}
                >
                    <Input placeholder="Confirm password" type="password" />
                </Form.Item>
            </Form>

            <div className="login-footer">
                Already have an account? <span onClick={() => navigate('/login')}>Sign In</span>
            </div>
        </div>
    )
}

export default Register
