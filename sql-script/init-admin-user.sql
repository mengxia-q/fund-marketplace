-- Administrator user initialization SQL script
-- Note: Use the following BCrypt encrypted password for 'admin'

INSERT INTO admin_user (username, password, create_time, update_time) 
VALUES 
('admin', '$2a$10$QBRQdAU9vi2DjcR8WyETUeaFoL9OE8EfvMTEnvZNCkgJK9Xsx//ve', NOW(), NOW());

-- username: admin
-- password: admin (BCrypt)