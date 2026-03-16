export interface Fund {
    id: string;
    name: string;
    code: string;
    type: 'Index' | 'Equity' | 'Hybrid' | 'Bond';
    riskLevel: string;
    netValue: number;
    dailyGrowthRate: number;
    tags?: string[];
}

export interface Order {
    id: string;
    fundName: string;
    fundCode: string;
    type: 'BUY' | 'SELL';
    amount: number; // Amount in USD for BUY, Shares for SELL usually, but simplified here
    shares?: number;
    confirmedAmount?: number;
    status: 'PENDING' | 'FILLED' | 'CANCELLED' | 'FAILED';
    createTime: string;
}

export interface Asset {
    fundCode: string;
    fundName: string;
    totalShares: number;
    currentValue: number;
    totalProfitLoss: number;
    profitLossPercentage: number;
}
