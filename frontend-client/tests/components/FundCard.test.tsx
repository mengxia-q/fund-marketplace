import { describe, it, expect, vi } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithRouter } from '../utils/test-utils';
import FundCard from '@/components/FundCard';
import type { Fund } from '@/types/domain';

describe('FundCard Component', () => {
  const mockFund: Fund = {
    id: 1,
    name: 'Test Equity Fund',
    code: 'TEF001',
    type: 'Equity',
    netValue: 2.3456,
    dailyGrowthRate: 1.25,
    riskLevel: 'High Risk',
    status: 'ACTIVE'
  };

  const mockNegativeFund: Fund = {
    ...mockFund,
    id: 2,
    code: 'TBF002',
    type: 'Bond',
    dailyGrowthRate: -0.50,
  };

  it('renders fund information correctly', () => {
    renderWithRouter(<FundCard fund={mockFund} />);
    
    expect(screen.getByText('Test Equity Fund')).toBeInTheDocument();
    expect(screen.getByText('TEF001')).toBeInTheDocument();
    expect(screen.getByText('Equity')).toBeInTheDocument();
    expect(screen.getByText('High Risk')).toBeInTheDocument();
    expect(screen.getByText('$2.3456')).toBeInTheDocument();
    
    // Growth rate should have a '+' prefix since it's positive
    expect(screen.getByText('+1.25%')).toBeInTheDocument();
  });

  it('renders negative growth correctly', () => {
    renderWithRouter(<FundCard fund={mockNegativeFund} />);
    
    // For negative, there is no generic '+' prefix added
    expect(screen.getByText('-0.50%')).toBeInTheDocument();
  });

  it('triggers onClick handler when clicked', () => {
    const handleClick = vi.fn();
    const { container } = renderWithRouter(<FundCard fund={mockFund} onClick={handleClick} />);
    
    // antd-mobile Card wraps content in a container, fire event on the first child or wrapper
    // Since FundCard uses `onClick={onClick}` on the Card element directly, we can bubble it up
    const cardElement = container.querySelector('.fund-card');
    if (cardElement) {
      fireEvent.click(cardElement);
    }
    
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
