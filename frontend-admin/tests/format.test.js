import { describe, it, expect } from 'vitest'
import { money, signedMoney, signedPct, riskText } from '../src/lib/format'

describe('format', () => {
  it('money and signs', () => {
    expect(money(112293.934)).toBe('$112,293.93')
    expect(signedMoney(-365.21)).toBe('-$365.21')
    expect(signedPct(3.72)).toBe('+3.72%')
  })
  it('risk labels', () => { expect(riskText(1)).toBe('R1 · Conservative') })
})
