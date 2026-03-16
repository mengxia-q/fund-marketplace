-- RAG Permissions Initialization

-- 1. Insert new permissions for RAG
-- Note: IDs are auto-increment, so we let the database handle them.
-- We use INSERT IGNORE or check existence to avoid duplicates if run multiple times, 
-- but for this script we'll just use standard INSERTs assuming it's a fresh run or handled by migration tool.
-- Better to use INSERT INTO ... SELECT ... WHERE NOT EXISTS for idempotency if possible, 
-- but simple INSERTs are standard for this project's init scripts.

INSERT INTO `permissions` (`name`, `permission_string`) 
SELECT 'View RAG Knowledge Base', 'rag:view' 
WHERE NOT EXISTS (SELECT 1 FROM `permissions` WHERE `permission_string` = 'rag:view');

INSERT INTO `permissions` (`name`, `permission_string`) 
SELECT 'Upload RAG Documents', 'rag:upload' 
WHERE NOT EXISTS (SELECT 1 FROM `permissions` WHERE `permission_string` = 'rag:upload');

INSERT INTO `permissions` (`name`, `permission_string`) 
SELECT 'Delete RAG Documents', 'rag:delete' 
WHERE NOT EXISTS (SELECT 1 FROM `permissions` WHERE `permission_string` = 'rag:delete');

INSERT INTO `permissions` (`name`, `permission_string`) 
SELECT 'Search RAG Knowledge Base', 'rag:search' 
WHERE NOT EXISTS (SELECT 1 FROM `permissions` WHERE `permission_string` = 'rag:search');

-- 2. Assign these permissions to the System Administrator role (ID 1)
-- We need to get the IDs of the newly inserted permissions. 
-- In a real migration script we might use variables, but here we can do subqueries.

INSERT INTO `role_permission` (`role_id`, `permission_id`)
SELECT 1, id FROM `permissions` WHERE `permission_string` IN ('rag:view', 'rag:upload', 'rag:delete', 'rag:search')
AND id NOT IN (SELECT `permission_id` FROM `role_permission` WHERE `role_id` = 1);

