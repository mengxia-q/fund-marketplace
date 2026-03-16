import React, { useState, useEffect } from 'react'
import { SearchBar, Tabs, Toast, DotLoading } from 'antd-mobile'
import FundCard from '@/components/FundCard'
import { useNavigate } from 'react-router-dom'
import type { Fund } from '@/types/domain'
import { getProductList } from '@/api/product'
import './Markets.css'

const Markets: React.FC = () => {
    const navigate = useNavigate()
    const [searchText, setSearchText] = useState('')
    const [activeTab, setActiveTab] = useState('All')
    const [funds, setFunds] = useState<Fund[]>([])
    const [loading, setLoading] = useState(false)

    useEffect(() => {
        fetchFunds()
    }, [])

    const fetchFunds = async () => {
        setLoading(true)
        try {
            const res: any = await getProductList()

            // Backend returns array directly
            let data = res
            if (res.code === 200) {
                data = res.data
            }

            if (Array.isArray(data)) {
                const mappedFunds = data.map((item: any) => ({
                    id: item.id,
                    name: item.name,
                    code: item.code,
                    type: item.type,
                    riskLevel: item.riskLevel,
                    netValue: item.netValue,
                    dailyGrowthRate: item.dailyGrowthRate,
                    tags: [item.type] // Simple tag mapping
                }))
                setFunds(mappedFunds)
            }
        } catch (error) {
            console.error(error)
            Toast.show('Failed to load funds')
        } finally {
            setLoading(false)
        }
    }

    const filterFunds = (funds: Fund[]) => {
        return funds.filter(fund => {
            const matchesSearch = fund.name.toLowerCase().includes(searchText.toLowerCase()) ||
                fund.code.toLowerCase().includes(searchText.toLowerCase())
            const matchesTab = activeTab === 'All' || fund.type === activeTab
            return matchesSearch && matchesTab
        })
    }

    const filteredFunds = filterFunds(funds)

    return (
        <div className="markets-page">
            <div className="sticky-header">
                <SearchBar
                    placeholder="Search by name or code"
                    value={searchText}
                    onChange={setSearchText}
                    style={{ '--background': 'var(--color-surface)', marginBottom: 12 }}
                />
                <Tabs activeKey={activeTab} onChange={setActiveTab}>
                    <Tabs.Tab title="All" key="All" />
                    <Tabs.Tab title="Index" key="Index" />
                    <Tabs.Tab title="Equity" key="Equity" />
                    <Tabs.Tab title="Hybrid" key="Hybrid" />
                    <Tabs.Tab title="Bond" key="Bond" />
                </Tabs>
            </div>

            {loading ? (
                <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
                    <DotLoading color="primary" />
                </div>
            ) : (
                <div className="fund-list" style={{ marginTop: 12 }}>
                    {filteredFunds.map(fund => (
                        <FundCard
                            key={fund.id}
                            fund={fund}
                            onClick={() => navigate(`/fund/${fund.id}`)}
                        />
                    ))}
                    {filteredFunds.length === 0 && (
                        <div style={{ textAlign: 'center', color: 'var(--color-text-secondary)', marginTop: 40 }}>
                            No funds found
                        </div>
                    )}
                </div>
            )}
        </div>
    )
}

export default Markets
