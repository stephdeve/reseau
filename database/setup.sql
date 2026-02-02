-- Création de la base de données
CREATE DATABASE IF NOT EXISTS network_manager 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

-- Création d'un utilisateur dédié
CREATE USER IF NOT EXISTS 'network_user'@'localhost' IDENTIFIED BY 'Network@123';
GRANT ALL PRIVILEGES ON network_manager.* TO 'network_user'@'localhost';
FLUSH PRIVILEGES;

-- Utilisation de la base de données
USE network_manager;

-- Table des utilisateurs (sera complétée par JPA plus tard)
-- Cette table est créée ici pour référence
CREATE TABLE IF NOT EXISTS users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
