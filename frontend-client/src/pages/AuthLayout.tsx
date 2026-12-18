import React from 'react'
import { Link } from 'react-router-dom'
import { SafetyCertificateOutlined, LineChartOutlined, MessageOutlined } from '@ant-design/icons'
import { BrandMark } from '@/layouts/MainLayout'
import './Login.css'

// Split screen for sign-in and registration: brand panel on the left, the form on the right.
const AuthLayout: React.FC<{ title: string; subtitle: string; children: React.ReactNode }> = ({ title, subtitle, children }) => (
    <div className="auth">
        <aside className="auth-brand">
            <Link to="/"><BrandMark light /></Link>
            <div className="auth-pitch">
                <h2>Invest with clarity.</h2>
                <p>Fifteen funds across index, equity, hybrid and bond strategies, your portfolio at a glance, and an assistant that answers from your own account data.</p>
                <ul>
                    <li><LineChartOutlined /> Daily NAV and full price history for every fund</li>
                    <li><MessageOutlined /> Answers with sources; a person takes over when needed</li>
                    <li><SafetyCertificateOutlined /> Your data stays yours: the assistant only sees your own account</li>
                </ul>
            </div>
            <div className="auth-foot">Demonstration platform · fund data is synthetic</div>
        </aside>
        <main className="auth-main">
            <div className="auth-form">
                <div className="auth-mobile-brand"><BrandMark /></div>
                <h1>{title}</h1>
                <p className="muted">{subtitle}</p>
                {children}
            </div>
        </main>
    </div>
)

export default AuthLayout
