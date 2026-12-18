import { describe, it, expect } from 'vitest'
import { periodReturns } from '@/utils/returns'

describe('periodReturns', () => {
    const pts = [
        { date: '2025-12-31', nav: 1.0 },
        { date: '2026-11-16', nav: 1.1 },
        { date: '2026-12-09', nav: 1.2 },
        { date: '2026-12-16', nav: 1.32 },
    ]
    it('compares the latest NAV with the last NAV on or before the start date', () => {
        const r = periodReturns(pts)
        expect(r['1W']).toBeCloseTo(10)        // 1.32 / 1.2 (12-09)
        expect(r['1M']).toBeCloseTo(20)        // 1.32 / 1.1 (11-16)
        expect(r['YTD']).toBeCloseTo(32)       // 1.32 / 1.0 (2025-12-31)
        expect(r['1Y']).toBeNull()             // no NAV on or before 2025-12-16
    })
})
