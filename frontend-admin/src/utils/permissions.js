// Permission utility functions for RBAC
// These functions check user permissions and roles based on the role-permission hierarchy

/**
 * Check if user has a specific permission
 * @param {Object} user - User object with roles array
 * @param {String} permissionString - Permission string to check (e.g., 'user:manage', 'product:create')
 * @returns {Boolean} true if user has the permission
 */
export const hasPermission = (user, permissionString) => {
    if (!user || !user.roles || !Array.isArray(user.roles)) {
        return false;
    }

    return user.roles.some(role => {
        if (!role.permissions || !Array.isArray(role.permissions)) {
            return false;
        }
        return role.permissions.some(p => p.permissionString === permissionString);
    });
};

/**
 * Check if user has ANY of the specified permissions
 * @param {Object} user - User object with roles array
 * @param {Array} permissionStrings - Array of permission strings
 * @returns {Boolean} true if user has at least one of the permissions
 */
export const hasAnyPermission = (user, permissionStrings) => {
    if (!Array.isArray(permissionStrings)) {
        return false;
    }
    return permissionStrings.some(permission => hasPermission(user, permission));
};

/**
 * Check if user has ALL of the specified permissions
 * @param {Object} user - User object with roles array
 * @param {Array} permissionStrings - Array of permission strings
 * @returns {Boolean} true if user has all of the permissions
 */
export const hasAllPermissions = (user, permissionStrings) => {
    if (!Array.isArray(permissionStrings)) {
        return false;
    }
    return permissionStrings.every(permission => hasPermission(user, permission));
};

/**
 * Check if user has a specific role
 * @param {Object} user - User object with roles array
 * @param {String} roleKey - Role key to check (e.g., 'ADMIN', 'PRODUCT_MANAGER')
 * @returns {Boolean} true if user has the role
 */
export const hasRole = (user, roleKey) => {
    if (!user || !user.roles || !Array.isArray(user.roles)) {
        return false;
    }

    // Normalize role key - handle both 'ADMIN' and 'ROLE_ADMIN' formats
    const normalizedRoleKey = roleKey.startsWith('ROLE_') ? roleKey : `ROLE_${roleKey}`;

    return user.roles.some(role => {
        const roleKeyValue = role.roleKey || '';
        const normalizedValue = roleKeyValue.startsWith('ROLE_') ? roleKeyValue : `ROLE_${roleKeyValue}`;
        return normalizedValue.toUpperCase() === normalizedRoleKey.toUpperCase();
    });
};

/**
 * Check if user has ANY of the specified roles
 * @param {Object} user - User object with roles array
 * @param {Array} roleKeys - Array of role keys
 * @returns {Boolean} true if user has at least one of the roles
 */
export const hasAnyRole = (user, roleKeys) => {
    if (!Array.isArray(roleKeys)) {
        return false;
    }
    return roleKeys.some(roleKey => hasRole(user, roleKey));
};

/**
 * Check if user has ALL of the specified roles
 * @param {Object} user - User object with roles array
 * @param {Array} roleKeys - Array of role keys
 * @returns {Boolean} true if user has all of the roles
 */
export const hasAllRoles = (user, roleKeys) => {
    if (!Array.isArray(roleKeys)) {
        return false;
    }
    return roleKeys.every(roleKey => hasRole(user, roleKey));
};

/**
 * Check if user is admin (has ADMIN role)
 * @param {Object} user - User object with roles array
 * @returns {Boolean} true if user is admin
 */
export const isAdmin = (user) => {
    return hasRole(user, 'ADMIN');
};

/**
 * Get all permissions for a user
 * @param {Object} user - User object with roles array
 * @returns {Array} Array of unique permission strings
 */
export const getUserPermissions = (user) => {
    if (!user || !user.roles || !Array.isArray(user.roles)) {
        return [];
    }

    const permissionSet = new Set();
    user.roles.forEach(role => {
        if (role.permissions && Array.isArray(role.permissions)) {
            role.permissions.forEach(p => {
                if (p.permissionString) {
                    permissionSet.add(p.permissionString);
                }
            });
        }
    });

    return Array.from(permissionSet);
};

/**
 * Get all role keys for a user
 * @param {Object} user - User object with roles array
 * @returns {Array} Array of role key strings
 */
export const getUserRoles = (user) => {
    if (!user || !user.roles || !Array.isArray(user.roles)) {
        return [];
    }

    return user.roles.map(role => role.roleKey || role.name).filter(Boolean);
};
