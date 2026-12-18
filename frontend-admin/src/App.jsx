import React, { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider, App as AntApp, Result, Button } from 'antd'
import enUS from 'antd/locale/en_US'
import { theme } from './theme'
import { getSession, onAuthChange, isAdminStaff, isSupportStaff, can } from './lib/auth'
import Shell from './components/Shell'
import Login from './pages/Login'
import Overview from './pages/admin/Overview'
import Funds from './pages/admin/Funds'
import Orders from './pages/admin/Orders'
import Customers from './pages/admin/Customers'
import Knowledge from './pages/admin/Knowledge'
import Inbox from './pages/support/Inbox'

const home = () => (isAdminStaff() ? '/admin' : isSupportStaff() ? '/support' : '/denied')

const Guard = ({ allow, children }) => (allow() ? children : (
  <Result status="403" title="No access" subTitle="Your staff role does not include this area."
          extra={<Button type="primary" href={home()}>Go to your workspace</Button>} />
))

function App() {
  const [session, setSessionState] = useState(getSession())
  useEffect(() => onAuthChange(setSessionState), [])
  const authed = !!session?.accessToken

  return (
    <ConfigProvider locale={enUS} theme={theme}>
      <AntApp>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={authed ? <Navigate to={home()} replace /> : <Login />} />
            <Route path="/denied" element={<Result status="403" title="No console access"
                   subTitle="This account has no admin or support role. Ask an administrator to assign one." />} />
            <Route element={authed ? <Shell /> : <Navigate to="/login" replace />}>
              <Route path="/" element={<Navigate to={home()} replace />} />
              <Route path="/admin" element={<Guard allow={isAdminStaff}><Overview /></Guard>} />
              <Route path="/admin/funds" element={<Guard allow={() => can('fund:view')}><Funds /></Guard>} />
              <Route path="/admin/orders" element={<Guard allow={() => can('order:view')}><Orders /></Guard>} />
              <Route path="/admin/customers" element={<Guard allow={() => can('user:view')}><Customers /></Guard>} />
              <Route path="/admin/knowledge" element={<Guard allow={() => can('rag:view')}><Knowledge /></Guard>} />
              <Route path="/support" element={<Guard allow={isSupportStaff}><Inbox /></Guard>} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  )
}

export default App
