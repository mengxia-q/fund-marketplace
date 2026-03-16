import React, { useState } from 'react'
import { Popup, Form, Button, Toast, Stepper } from 'antd-mobile'
import { createOrder } from '@/api/order'
import { useAuthStore } from '@/store/auth'
import { useNavigate } from 'react-router-dom'
import type { Fund } from '@/types/domain'

interface TradeDrawerProps {
    visible: boolean
    onClose: () => void
    type: 'BUY' | 'SELL'
    fund: Fund
    userAsset?: any
}

const TradeDrawer: React.FC<TradeDrawerProps> = ({ visible, onClose, type, fund, userAsset }) => {
    const navigate = useNavigate()
    const isAuthenticated = useAuthStore(state => !!state.token)
    const [amount, setAmount] = useState<number>(100)
    const [loading, setLoading] = useState(false)

    const handleTrade = async () => {
        if (!isAuthenticated) {
            Toast.show('Please login first')
            navigate('/login')
            return
        }

        if (type === 'SELL') {
            if (!userAsset || amount > userAsset.totalShares) {
                Toast.show('Insufficient shares')
                return
            }
        }

        setLoading(true)
        try {
            const res: any = await createOrder({
                fundCode: fund.code,
                amount: amount,
                type: type
            })

            if (res.code === 200) {
                Toast.show({
                    content: 'Order submitted successfully',
                    icon: 'success'
                })
                onClose()
                navigate('/orders')
            } else {
                Toast.show({
                    content: res.message || 'Order failed',
                    icon: 'fail'
                })
            }
        } catch (error) {
            console.error(error)
            Toast.show({
                content: 'Network error',
                icon: 'fail'
            })
        } finally {
            setLoading(false)
        }
    }

    return (
        <Popup
            visible={visible}
            onMaskClick={onClose}
            bodyStyle={{ borderTopLeftRadius: '16px', borderTopRightRadius: '16px', minHeight: '40vh' }}
        >
            <div style={{ padding: '24px' }}>
                <div style={{ fontSize: '20px', fontWeight: 'bold', marginBottom: '24px', textAlign: 'center' }}>
                    {type === 'BUY' ? 'Buy' : 'Sell'} {fund.name}
                </div>

                <div style={{ marginBottom: '12px', color: 'var(--color-text-secondary)' }}>
                    NAV: ${fund.netValue.toFixed(4)}
                </div>

                {type === 'SELL' && userAsset && (
                    <div style={{ marginBottom: '12px', fontSize: '14px', color: 'var(--color-text-secondary)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span>Available: {userAsset.totalShares} Shares</span>
                        <span
                            style={{ color: 'var(--color-primary)', cursor: 'pointer' }}
                            onClick={() => setAmount(userAsset.totalShares)}
                        >
                            Max
                        </span>
                    </div>
                )}

                <Form layout="horizontal">
                    <Form.Item label={type === 'BUY' ? 'Amount (USD)' : 'Shares'}>
                        <Stepper
                            value={amount}
                            onChange={val => setAmount(val)}
                            min={0.01}
                            step={type === 'BUY' ? 10 : 1}
                            style={{ width: '100%' }}
                        />
                    </Form.Item>

                    <div style={{ marginTop: '24px', padding: '12px', background: 'var(--color-surface-variant)', borderRadius: '8px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                            <span>Estimated {type === 'BUY' ? 'Shares' : 'Amount'}</span>
                            <span style={{ fontWeight: 'bold' }}>
                                {type === 'BUY'
                                    ? (amount / fund.netValue).toFixed(4)
                                    : `$${(amount * fund.netValue).toFixed(2)}`
                                }
                            </span>
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: 'var(--color-text-secondary)' }}>
                            <span>Fee (0.1%)</span>
                            <span>${(amount * 0.001).toFixed(2)}</span>
                        </div>
                    </div>

                    <Button
                        block
                        color={type === 'BUY' ? 'success' : 'danger'}
                        size="large"
                        style={{ marginTop: '32px' }}
                        onClick={handleTrade}
                        loading={loading}
                    >
                        Confirm {type}
                    </Button>
                </Form>
            </div>
        </Popup>
    )
}

export default TradeDrawer
