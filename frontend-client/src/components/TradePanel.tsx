import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button, InputNumber, Segmented, App } from 'antd'
import { createOrder } from '@/api/order'
import { useAuthStore } from '@/store/auth'
import type { Fund, Asset } from '@/types/domain'
import { money, nav, shares } from '@/utils/format'
import './TradePanel.css'

interface TradePanelProps {
    fund: Fund
    position?: Asset | null
}

const FEE_RATE = 0.001

// Buy by amount in USD, sell by number of shares. Orders are confirmed at the next valuation.
const TradePanel: React.FC<TradePanelProps> = ({ fund, position }) => {
    const navigate = useNavigate()
    const { message, modal } = App.useApp()
    const loggedIn = useAuthStore(s => !!s.token)
    const [side, setSide] = useState<'BUY' | 'SELL'>('BUY')
    const [value, setValue] = useState<number | null>(1000)
    const [loading, setLoading] = useState(false)

    const held = position?.totalShares ?? 0
    const isBuy = side === 'BUY'
    const qty = value ?? 0
    const gross = isBuy ? qty : qty * fund.netValue
    const fee = gross * FEE_RATE
    const estShares = isBuy ? (qty - fee) / fund.netValue : qty
    const estProceeds = isBuy ? 0 : gross - fee
    const tooMany = !isBuy && qty > held
    const invalid = qty <= 0 || tooMany

    const switchSide = (s: 'BUY' | 'SELL') => {
        setSide(s)
        setValue(s === 'BUY' ? 1000 : Math.min(held, 100) || null)
    }

    const submit = () => {
        if (!loggedIn) { navigate('/login', { state: { from: { pathname: `/fund/${fund.code}` } } }); return }
        modal.confirm({
            title: `${isBuy ? 'Buy' : 'Sell'} ${fund.name}?`,
            content: isBuy
                ? `Invest ${money(qty)} (about ${shares(estShares)} shares after a ${money(fee)} fee). The order is confirmed at the next NAV.`
                : `Sell ${shares(qty)} shares (about ${money(estProceeds)} after a ${money(fee)} fee). The order is confirmed at the next NAV.`,
            okText: `Confirm ${isBuy ? 'purchase' : 'sale'}`,
            onOk: async () => {
                setLoading(true)
                try {
                    const res: any = await createOrder(isBuy
                        ? { fundCode: fund.code, type: 'BUY', amount: qty }
                        : { fundCode: fund.code, type: 'SELL', shares: qty })
                    if (res && (res.id || res.code === 200)) {
                        message.success('Order submitted. You can follow it under Orders.')
                        navigate('/orders')
                    } else {
                        message.error(res?.message || 'The order could not be placed.')
                    }
                } catch {
                    // request.ts already shows the error
                } finally {
                    setLoading(false)
                }
            },
        })
    }

    return (
        <div className="panel trade-panel">
            <div className="panel-body">
                <Segmented block value={side} onChange={v => switchSide(v as 'BUY' | 'SELL')}
                           options={[{ label: 'Buy', value: 'BUY' }, { label: 'Sell', value: 'SELL', disabled: loggedIn && held <= 0 }]} />

                <div className="trade-field">
                    <label>{isBuy ? 'Amount to invest' : 'Shares to sell'}</label>
                    <InputNumber
                        size="large"
                        style={{ width: '100%' }}
                        min={0}
                        step={isBuy ? 100 : 10}
                        precision={isBuy ? 2 : 4}
                        prefix={isBuy ? '$' : undefined}
                        addonAfter={!isBuy ? <a onClick={() => setValue(held)}>Max</a> : undefined}
                        value={value}
                        onChange={v => setValue(v)}
                        status={tooMany ? 'error' : undefined}
                    />
                    {!isBuy && <div className={`trade-hint${tooMany ? ' err' : ''}`}>Available: {shares(held)} shares</div>}
                    {isBuy && (
                        <div className="trade-quick">
                            {[500, 1000, 5000, 10000].map(a => (
                                <button key={a} type="button" onClick={() => setValue(a)} className={value === a ? 'on' : ''}>{money(a, 0)}</button>
                            ))}
                        </div>
                    )}
                </div>

                <dl className="trade-summary">
                    <div><dt>NAV</dt><dd className="num">{nav(fund.netValue)}</dd></div>
                    <div><dt>Fee (0.10%)</dt><dd className="num">{money(fee)}</dd></div>
                    {isBuy
                        ? <div className="total"><dt>Estimated shares</dt><dd className="num">{shares(Math.max(estShares, 0))}</dd></div>
                        : <div className="total"><dt>Estimated proceeds</dt><dd className="num">{money(Math.max(estProceeds, 0))}</dd></div>}
                </dl>

                <Button type="primary" size="large" block loading={loading} disabled={loggedIn && invalid} onClick={submit}
                        className={isBuy ? 'trade-buy' : 'trade-sell'}>
                    {!loggedIn ? 'Sign in to trade' : isBuy ? 'Review purchase' : 'Review sale'}
                </Button>
                <p className="trade-note">Orders placed before the daily cut-off are confirmed at that day's NAV. Estimates use the latest NAV.</p>
            </div>
        </div>
    )
}

export default TradePanel
