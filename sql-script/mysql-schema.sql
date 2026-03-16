-- User table for customers
CREATE TABLE `user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `password` varchar(255) NOT NULL,
  `email` varchar(255) DEFAULT NULL,
  `phone` varchar(255) DEFAULT NULL,
  `risk_level` int DEFAULT NULL,
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Admin user table
CREATE TABLE `admin_user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `password` varchar(255) NOT NULL,
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Roles table
CREATE TABLE `roles` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL COMMENT 'Role name, e.g., System Administrator',
  `role_key` varchar(255) NOT NULL COMMENT 'Role key, e.g., ROLE_ADMIN',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_role_key` (`role_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Permissions table
CREATE TABLE `permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL COMMENT 'Permission name, e.g., Create Product',
  `permission_string` varchar(255) NOT NULL COMMENT 'Permission string for @PreAuthorize, e.g., product:create',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_permission_string` (`permission_string`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- User-Role relationship table
CREATE TABLE `admin_user_role` (
  `user_id` bigint NOT NULL,
  `role_id` bigint NOT NULL,
  PRIMARY KEY (`user_id`, `role_id`),
  FOREIGN KEY (`user_id`) REFERENCES `admin_user`(`id`),
  FOREIGN KEY (`role_id`) REFERENCES `roles`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Role-Permission relationship table
CREATE TABLE `role_permission` (
  `role_id` bigint NOT NULL,
  `permission_id` bigint NOT NULL,
  PRIMARY KEY (`role_id`, `permission_id`),
  FOREIGN KEY (`role_id`) REFERENCES `roles`(`id`),
  FOREIGN KEY (`permission_id`) REFERENCES `permissions`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Other tables remain the same...
CREATE TABLE `fund_product` (
  `id` varchar(36) NOT NULL,
  `name` varchar(255) NOT NULL,
  `code` varchar(255) NOT NULL,
  `type` varchar(255) DEFAULT NULL,
  `net_value` decimal(10,4) DEFAULT NULL,
  `daily_growth_rate` decimal(10,4) DEFAULT NULL,
  `risk_level` int DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `issuing_company` varchar(255) DEFAULT NULL,
  `description` text,
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `fund_order` (
  `id` varchar(36) NOT NULL,
  `user_id` bigint NOT NULL,
  `fund_code` varchar(255) NOT NULL,
  `transaction_type` tinyint NOT NULL COMMENT '0 for BUY, 1 for SELL',
  `amount` decimal(20,2) DEFAULT NULL COMMENT 'Amount for BUY orders',
  `shares` decimal(20,4) DEFAULT NULL COMMENT 'Shares for SELL orders',
  `transaction_price` decimal(10,4) DEFAULT NULL COMMENT 'Confirmed net value',
  `confirmed_amount` decimal(20,2) DEFAULT NULL COMMENT 'Confirmed final amount',
  `status` varchar(50) NOT NULL COMMENT 'e.g., PENDING_PAYMENT, CONFIRMED',
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `user_asset` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `fund_code` varchar(255) NOT NULL,
  `total_shares` decimal(20,4) NOT NULL,
  `total_cost` decimal(20,4) NOT NULL,
  `average_cost` decimal(20,4) NOT NULL,
  `current_value` decimal(20,4) DEFAULT NULL,
  `total_profit_loss` decimal(20,4) DEFAULT NULL,
  `profit_loss_percentage` decimal(10,4) DEFAULT NULL,
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_fund` (`user_id`, `fund_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `fund_net_value_history` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `fund_code` varchar(255) NOT NULL,
  `net_value` decimal(10,4) NOT NULL,
  `value_date` date NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_fund_date` (`fund_code`, `value_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `fund_sales_stats` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `fund_code` varchar(255) NOT NULL,
  `total_amount` decimal(20,2) NOT NULL,
  `stats_date` date NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `scheduled_task` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `job_name` varchar(255) NOT NULL,
  `job_group` varchar(255) NOT NULL,
  `cron_expression` varchar(255) NOT NULL,
  `kafka_topic` varchar(255) NOT NULL,
  `kafka_message` text,
  `status` varchar(50) NOT NULL COMMENT 'e.g., ACTIVE, PAUSED',
  `create_time` datetime DEFAULT NULL,
  `update_time` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_job_group_name` (`job_group`, `job_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Pre-insert data for RBAC
INSERT INTO `admin_user` (id, username, password) VALUES (1, 'admin', '{bcrypt}$2a$10$G.kSB5s1g4a.GsswBCdGzuwJISx4Q90KzM0i3xH.s2n3v5v.9vj.q'); -- password is 'password'
INSERT INTO `roles` (id, name, role_key) VALUES (1, 'System Administrator', 'ROLE_ADMIN'), (2, 'Product Manager', 'ROLE_PRODUCT_MANAGER');
INSERT INTO `permissions` (id, name, permission_string) VALUES (1, 'Create Product', 'product:create'), (2, 'Update Product', 'product:update'), (3, 'View All Users', 'user:view:all'), (4, 'Manage Users', 'user:manage'), (5, 'Manage Tasks', 'task:manage');

-- Assign roles to user
INSERT INTO `admin_user_role` (user_id, role_id) VALUES (1, 1); -- user 'admin' gets role 'ROLE_ADMIN'

-- Assign permissions to roles
INSERT INTO `role_permission` (role_id, permission_id) VALUES (1, 1), (1, 2), (1, 3), (1, 4), (1, 5); -- ROLE_ADMIN gets all permissions
INSERT INTO `role_permission` (role_id, permission_id) VALUES (2, 1), (2, 2); -- ROLE_PRODUCT_MANAGER gets product create/update permissions

-- Pre-insert scheduled tasks
INSERT INTO `scheduled_task` (`job_name`, `job_group`, `cron_expression`, `kafka_topic`, `kafka_message`, `status`, `create_time`, `update_time`) VALUES
('update-user-assets', 'asset-tasks', '0 0 1 * * ?', 'TASK_TRIGGER_UPDATE_USER_ASSETS', '{"source":"system-init"}', 'ACTIVE', NOW(), NOW()),
('update-fund-net-values', 'product-tasks', '0 0 0 * * ?', 'TASK_TRIGGER_UPDATE_NET_VALUE', '{"source":"system-init"}', 'ACTIVE', NOW(), NOW()),
('calculate-daily-sales', 'order-tasks', '0 10 0 * * ?', 'TASK_TRIGGER_SALES_STATS', '{"source":"system-init"}', 'ACTIVE', NOW(), NOW());

