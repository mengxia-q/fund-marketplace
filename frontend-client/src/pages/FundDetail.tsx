import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { NavBar, Button, Tag, DotLoading, Toast } from 'antd-mobile'
import TrendChart from '@/components/TrendChart'
import TradeDrawer from '@/components/TradeDrawer'
import { getProductDetail, getProductHistory } from '@/api/product'
import { useAuthStore } from '@/store/auth'
import type { Fund } from '@/types/domain'
import './FundDetail.css'

const FundDetail: React.FC = () => {
    const { id } = useParams()
    const navigate = useNavigate()
    const [fund, setFund] = useState<Fund | null>(null)
    const [historyData, setHistoryData] = useState<{ date: string, value: number }[]>([])
    const [period, setPeriod] = useState('1M')
    const [loading, setLoading] = useState(true)

    // Trade Drawer State
    const [drawerVisible, setDrawerVisible] = useState(false)
    const [tradeType, setTradeType] = useState<'BUY' | 'SELL'>('BUY')

    // User Asset State
    const [userAsset, setUserAsset] = useState<any>(null)
    const user = useAuthStore(state => state.user)

    useEffect(() => {
        if (id) {
            fetchFundDetail(id)
        }
    }, [id])

    useEffect(() => {
        if (fund) {
            fetchHistory(fund.code)
            if (user?.id) {
                fetchUserAsset(fund.code)
            }
        }
    }, [fund, period, user])

    const fetchUserAsset = async (fundCode: string) => {
        if (!user?.id) return
        try {
            const { getUserHoldings } = await import('@/api/asset')
            const res: any = await getUserHoldings(user.id.toString())

            let assets: any[] = []
            if (Array.isArray(res)) {
                assets = res
            } else if (res.code === 200) {
                assets = res.data
            }

            const asset = assets.find((a: any) => a.fundCode === fundCode)
            setUserAsset(asset)
        } catch (error) {
            console.error('Failed to fetch user asset', error)
        }
    }

    const fetchFundDetail = async (id: string) => {
        try {
            // Check if id is a fund code (6 digits)
            const isCode = /^\d{6}$/.test(id)

            let res: any
            if (isCode) {
                const { getProductByCode } = await import('@/api/product')
                res = await getProductByCode(id)
            } else {
                res = await getProductDetail(id)
            }

            // Backend returns object directly
            let data = res
            if (res.code === 200) {
                data = res.data
            }

            if (data && data.id) {
                setFund({
                    ...data,
                    riskLevel: data.riskLevel || 'R3'
                })
            }
        } catch (error) {
            console.error(error)
            Toast.show('Failed to load fund detail')
        } finally {
            setLoading(false)
        }
    }

    const fetchHistory = async (code: string) => {
        try {
            const res: any = await getProductHistory(code)

            // Backend returns array directly
            let data = res
            if (res.code === 200) {
                data = res.data
            }

            if (Array.isArray(data)) {
                const mappedData = data.map((item: any) => ({
                    date: item.valueDate,
                    value: item.netValue
                }))
                setHistoryData(mappedData)
            }
        } catch (error) {
            console.error(error)
        }
    }

    const openTradeDrawer = (type: 'BUY' | 'SELL') => {
        setTradeType(type)
        setDrawerVisible(true)
    }

    if (loading) return (
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
            <DotLoading color="primary" />
        </div>
    )

    if (!fund) return <div>Fund not found</div>

    const isPositive = (fund.dailyGrowthRate ?? 0) >= 0
    const color = isPositive ? '#10b981' : '#ef4444' // Use actual hex colors for canvas
    const cssColor = isPositive ? 'var(--color-success)' : 'var(--color-danger)' // For CSS styling

    const getFilteredData = () => {
        if (!historyData.length) return []

        const now = new Date()
        let startDate = new Date()

        switch (period) {
            case '1M':
                startDate.setMonth(now.getMonth() - 1)
                break
            case '3M':
                startDate.setMonth(now.getMonth() - 3)
                break
            case '6M':
                startDate.setMonth(now.getMonth() - 6)
                break
            case '1Y':
                startDate.setFullYear(now.getFullYear() - 1)
                break
            case 'All':
                return historyData
            default:
                startDate.setMonth(now.getMonth() - 1)
        }

        return historyData.filter(item => new Date(item.date) >= startDate)
    }

    const filteredHistoryData = getFilteredData()

    return (
        <div className="fund-detail-page">
            <NavBar onBack={() => navigate(-1)} style={{ background: 'var(--color-surface)' }}>
                {fund.code}
            </NavBar>

            <div className="fund-header">
                <div className="fund-title">{fund.name}</div>
                <div className="fund-tags-row">
                    <Tag color="primary" fill="outline">{fund.type}</Tag>
                    <Tag color="default" fill="outline" style={{ marginLeft: 8 }}>{fund.riskLevel}</Tag>
                </div>
                <div className="fund-price-row">
                    <div className="fund-price">${(fund.netValue ?? 0).toFixed(4)}</div>
                    <div className="fund-change" style={{ color: cssColor }}>
                        {isPositive ? '+' : ''}{(fund.dailyGrowthRate ?? 0).toFixed(2)}%
                    </div>
                </div>
            </div>

            <div className="chart-section">
                <div className="period-selector">
                    {['1M', '3M', '1Y', 'All'].map(p => (
                        <div
                            key={p}
                            className={`period-item ${period === p ? 'active' : ''}`}
                            onClick={() => setPeriod(p)}
                        >
                            {p}
                        </div>
                    ))}
                </div>
                <TrendChart data={filteredHistoryData} color={color} height={250} />
            </div>

            <div className="fund-info-section">
                <h3>Fund Information</h3>
                <div className="info-row">
                    <span>Issuing Company</span>
                    <span>Vanguard</span>
                </div>
                <div className="info-row">
                    <span>Inception Date</span>
                    <span>2010-05-20</span>
                </div>
                <div className="info-row">
                    <span>Expense Ratio</span>
                    <span>0.03%</span>
                </div>
            </div>

            <div className="action-bar">
                <Button
                    block
                    color="danger"
                    size="large"
                    style={{ marginRight: 12 }}
                    onClick={() => openTradeDrawer('SELL')}
                >
                    Sell
                </Button>
                <Button
                    block
                    color="success"
                    size="large"
                    onClick={() => openTradeDrawer('BUY')}
                >
                    Buy
                </Button>
            </div>

            <TradeDrawer
                visible={drawerVisible}
                onClose={() => setDrawerVisible(false)}
                type={tradeType}
                fund={fund}
                userAsset={userAsset}
            />
        </div>
    )
}

export default FundDetail
