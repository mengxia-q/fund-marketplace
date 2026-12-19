import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import IndexStrip from '@/components/IndexStrip';
import type { IndexSummary } from '@/types/domain';

const sp500: IndexSummary = {
  indexCode: 'SP500', name: 'S&P 500', available: true, latestClose: 6030, latestDate: '2026-12-17',
  changeFromPreviousPct: 0.5, oneMonthChangePct: -1.25, yearToDateChangePct: 20.6, stale: false,
};

describe('IndexStrip', () => {
  it('shows the close, its date and signed changes', () => {
    render(<IndexStrip indices={[sp500]} />);
    expect(screen.getByText('S&P 500')).toBeInTheDocument();
    expect(screen.getByText('6,030.00')).toBeInTheDocument();
    expect(screen.getByText('+0.50%')).toHaveClass('up');
    expect(screen.getByText('-1.25%')).toHaveClass('down');
    expect(screen.getByText('Close 2026-12-17')).toBeInTheDocument();
    expect(screen.getByText(/do not track these indices/)).toBeInTheDocument();
  });

  it('says when an index has no data instead of showing a number', () => {
    render(<IndexStrip indices={[{ indexCode: 'NASDAQ100', name: 'Nasdaq-100', available: false }]} />);
    expect(screen.getByText('No data loaded')).toBeInTheDocument();
  });

  it('marks an old close as the latest available', () => {
    render(<IndexStrip indices={[{ ...sp500, stale: true }]} />);
    expect(screen.getByText('Close 2026-12-17 (latest available)')).toBeInTheDocument();
  });

  it('renders nothing without data', () => {
    const { container } = render(<IndexStrip indices={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});
