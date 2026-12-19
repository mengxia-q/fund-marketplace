import React, { useId } from 'react'

interface SparklineProps {
    values: number[]
    width?: number
    height?: number
    color?: string // defaults to a neutral blue, so it never contradicts the 1-day change shown beside it
    fill?: boolean
}

// Lightweight SVG trend line for tables and cards (no chart library).
const Sparkline: React.FC<SparklineProps> = ({ values, width = 96, height = 28, color, fill = true }) => {
    const id = useId()
    if (!values || values.length < 2) return <span className="faint" style={{ fontSize: 12 }}>—</span>
    const min = Math.min(...values)
    const max = Math.max(...values)
    const span = max - min || 1
    const pad = 2
    const pts = values.map((v, i) => [
        (i / (values.length - 1)) * width,
        pad + (1 - (v - min) / span) * (height - pad * 2),
    ])
    const line = pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
    const stroke = color ?? '#3d5a80'  // neutral: green/red is kept for the 1-day change next to it
    return (
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="sparkline" aria-hidden="true">
            <defs>
                <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={stroke} stopOpacity="0.22" />
                    <stop offset="100%" stopColor={stroke} stopOpacity="0" />
                </linearGradient>
            </defs>
            {fill && <path d={`${line} L${width},${height} L0,${height} Z`} fill={`url(#${id})`} />}
            <path d={line} fill="none" stroke={stroke} strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" />
        </svg>
    )
}

export default Sparkline
