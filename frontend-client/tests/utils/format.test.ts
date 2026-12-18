import { describe, it, expect } from 'vitest';
import { money, signedMoney, signedPct, rateToPct, riskText, unwrap } from '@/utils/format';

describe('format', () => {
  it('formats money to the cent with separators and a sign for P/L', () => {
    expect(money(4025.64443)).toBe('$4,025.64');
    expect(signedMoney(-4292.48)).toBe('-$4,292.48');
    expect(signedMoney(12)).toBe('+$12.00');
  });

  it('treats dailyGrowthRate as a fraction', () => {
    expect(signedPct(rateToPct(-0.028))).toBe('-2.80%');
    expect(signedPct(3.72)).toBe('+3.72%');
  });

  it('labels the 1-5 risk scale', () => {
    expect(riskText(3)).toBe('R3 · Balanced');
    expect(riskText('R5')).toBe('R5 · Aggressive');
    expect(riskText(null)).toBe('—');
  });

  it('unwraps both response shapes', () => {
    expect(unwrap({ code: 200, data: [1] })).toEqual([1]);
    expect(unwrap([1])).toEqual([1]);
  });
});
