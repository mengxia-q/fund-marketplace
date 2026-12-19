import request from '@/utils/request'

export const getProductList = () => {
    return request.get('/public/product/list')
}

export const getProductDetail = (id: string) => {
    return request.get(`/public/product/${id}`)
}

export const getProductHistory = (fundCode: string) => {
    return request.get(`/public/product/${fundCode}/history`)
}

export const getProductByCode = (code: string) => {
    return request.get(`/public/product/code/${code}`)
}

// Daily closes of the S&P 500 and Nasdaq-100 from FRED: market context, not fund data.
export const getMarketIndices = () => {
    return request.get('/public/market/indices')
}
