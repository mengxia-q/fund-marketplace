import { describe, it, expect, beforeEach } from 'vitest';
import { useAuthStore } from '@/store/auth';

describe('Auth Store (Zustand)', () => {

  // Before each test, clear the store state
  beforeEach(() => {
    useAuthStore.getState().logout();
  });

  it('verifies initial state is null', () => {
    const state = useAuthStore.getState();
    expect(state.token).toBeNull();
    expect(state.refreshToken).toBeNull();
    expect(state.user).toBeNull();
  });

  it('updates token and refreshToken when setTokens is called', () => {
    useAuthStore.getState().setTokens('access123', 'refresh456');
    const state = useAuthStore.getState();
    
    expect(state.token).toBe('access123');
    expect(state.refreshToken).toBe('refresh456');
  });

  it('updates user object when setUser is called', () => {
    const mockUser = {
      id: 1,
      username: 'testuser',
      email: 'test@example.com',
      riskLevel: 3
    };

    useAuthStore.getState().setUser(mockUser);
    const state = useAuthStore.getState();

    expect(state.user).toEqual(mockUser);
  });

  it('clears all state when logout is called', () => {
    useAuthStore.getState().setTokens('access', 'refresh');
    useAuthStore.getState().setUser({ username: 'tester', email: 'test@t.c' });
    
    // Call logout
    useAuthStore.getState().logout();
    const state = useAuthStore.getState();

    expect(state.token).toBeNull();
    expect(state.refreshToken).toBeNull();
    expect(state.user).toBeNull();
  });
});
