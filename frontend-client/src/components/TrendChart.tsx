import React from 'react'
import ReactECharts from 'echarts-for-react'
import * as echarts from 'echarts'

interface TrendChartProps {
    data: { date: string; value: number }[]
    color?: string
    height?: number
    showXAxis?: boolean
    showYAxis?: boolean
    showTooltip?: boolean
}

const TrendChart: React.FC<TrendChartProps> = ({
    data,
    color = '#d4af37',
    height = 200,
    showXAxis = true,
    showYAxis = true,
    showTooltip = true
}) => {
    if (!data || data.length === 0) return null

    const dates = data.map(item => item.date)
    const values = data.map(item => item.value)

    const option = {
        grid: {
            top: 10,
            right: 0,
            bottom: showXAxis ? 20 : 0,
            left: showYAxis ? 40 : 0,
            containLabel: true
        },
        tooltip: showTooltip ? {
            trigger: 'axis',
            formatter: '{b}: ${c}',
            axisPointer: {
                type: 'line',
                lineStyle: {
                    color: 'var(--color-text-secondary)',
                    type: 'dashed'
                }
            },
            backgroundColor: 'var(--color-surface-variant)',
            borderColor: 'var(--color-border)',
            textStyle: {
                color: 'var(--color-text-primary)'
            }
        } : { show: false },
        xAxis: {
            type: 'category',
            data: dates,
            show: showXAxis,
            axisLine: { show: false },
            axisTick: { show: false },
            axisLabel: {
                color: '#a0a0a0', // Light gray for better visibility on dark background
                fontSize: 10
            }
        },
        yAxis: {
            type: 'value',
            show: showYAxis,
            scale: true, // Don't start from 0
            splitLine: {
                show: true,
                lineStyle: {
                    color: '#333', // Darker border
                    width: 0.5
                }
            },
            axisLabel: {
                color: '#a0a0a0', // Light gray
                fontSize: 10,
                formatter: (value: number) => value.toFixed(2)
            }
        },
        series: [
            {
                data: values,
                type: 'line',
                smooth: true,
                symbol: 'none',
                lineStyle: {
                    color: color,
                    width: 2
                },
                areaStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        {
                            offset: 0,
                            color: color
                        },
                        {
                            offset: 1,
                            color: 'rgba(0, 0, 0, 0)' // Fade to transparent
                        }
                    ]),
                    opacity: 0.2
                }
            }
        ]
    }

    return <ReactECharts option={option} style={{ height: height, width: '100%' }} />
}

export default TrendChart
