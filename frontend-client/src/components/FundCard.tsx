import React from 'react'
import { Card, Tag } from 'antd-mobile'
import type { Fund } from '@/types/domain'
import './FundCard.css'

interface FundCardProps {
    fund: Fund
    onClick?: () => void
}

const FundCard: React.FC<FundCardProps> = ({ fund, onClick }) => {
    const isPositive = fund.dailyGrowthRate >= 0
    const growthColor = isPositive ? 'var(--color-success)' : 'var(--color-danger)'

    const getTagColor = (type: string) => {
        switch (type) {
            case 'Index': return { bg: 'var(--tag-index-bg)', text: 'var(--tag-index-text)' }
            case 'Equity': return { bg: 'var(--tag-equity-bg)', text: 'var(--tag-equity-text)' }
            case 'Hybrid': return { bg: 'var(--tag-hybrid-bg)', text: 'var(--tag-hybrid-text)' }
            case 'Bond': return { bg: 'var(--tag-bond-bg)', text: 'var(--tag-bond-text)' }
            default: return { bg: 'rgba(255,255,255,0.1)', text: '#fff' }
        }
    }

    const tagStyle = getTagColor(fund.type)

    return (
        <Card className="fund-card" onClick={onClick}>
            <div className="fund-card-header">
                <div className="fund-info">
                    <div className="fund-name">{fund.name}</div>
                    <div className="fund-code">{fund.code}</div>
                </div>
                <div className="fund-growth" style={{ color: growthColor }}>
                    {isPositive ? '+' : ''}{fund.dailyGrowthRate.toFixed(2)}%
                </div>
            </div>
            <div className="fund-card-footer">
                <div className="fund-tags">
                    <Tag
                        style={{
                            backgroundColor: tagStyle.bg,
                            color: tagStyle.text,
                            border: 'none'
                        }}
                    >
                        {fund.type}
                    </Tag>
                    <Tag fill='outline' style={{ marginLeft: 6, color: 'var(--color-text-secondary)', borderColor: 'var(--color-border)' }}>
                        {fund.riskLevel}
                    </Tag>
                </div>
                <div className="fund-nav">
                    <span className="label">NAV</span>
                    <span className="value">${fund.netValue.toFixed(4)}</span>
                </div>
            </div>
        </Card>
    )
}

export default FundCard
