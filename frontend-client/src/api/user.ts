import request from '@/utils/request'

export const login = (data: any) => {
    return request.post('/public/user/login', data)
}

export const register = (data: any) => {
    return request.post('/public/user/register', data)
}

export const getUserInfo = (username: string) => {
    return request.get(`/public/user/${username}`)
}

export const logout = () => {
    return request.post('/public/user/logout')
}
