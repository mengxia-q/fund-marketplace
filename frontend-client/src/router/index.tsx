import React from 'react'
import { createBrowserRouter } from 'react-router-dom'

// Lazy load pages
const Markets = React.lazy(() => import('@/pages/Markets'))
const FundDetail = React.lazy(() => import('@/pages/FundDetail'))
const Orders = React.lazy(() => import('@/pages/Orders'))
const Portfolio = React.lazy(() => import('@/pages/Portfolio'))
const Profile = React.lazy(() => import('@/pages/Profile'))
const Chat = React.lazy(() => import('@/pages/Chat'))
const Login = React.lazy(() => import('@/pages/Login'))
const Register = React.lazy(() => import('@/pages/Register'))

const MainLayout = React.lazy(() => import('@/layouts/MainLayout'))
const RequireAuth = React.lazy(() => import('@/components/RequireAuth'))

const router = createBrowserRouter([
    {
        path: '/',
        element: <MainLayout />,
        children: [
            {
                path: '',
                element: <Markets />,
            },
            {
                path: 'orders',
                element: <RequireAuth><Orders /></RequireAuth>,
            },
            {
                path: 'portfolio',
                element: <RequireAuth><Portfolio /></RequireAuth>,
            },
            {
                path: 'profile',
                element: <RequireAuth><Profile /></RequireAuth>,
            },
            {
                path: 'chat',
                element: <RequireAuth><Chat /></RequireAuth>,
            }
        ]
    },
    {
        path: '/fund/:id',
        element: <FundDetail />,
    },
    {
        path: '/login',
        element: <Login />,
    },
    {
        path: '/register',
        element: <Register />,
    }
])

export default router
