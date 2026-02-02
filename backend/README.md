# Backend - Gestion de Réseau

## Prérequis

- Java 17 ou supérieur
- Maven 3.8+
- MySQL 8.0+
- Node.js 16+ (pour le frontend)

## Configuration

1. **Base de données**
   - Exécutez le script `database/setup.sql` pour créer la base de données et l'utilisateur.
   - Les paramètres par défaut sont :
     - Base de données : `network_manager`
     - Utilisateur : `network_user`
     - Mot de passe : `Network@123`

2. **Configuration de l'application**
   - Copiez le fichier `application.yml` et renommez-le en `application-dev.yml` pour la configuration de développement.
   - Ajustez les paramètres selon votre environnement.

## Installation

```bash
# Installation des dépendances
mvn install

# Construction du projet
mvn clean package

# Exécution en mode développement
mvn spring-boot:run
```

## Accès

- **Application** : http://localhost:8080
- **API Documentation** : http://localhost:8080/swagger-ui.html
- **Base de données** : localhost:3306/network_manager

## Compte administrateur par défaut

- **Identifiant** : admin
- **Mot de passe** : Admin@123

## Développement

### Structure des packages

- `com.network.manager` : Point d'entrée de l'application
- `com.network.manager.controller` : Contrôleurs REST
- `com.network.manager.model` : Entités JPA
- `com.network.manager.repository` : Référentiels de données
- `com.network.manager.service` : Logique métier
- `com.network.manager.security` : Configuration de sécurité
- `com.network.manager.exception` : Gestion des exceptions

### Tests

```bash
# Exécuter tous les tests
mvn test

# Exécuter un test spécifique
mvn test -Dtest=NomDeLaClasseDeTest
```

## Déploiement

### Construction pour la production

```bash
mvn clean package -Pprod
```

### Variables d'environnement

| Variable | Description | Valeur par défaut |
|----------|-------------|-------------------|
| SPRING_DATASOURCE_URL | URL de la base de données | jdbc:mysql://localhost:3306/network_manager |
| SPRING_DATASOURCE_USERNAME | Utilisateur de la base de données | network_user |
| SPRING_DATASOURCE_PASSWORD | Mot de passe de la base de données | Network@123 |
| JWT_SECRET | Clé secrète pour JWT | your-256-bit-secret |

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.
