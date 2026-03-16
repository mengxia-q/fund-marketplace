import React from 'react';
import { Navigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { hasPermission, hasRole, hasAnyPermission, hasAnyRole } from '@/utils/permissions';

/**
 * PermissionRoute - Protects routes based on required permissions or roles
 * 
 * Usage:
 *   <PermissionRoute requiredPermission="user:manage">
 *     <UserManagementPage />
 *   </PermissionRoute>
 * 
 *   <PermissionRoute requiredRole="ADMIN">
 *     <AdminDashboard />
 *   </PermissionRoute>
 */
const PermissionRoute = ({
    children,
    requiredPermission,
    requiredPermissions,  // Array - requires ANY one
    requiredRole,
    requiredRoles,  // Array - requires ANY one
    allPermissions = false,  // If true, requires ALL permissions
    allRoles = false  // If true, requires ALL roles
}) => {
    const { user, isAuthenticated } = useSelector(state => state.auth);

    // If not authenticated, redirect to login
    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }

    // If no permissions or roles required, allow access
    if (!requiredPermission && !requiredPermissions && !requiredRole && !requiredRoles) {
        return children;
    }

    // Check single permission
    if (requiredPermission) {
        if (!hasPermission(user, requiredPermission)) {
            return <Navigate to="/403" replace />;
        }
    }

    // Check multiple permissions
    if (requiredPermissions && Array.isArray(requiredPermissions)) {
        const hasAccess = allPermissions
            ? requiredPermissions.every(p => hasPermission(user, p))
            : hasAnyPermission(user, requiredPermissions);

        if (!hasAccess) {
            return <Navigate to="/403" replace />;
        }
    }

    // Check single role
    if (requiredRole) {
        if (!hasRole(user, requiredRole)) {
            return <Navigate to="/403" replace />;
        }
    }

    // Check multiple roles
    if (requiredRoles && Array.isArray(requiredRoles)) {
        const hasAccess = allRoles
            ? requiredRoles.every(r => hasRole(user, r))
            : hasAnyRole(user, requiredRoles);

        if (!hasAccess) {
            return <Navigate to="/403" replace />;
        }
    }

    // All checks passed, allow access
    return children;
};

export default PermissionRoute;
