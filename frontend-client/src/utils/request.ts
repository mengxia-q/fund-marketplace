import axios from 'axios'
import { useAuthStore } from '@/store/auth'
import { Toast } from 'antd-mobile'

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
                const refreshToken = useAuthStore.getState().refreshToken
                if (!refreshToken) {
                    throw new Error('No refresh token')
                }

                // Call refresh token API
                // Note: We use a separate axios instance to avoid infinite loops
                const response = await axios.post('/api/public/user/refresh', null, {
                    headers: {
                        Authorization: `Bearer ${refreshToken}`
                    }
                })

                const { access_token, refresh_token } = response.data.data

                useAuthStore.getState().setTokens(access_token, refresh_token)

                // Update header and retry original request
                originalRequest.headers.Authorization = `Bearer ${access_token}`
                return request(originalRequest)
            } catch (refreshError) {
                // Refresh failed, logout
                useAuthStore.getState().logout()
                Toast.show({
                    content: 'Session expired. Please login again.',
                    icon: 'fail'
                })
                window.location.href = '/login'
                return Promise.reject(refreshError)
            }
        }

        // Handle other errors
        const message = error.response?.data?.message || error.message || 'Network Error'
        Toast.show({
            content: message,
            icon: 'fail'
        })

        return Promise.reject(error)
    }
)

export default request
