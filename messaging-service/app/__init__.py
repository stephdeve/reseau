"""
Package principal de l'application de messagerie.
"""
# Import des modèles pour les rendre disponibles au niveau du package
from .models import User, UserPublicKey, Conversation, Participant, Message
from .database import Base, engine, get_db

# Créer les tables de la base de données (à utiliser avec précaution en production)
def create_tables():
    """Crée toutes les tables dans la base de données."""
    Base.metadata.create_all(bind=engine)

# Import des routeurs API
from .api import api_router

__all__ = [
    'User',
    'UserPublicKey',
    'Conversation',
    'Participant',
    'Message',
    'Base',
    'engine',
    'get_db',
    'create_tables',
    'api_router'
]
