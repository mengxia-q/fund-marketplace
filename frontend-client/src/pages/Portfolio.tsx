import React, { useState, useEffect } from 'react'
import { Card, List, DotLoading } from 'antd-mobile'
import ReactECharts from 'echarts-for-react'
import { useNavigate } from 'react-router-dom'

import { getUserHoldings, getUserTotalAsset } from '@/api/asset'
import { useAuthStore } from '@/store/auth'
import type { Asset } from '@/types/domain'
import './Portfolio.css'

const Portfolio: React.FC = () => {
    const navigate = useNavigate()
    const user = useAuthStore(state => state.user)
    const [assets, setAssets] = useState<Asset[]>([])
    const [totalAsset, setTotalAsset] = useState<any>(null)
    const [loading, setLoading] = useState(false)

    useEffect(() => {
        if (user) {
            fetchData()
        }
    }, [user])

    const fetchData = async () => {
        if (!user?.id) return

        setLoading(true)
        try {
            const [holdingsRes, totalRes]: any = await Promise.all([
                getUserHoldings(user.id.toString()),
                getUserTotalAsset(user.id.toString())
            ])

            // Backend returns data directly
            if (Array.isArray(holdingsRes)) {
                setAssets(holdingsRes)
            } else if (holdingsRes.code === 200) {
                setAssets(holdingsRes.data)
            }

            if (totalRes && totalRes.userId) {
                setTotalAsset(totalRes)
            } else if (totalRes.code === 200) {
                setTotalAsset(totalRes.data)
            }
        } catch (error) {
            console.error(error)
        } finally {
            setLoading(false)
        }
    }

    const totalEquity = totalAsset?.totalAssets || 0
    const totalPL = totalAsset?.totalProfitLoss || 0
    const isPositive = totalPL >= 0

    const pieOption = {
        tooltip: {
            trigger: 'item'
        },
        legend: {
            type: 'scroll',
            orient: 'vertical',
            left: '55%', // Start legend from slightly past middle
            top: 'middle',
            bottom: 20,
            textStyle: {
                color: '#fff',
                width: 130, // Limit text width
                overflow: 'truncate',
                ellipsis: '...'
            },
            tooltip: {
                show: true
            }
        },
        series: [
            {
                name: 'Asset Allocation',
                type: 'pie',
                radius: ['35%', '55%'], // Reduce outer radius slightly
                center: ['28%', '50%'], // Keep on left side
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#121212',
                    borderWidth: 2
                },
                label: {
                    show: false,
                    position: 'center'
                },
                emphasis: {
                    label: {
                        show: true,
                        fontSize: 14, // Smaller font to fit long names
                        fontWeight: 'bold',
                        color: '#fff',
                        formatter: '{b}\n{d}%' // Show name and percentage
                    }
                },
                labelLine: {
                    show: false
                },
                data: assets.map(asset => ({
                    value: asset.currentValue,
                    name: asset.fundName // Use fund name instead of code
                }))
            }
        ]
    }

    if (loading) return (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
            <DotLoading color="primary" />
        </div>
    )

    return (
        <div className="portfolio-page">
            <div className="asset-dashboard">
                <div className="label">Total Equity</div>
                <div className="total-equity">${totalEquity.toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                <div className="total-pl" style={{ color: isPositive ? 'var(--color-success)' : 'var(--color-danger)' }}>
                    {isPositive ? '+' : ''}{totalPL.toFixed(2)}
                </div>
            </div>

            <Card className="chart-card">
                <ReactECharts option={pieOption} style={{ height: 350 }} />
            </Card>

            <div className="holdings-list">
                <h3>Holdings</h3>
                <List>
                    {assets.map(asset => (
                        <List.Item
                            key={asset.fundCode}
                            extra={
                                <div style={{ textAlign: 'right' }}>
                                    <div style={{ color: 'var(--color-text-primary)', fontWeight: 500 }}>
                                        ${asset.currentValue.toLocaleString()}
                                    </div>
                                    <div style={{
                                        fontSize: 12,
                                        color: asset.totalProfitLoss >= 0 ? 'var(--color-success)' : 'var(--color-danger)'
                                    }}>
                                        {asset.totalProfitLoss >= 0 ? '+' : ''}{asset.totalProfitLoss.toFixed(2)}
                                    </div>
                                </div>
                            }
                            description={`${asset.totalShares} Shares`}
                            onClick={() => {
                                if (asset.fundCode) {
                                    navigate(`/fund/${asset.fundCode}`)
                                }
                            }}
                        >
                            {asset.fundName}
                        </List.Item>
                    ))}
                </List>
            </div>
        </div>
    )
}

export default Portfolio
