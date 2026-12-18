import { describe, it, expect, vi } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithRouter } from '../utils/test-utils';
import FundCard from '@/components/FundCard';
import type { Fund } from '@/types/domain';

describe('FundCard Component', () => {
  // dailyGrowthRate is a fraction from the product service: 0.0125 means +1.25%.
  const mockFund: Fund = {
    id: '1',
    name: 'Test Equity Fund',
    code: 'TEF001',
    type: 'Equity',
    netValue: 2.3456,
    dailyGrowthRate: 0.0125,
    riskLevel: 4,
    status: 'TRADING',
  };

  it('renders fund information correctly', () => {
    renderWithRouter(<FundCard fund={mockFund} />);

    expect(screen.getByText('Test Equity Fund')).toBeInTheDocument();
    expect(screen.getByText('TEF001 · Equity')).toBeInTheDocument();
    expect(screen.getByText('R4')).toBeInTheDocument();
    expect(screen.getByText('$2.3456')).toBeInTheDocument();
    expect(screen.getByText('+1.25%')).toHaveClass('up');
  });

  it('renders negative growth correctly', () => {
    renderWithRouter(<FundCard fund={{ ...mockFund, dailyGrowthRate: -0.005 }} />);
    expect(screen.getByText('-0.50%')).toHaveClass('down');
  });

  it('triggers onClick handler when clicked', () => {
    const handleClick = vi.fn();
    const { container } = renderWithRouter(<FundCard fund={mockFund} onClick={handleClick} />);
    fireEvent.click(container.querySelector('.fund-card')!);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
