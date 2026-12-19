import '@testing-library/jest-dom';
import { vi } from 'vitest';

// Mock matchMedia for antd (Grid breakpoints) and others
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(), // deprecated
    removeListener: vi.fn(), // deprecated
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock echarts to avoid canvas errors in jsdom
vi.mock('echarts', () => ({
  init: vi.fn(() => ({
    setOption: vi.fn(),
    resize: vi.fn(),
    dispose: vi.fn(),
    on: vi.fn(),
    off: vi.fn(),
  })),
  getInstanceByDom: vi.fn(),
  registerTheme: vi.fn(),
  use: vi.fn(),
  graphic: { LinearGradient: vi.fn() }
}));

vi.mock('echarts-for-react', () => {
  return {
    default: () => 'Mock ECharts for React'
  };
});
