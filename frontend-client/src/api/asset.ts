import request from '@/utils/request'

export const getUserHoldings = (userId: string) => {
    return request.get(`/public/asset/holdings/${userId}`)
}

export const getUserTotalAsset = (userId: string) => {
    return request.get(`/public/asset/total/${userId}`)
}
