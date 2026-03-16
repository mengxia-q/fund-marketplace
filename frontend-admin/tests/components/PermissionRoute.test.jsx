import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '../utils/test-utils';
import PermissionRoute from '@/components/PermissionRoute';
import * as permissionsUtil from '@/utils/permissions';
import { Routes, Route } from 'react-router-dom';

// We mock the Navigate component to easily assert redirects without complex router history checks
vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    Navigate: ({ to }) => <div data-testid={`navigate-${to.replace('/', '')}`}>Redirected to {to}</div>
  };
});

describe('PermissionRoute Component', () => {
  
  const TestChild = () => <div data-testid="protected-content">Protected Content</div>;
  
  const renderRoute = (props, preloadedState) => {
    return renderWithProviders(
      <PermissionRoute {...props}>
        <TestChild />
      </PermissionRoute>,
      { preloadedState }
    );
  };

  it('redirects to /login if user is not authenticated', () => {
    const preloadedState = { auth: { isAuthenticated: false, user: null } };
    
    renderRoute({}, preloadedState);
    
    expect(screen.getByTestId('navigate-login')).toBeInTheDocument();
    expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
  });

  it('renders children if authenticated and no permissions required', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    
    renderRoute({}, preloadedState);
    
    expect(screen.getByTestId('protected-content')).toBeInTheDocument();
  });

  it('redirects to /403 if user lacks required single permission', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    vi.spyOn(permissionsUtil, 'hasPermission').mockReturnValue(false);
    
    renderRoute({ requiredPermission: 'manage:users' }, preloadedState);
    
    expect(screen.getByTestId('navigate-403')).toBeInTheDocument();
  });

  it('renders children if user has required single permission', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    vi.spyOn(permissionsUtil, 'hasPermission').mockReturnValue(true);
    
    renderRoute({ requiredPermission: 'manage:users' }, preloadedState);
    
    expect(screen.getByTestId('protected-content')).toBeInTheDocument();
  });

  it('redirects to /403 if user lacks required role', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    vi.spyOn(permissionsUtil, 'hasRole').mockReturnValue(false);
    
    renderRoute({ requiredRole: 'ADMIN' }, preloadedState);
    
    expect(screen.getByTestId('navigate-403')).toBeInTheDocument();
  });

  it('renders children if user has required role', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    vi.spyOn(permissionsUtil, 'hasRole').mockReturnValue(true);
    
    renderRoute({ requiredRole: 'ADMIN' }, preloadedState);
    
    expect(screen.getByTestId('protected-content')).toBeInTheDocument();
  });

  it('handles multiple required roles with hasAnyRole', () => {
    const preloadedState = { auth: { isAuthenticated: true, user: { id: 1 } } };
    vi.spyOn(permissionsUtil, 'hasAnyRole').mockReturnValue(true);
    
    renderRoute({ requiredRoles: ['ADMIN', 'MANAGER'] }, preloadedState);
    
    expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    expect(permissionsUtil.hasAnyRole).toHaveBeenCalledWith({ id: 1 }, ['ADMIN', 'MANAGER']);
  });
});
