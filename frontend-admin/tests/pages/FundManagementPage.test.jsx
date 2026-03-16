import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '../utils/test-utils';
import FundManagementPage from '@/pages/FundManagement/FundManagementPage';

// Mock matchMedia for Ant Design (already in setup, but table needs it)
// Mock the i18next hook
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key) => key }),
}));

// Mock the Redux actions to prevent real API calls
vi.mock('@/store/slices/fundSlice', () => ({
  fetchFundList: vi.fn().mockReturnValue({ type: 'funds/fetchFundList/pending' }),
  createFund: vi.fn(),
  modifyFund: vi.fn(),
  modifyFundNetValue: vi.fn(),
}));

describe('FundManagementPage', () => {
  const mockFunds = [
    {
      id: 1,
      name: 'Test Fund Alpha',
      code: 'TF001',
      type: '股票型',
      netValue: 1.5,
      dailyGrowthRate: 0.05,
      riskLevel: '高风险',
      status: 'ACTIVE'
    },
    {
      id: 2,
      name: 'Safe Bond Beta',
      code: 'SB002',
      type: '债券型',
      netValue: 1.05,
      dailyGrowthRate: 0.001,
      riskLevel: '低风险',
      status: 'ACTIVE'
    }
  ];

  const preloadedState = {
    funds: {
      funds: mockFunds,
      loading: false,
      error: null
    }
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders table with funds from redux state', async () => {
    renderWithProviders(<FundManagementPage />, { preloadedState });

    // Antd tables render the title row and the data rows
    expect(screen.getByText('Test Fund Alpha')).toBeInTheDocument();
    expect(screen.getByText('TF001')).toBeInTheDocument();
    
    expect(screen.getByText('Safe Bond Beta')).toBeInTheDocument();
    expect(screen.getByText('SB002')).toBeInTheDocument();
  });

  it('filters funds based on search input', async () => {
    renderWithProviders(<FundManagementPage />, { preloadedState });

    const searchInput = screen.getByPlaceholderText('fund.searchPlaceholder');
    fireEvent.change(searchInput, { target: { value: 'Alpha' } });

    // Table should now only show Test Fund Alpha
    expect(screen.getByText('Test Fund Alpha')).toBeInTheDocument();
    expect(screen.queryByText('Safe Bond Beta')).not.toBeInTheDocument();
  });

  it('opens Add Fund modal when Add button is clicked', async () => {
    renderWithProviders(<FundManagementPage />, { preloadedState });

    const addButton = screen.getByRole('button', { name: /fund\.addFund/i });
    fireEvent.click(addButton);

    // Modal title inside the dialog
    const modalTitles = await screen.findAllByText('fund.addFund');
    expect(modalTitles.length).toBeGreaterThan(0);
  });
});
