import request from '@/utils/request'

// Orders are always placed and listed for the user in the access token; no user id is sent.
// The order service takes transactionType 0 (buy, with an amount in USD) or 1 (sell, with shares).
export const createOrder = (data: { fundCode: string; type: 'BUY' | 'SELL'; amount?: number; shares?: number }) => {
    const body = data.type === 'BUY'
        ? { fundCode: data.fundCode, transactionType: 0, amount: data.amount }
        : { fundCode: data.fundCode, transactionType: 1, shares: data.shares }
    return request.post('/order/create', body)
}

export const getOrderList = () => {
    return request.get('/order/my')
}

export const getOrderDetail = (id: string) => {
    return request.get(`/order/${id}`)
}
