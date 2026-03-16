-- 1. Clear existing role-permission associations and permissions
DELETE FROM `role_permission`;
DELETE FROM `permissions`;

-- 2. Reset auto-increment for permissions (optional, but good for cleanliness)
ALTER TABLE `permissions` AUTO_INCREMENT = 1;

-- 3. Insert new standardized permissions (Menu-Based)
INSERT INTO `permissions` (id, name, permission_string) VALUES 
-- User Management
(1, 'View Users', 'user:view'),
(2, 'Edit Users', 'user:edit'),

-- Fund Product Management
(3, 'View Products', 'fund:view'),
(4, 'Edit Products', 'fund:edit'),

-- Order Management
(5, 'View Orders', 'order:view'),
(6, 'Edit Orders', 'order:edit'),

-- Task Management
(7, 'View Tasks', 'task:view'),
(8, 'Edit Tasks', 'task:edit'),

-- System Management
(9, 'View System', 'system:view'),
(10, 'Edit System', 'system:edit');

-- 4. Re-assign ALL permissions to System Administrator (ROLE_ADMIN, id=1)
INSERT INTO `role_permission` (role_id, permission_id) VALUES 
(1, 1), (1, 2), -- user
(1, 3), (1, 4), -- fund
(1, 5), (1, 6), -- order
(1, 7), (1, 8), -- task
(1, 9), (1, 10); -- system

-- 5. Update Product Manager (ROLE_PRODUCT_MANAGER, id=2)
-- Give them view/edit for products, and view for orders (example)
DELETE FROM `role_permission` WHERE role_id = 2;
INSERT INTO `role_permission` (role_id, permission_id) VALUES 
(2, 3), (2, 4), -- fund:view, fund:edit
(2, 5);         -- order:view
