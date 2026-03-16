import React, { useState, useEffect } from 'react'
import { Tabs, DotLoading } from 'antd-mobile'
import OrderItem from '@/components/OrderItem'
import type { Order } from '@/types/domain'
import { getOrderList } from '@/api/order'
import { useAuthStore } from '@/store/auth'

const Orders: React.FC = () => {
    const [activeTab, setActiveTab] = useState('All')
    const [orders, setOrders] = useState<Order[]>([])
    const [loading, setLoading] = useState(false)
    const user = useAuthStore(state => state.user)

    useEffect(() => {
        if (user) {
            fetchOrders()
        }
    }, [user])

    const fetchOrders = async () => {
        if (!user?.id) return

        setLoading(true)
        try {
            const res: any = await getOrderList(user.id.toString())
            // Backend returns list directly
            // Backend returns list directly
            let data: any[] = []
            if (Array.isArray(res)) {
                data = res
            } else if (res.code === 200) {
                data = res.data
            }

            const mappedOrders: Order[] = data.map(item => ({
                id: item.id,
                fundName: item.fundName || `Fund ${item.fundCode}`, // Fallback since backend doesn't return name yet
                fundCode: item.fundCode,
                type: item.transactionType === 0 ? 'BUY' : 'SELL',
                amount: item.amount,
                shares: item.shares,
                confirmedAmount: item.confirmedAmount,
                status: item.status,
                createTime: item.createTime
            }))
            setOrders(mappedOrders)
        } catch (error) {
            console.error(error)
            // Toast.show('Failed to load orders')
        } finally {
            setLoading(false)
        }
    }

    const filterOrders = (orders: Order[]) => {
        if (activeTab === 'All') return orders
        if (activeTab === 'Pending') return orders.filter(o => o.status === 'PENDING')
        if (activeTab === 'Filled') return orders.filter(o => o.status === 'FILLED')
        if (activeTab === 'Cancelled') return orders.filter(o => o.status === 'CANCELLED' || o.status === 'FAILED')
        return orders
    }

    const filteredOrders = filterOrders(orders)

    return (
        <div className="orders-page">
            <Tabs activeKey={activeTab} onChange={setActiveTab}>
                <Tabs.Tab title="All" key="All" />
                <Tabs.Tab title="Pending" key="Pending" />
                <Tabs.Tab title="Filled" key="Filled" />
                <Tabs.Tab title="Cancelled" key="Cancelled" />
            </Tabs>

            {loading ? (
                <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
                    <DotLoading color="primary" />
                </div>
            ) : (
                <div className="order-list">
                    {filteredOrders.map(order => (
                        <OrderItem key={order.id} order={order} />
                    ))}
                    {filteredOrders.length === 0 && (
                        <div style={{ textAlign: 'center', padding: 40, color: 'var(--color-text-secondary)' }}>
                            No orders found
                        </div>
                    )}
                </div>
            )}
        </div>
    )
}

export default Orders
