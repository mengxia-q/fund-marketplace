import request from '@/utils/request'

// The backend takes the user from the access token, so these calls take no user id.
export const getUserHoldings = () => {
    return request.get('/asset/holdings')
}

export const getUserTotalAsset = () => {
    return request.get('/asset/total')
}
