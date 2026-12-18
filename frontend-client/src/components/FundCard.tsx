import React from 'react'
import type { Fund } from '@/types/domain'
import { FundIdentity, RiskMeter, DailyChange } from '@/components/FundBits'
import { nav } from '@/utils/format'
import Sparkline from '@/components/Sparkline'
import './FundCard.css'

interface FundCardProps {
    fund: Fund
    onClick?: () => void
    trend?: number[]
}

// Compact fund row used on phones, where the markets table does not fit.
const FundCard: React.FC<FundCardProps> = ({ fund, onClick, trend }) => (
    <div className="fund-card" onClick={onClick} role="button" tabIndex={0}>
        <div className="fund-card-top">
            <FundIdentity name={fund.name} code={fund.code} type={fund.type} />
            <div className="fund-card-price">
                <div className="num">{nav(fund.netValue)}</div>
                <DailyChange rate={fund.dailyGrowthRate} />
            </div>
        </div>
        <div className="fund-card-bottom">
            <RiskMeter level={fund.riskLevel} />
            {trend && trend.length > 1
                ? <Sparkline values={trend} width={96} height={24} />
                : <span className="faint" style={{ fontSize: 12 }}>NAV per share</span>}
        </div>
    </div>
)

export default FundCard
