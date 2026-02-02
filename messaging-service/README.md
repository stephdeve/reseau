# Service de messagerie

Service de messagerie en temps réel pour le réseau local.

## Fonctionnalités

- Messagerie instantanée en temps réel
- Conversations individuelles et de groupe
- Partage de fichiers
- Chiffrement de bout en bout
- Authentification JWT partagée avec le backend principal

## Configuration requise

- Python 3.8+
- PostgreSQL ou SQLite
- Variables d'environnement (voir `.env.example`)

## Installation

1. Cloner le dépôt :
   ```bash
   git clone [URL_DU_DEPOT]
   cd messaging-service
   ```

2. Créer un environnement virtuel :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows: .\\venv\\Scripts\\activate
   ```

3. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

4. Configurer les variables d'environnement :
   ```bash
   cp .env.example .env
   # Modifier les valeurs dans .env selon votre configuration
   ```

## Démarrer le service

```bash
uvicorn app.main:app --reload
```

Le service sera accessible à l'adresse : http://localhost:8001

## API Documentation

- Documentation interactive : http://localhost:8001/docs
- Documentation alternative : http://localhost:8001/redoc

## Développement

### Exécuter les tests

```bash
pytest
```

### Formater le code

```bash
black .
```

### Vérifier le style de code

```bash
flake8 .
```

## Déploiement

### Avec Docker

```bash
docker build -t messaging-service .
docker run -d --name messaging-service -p 8001:8001 --env-file .env messaging-service
```

### Variables d'environnement importantes

- `JWT_SECRET` : Doit correspondre à celui du backend principal
- `DATABASE_URL` : URL de connexion à la base de données
- `ALLOWED_ORIGINS` : Origines autorisées pour CORS

## Sécurité

- Tous les messages sont chiffrés de bout en bout
- L'authentification est gérée via JWT
- Le service ne doit être exposé qu'en réseau local

## Licence

[À définir]
