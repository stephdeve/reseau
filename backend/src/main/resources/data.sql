-- Insertion des rôles de base
INSERT IGNORE INTO roles (name, description) VALUES 
('ROLE_USER', 'Utilisateur standard'),
('ROLE_ADMIN', 'Administrateur système'),
('ROLE_NETWORK_ADMIN', 'Administrateur réseau');

-- Mot de passe par défaut : Admin@123 (BCrypt)
INSERT IGNORE INTO users (username, email, password, first_name, last_name, enabled) VALUES
('admin', 'admin@reseau.local', '$2a$10$XURPShQNCsLjp1ESc2laoObo9QZDhxz73hJPaEv7/cBha4pk0AgP.', 'Admin', 'System', TRUE);

-- Attribution du rôle admin au premier utilisateur
INSERT IGNORE INTO user_roles (user_id, role_id)
SELECT u.id, r.id FROM users u, roles r 
WHERE u.username = 'admin' AND r.name = 'ROLE_ADMIN';
