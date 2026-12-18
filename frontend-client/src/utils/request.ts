import axios from 'axios'
import { useAuthStore } from '@/store/auth'
import { message } from 'antd'

// Exchanges the refresh token for a new access token. The user service expects
// {"refreshToken": ...} in the body and returns the LoginResponse fields (token, refreshToken).
// Concurrent callers share one refresh.
let refreshing: Promise<string> | null = null

export const refreshAccessToken = (): Promise<string> => {
    if (!refreshing) {
        refreshing = (async () => {
            const refreshToken = useAuthStore.getState().refreshToken
            if (!refreshToken) throw new Error('No refresh token')
            const response = await axios.post('/api/public/user/refresh', { refreshToken })
            const { token, refreshToken: newRefreshToken } = response.data || {}
            if (!token) throw new Error('Refresh returned no token')
            useAuthStore.getState().setTokens(token, newRefreshToken || refreshToken)
            return token as string
        })().finally(() => { refreshing = null })
    }
    return refreshing
}

export const logoutAndRedirect = () => {
    useAuthStore.getState().logout()
    message.error('Your session has expired. Please sign in again.')
    window.location.href = '/login'
}

const request = axios.create({
    baseURL: '/api', // Proxy to http://localhost:9999
    timeout: 10000,
})

// Request interceptor
request.interceptors.request.use(
    (config) => {
        const token = useAuthStore.getState().token
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }
        return config
    },
    (error) => {
        return Promise.reject(error)
    }
)

// Response interceptor
request.interceptors.response.use(
    (response) => {
        return response.data
    },
    async (error) => {
        const originalRequest = error.config

        // Handle 401 Unauthorized (Token expired)
        if (error.response?.status === 401 && !originalRequest._retry) {
            originalRequest._retry = true

            try {
                const accessToken = await refreshAccessToken()
                originalRequest.headers.Authorization = `Bearer ${accessToken}`
                return request(originalRequest)
            } catch (refreshError) {
                logoutAndRedirect()
                return Promise.reject(refreshError)
            }
        }

        // Handle other errors
        const text = error.response?.data?.message || error.message || 'Network Error'
        message.error(text)

        return Promise.reject(error)
    }
)

export default request
