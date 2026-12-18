import React from 'react'
import ReactECharts from 'echarts-for-react'
import * as echarts from 'echarts'

interface TrendChartProps {
    data: { date: string; value: number }[]
    color?: string
    height?: number
}

// NAV history line with a soft area fill, styled for white panels.
const TrendChart: React.FC<TrendChartProps> = ({ data, color = '#0b2545', height = 300 }) => {
    if (!data || data.length === 0) {
        return <div className="empty-note" style={{ height, display: 'grid', placeItems: 'center' }}>No price history for this period.</div>
    }

    const option = {
        grid: { top: 16, right: 12, bottom: 28, left: 8, containLabel: true },
        tooltip: {
            trigger: 'axis',
            backgroundColor: '#ffffff',
            borderColor: '#e3e8ef',
            textStyle: { color: '#14202e', fontSize: 12 },
            valueFormatter: (v: number) => `$${Number(v).toFixed(4)}`,
            axisPointer: { type: 'line', lineStyle: { color: '#8a95a5', type: 'dashed' } },
        },
        xAxis: {
            type: 'category',
            data: data.map(d => d.date),
            boundaryGap: false,
            axisLine: { lineStyle: { color: '#e3e8ef' } },
            axisTick: { show: false },
            axisLabel: { color: '#8a95a5', fontSize: 11, hideOverlap: true },
        },
        yAxis: {
            type: 'value',
            scale: true,
            position: 'right',
            splitLine: { lineStyle: { color: '#edf0f4' } },
            axisLabel: { color: '#8a95a5', fontSize: 11, formatter: (v: number) => v.toFixed(2) },
        },
        series: [{
            data: data.map(d => d.value),
            type: 'line',
            smooth: 0.25,
            symbol: 'none',
            lineStyle: { color, width: 2 },
            areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: `${color}33` },
                    { offset: 1, color: `${color}00` },
                ]),
            },
        }],
    }

    return <ReactECharts option={option} style={{ height, width: '100%' }} notMerge />
}

export default TrendChart
