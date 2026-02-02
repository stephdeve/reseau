"""
Script d'initialisation de la base de données.
Ce script crée toutes les tables nécessaires dans la base de données.
"""
import os
import sys
from pathlib import Path

# Ajouter le répertoire racine au chemin Python
sys.path.append(str(Path(__file__).parent))

# Importer uniquement ce qui est nécessaire pour l'initialisation
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base

# Configuration de la base de données
DATABASE_URL = "mysql+mysqlconnector://network_user:Network%40123@localhost:3306/network_manager"

# Créer le moteur SQLAlchemy
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    echo=True
)

Base = declarative_base()

def init_database():
    """Crée toutes les tables dans la base de données."""
    print("Création des tables dans la base de données...")
    
    # Importer les modèles après avoir défini Base
    from app.models.base import BaseModel
    from app.models.user import User, UserPublicKey
    from app.models.conversation import Conversation, Participant
    from app.models.message import Message, MessageRead
    
    # Créer toutes les tables
    Base.metadata.create_all(bind=engine)
    print("Tables créées avec succès!")

if __name__ == "__main__":
    init_database()
