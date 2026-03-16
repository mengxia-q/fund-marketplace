import request from '@/utils/request'

export const createOrder = (data: { fundCode: string; amount: number; type: 'BUY' | 'SELL' }) => {
    return request.post('/public/order/create', data)
}

export const getOrderList = (userId: string) => {
    return request.get(`/public/order/user/${userId}`)
}

export const getOrderDetail = (id: string) => {
    return request.get(`/public/order/${id}`)
}
