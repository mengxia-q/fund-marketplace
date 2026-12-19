export interface Fund {
    id: string;
    name: string;
    code: string;
    type: 'Index' | 'Equity' | 'Hybrid' | 'Bond';
    riskLevel: number | string;
    netValue: number;
    dailyGrowthRate: number; // a fraction: -0.028 means -2.80%
    status?: string;
    issuingCompany?: string;
    description?: string;
    createTime?: string;
    updateTime?: string;
}

export interface Order {
    id: string;
    fundName: string;
    fundCode: string;
    type: 'BUY' | 'SELL';
    amount: number; // USD for a buy, shares for a sell
    shares?: number;
    confirmedAmount?: number;
    status: 'PENDING' | 'FILLED' | 'CANCELLED' | 'FAILED' | string;
    createTime: string;
}

export interface Asset {
    fundCode: string;
    fundName: string;
    totalShares: number;
    averageCost?: number;
    totalCost?: number;
    currentValue: number;
    currentNetValue?: number;
    totalProfitLoss: number;
    profitLossPercentage: number;
    updateTime?: string;
}

// Latest daily close of a market index, with changes computed by the product service.
export interface IndexSummary {
    indexCode: string;
    name: string;
    available: boolean;
    latestClose?: number;
    latestDate?: string;
    changeFromPreviousPct?: number;
    oneMonthChangePct?: number;
    yearToDateChangePct?: number;
    stale?: boolean;
    summary?: string;
    source?: string;
}
