import type { Fund, Order, Asset } from '@/types/domain'

export const MOCK_FUNDS: Fund[] = [
    {
        id: '1',
        name: 'S&P 500 Index Fund',
        code: 'SPY',
        type: 'Index',
        riskLevel: 'R3',
        netValue: 450.23,
        dailyGrowthRate: 1.25,
        tags: ['Large Cap', 'US Market']
    },
    {
        id: '2',
        name: 'Nasdaq 100 ETF',
        code: 'QQQ',
        type: 'Index',
        riskLevel: 'R4',
        netValue: 380.12,
        dailyGrowthRate: -0.54,
        tags: ['Tech', 'Growth']
    },
    {
        id: '3',
        name: 'Total Bond Market',
        code: 'BND',
        type: 'Bond',
        riskLevel: 'R2',
        netValue: 75.40,
        dailyGrowthRate: 0.12,
        tags: ['Fixed Income']
    },
    {
        id: '4',
        name: 'Blue Chip Growth',
        code: 'BCG',
        type: 'Equity',
        riskLevel: 'R4',
        netValue: 120.55,
        dailyGrowthRate: 2.10,
        tags: ['High Growth']
    },
    {
        id: '5',
        name: 'Balanced Income Fund',
        code: 'BAL',
        type: 'Hybrid',
        riskLevel: 'R3',
        netValue: 55.20,
        dailyGrowthRate: 0.05,
        tags: ['Income']
    }
]

export const MOCK_ORDERS: Order[] = [
    {
        id: '101',
        fundName: 'S&P 500 Index Fund',
        fundCode: 'SPY',
        type: 'BUY',
        amount: 1000,
        status: 'FILLED',
        createTime: '2023-11-20 10:30:00'
    },
    {
        id: '102',
        fundName: 'Nasdaq 100 ETF',
        fundCode: 'QQQ',
        type: 'SELL',
        amount: 0,
        shares: 5.5,
        status: 'PENDING',
        createTime: '2023-11-21 14:15:00'
    }
]

export const MOCK_ASSETS: Asset[] = [
    {
        fundCode: 'SPY',
        fundName: 'S&P 500 Index Fund',
        totalShares: 10.5,
        currentValue: 4727.41,
        totalProfitLoss: 225.11,
        profitLossPercentage: 5.00
    },
    {
        fundCode: 'BND',
        fundName: 'Total Bond Market',
        totalShares: 50,
        currentValue: 3770.00,
        totalProfitLoss: -30.50,
        profitLossPercentage: -0.80
    }
]

export const generateMockHistory = (days: number) => {
    const data = []
    let value = 100
    const now = new Date()
    for (let i = days; i >= 0; i--) {
        const date = new Date(now)
        date.setDate(date.getDate() - i)
        const change = (Math.random() - 0.48) * 2 // Slight upward trend
        value = value + change
        data.push({
            date: date.toISOString().split('T')[0],
            value: value
        })
    }
    return data
}
