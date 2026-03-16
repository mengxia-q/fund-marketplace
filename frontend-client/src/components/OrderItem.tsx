import React from 'react'
import { List } from 'antd-mobile'
import type { Order } from '@/types/domain'
import './OrderItem.css'

interface OrderItemProps {
    order: Order
    onClick?: () => void
}

const OrderItem: React.FC<OrderItemProps> = ({ order, onClick }) => {
    const isBuy = order.type === 'BUY'

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'FILLED': return 'var(--color-success)'
            case 'PENDING': return 'var(--color-warning)'
            case 'FAILED':
            case 'CANCELLED': return 'var(--color-text-tertiary)'
            default: return 'var(--color-text-secondary)'
        }
    }

    return (
        <List.Item
            className="order-item"
            onClick={onClick}
            prefix={
                <div className={`order-type-badge ${isBuy ? 'buy' : 'sell'}`}>
                    {isBuy ? 'B' : 'S'}
                </div>
            }
            extra={
                <div className="order-amount">
                    ${(order.confirmedAmount || order.amount).toLocaleString()}
                </div>
            }
        >
            <div className="order-main">
                <div className="order-fund-name">{order.fundName}</div>
                <div className="order-meta">
                    <span className="order-status" style={{ color: getStatusColor(order.status) }}>
                        {order.status}
                    </span>
                    <span className="order-time">{order.createTime}</span>
                </div>
            </div>
        </List.Item>
    )
}

export default OrderItem
