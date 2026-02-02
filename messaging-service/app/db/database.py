from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker, scoped_session
import os
from dotenv import load_dotenv
from ..models.base import Base

# Charger les variables d'environnement
load_dotenv()

# Configuration de la base de données
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")

# Créer le moteur de base de données
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

# Session de base de données
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Import des modèles
from ..models.user import User, UserPublicKey
from ..models.conversation import Conversation, Participant
from ..models.message import Message

def get_db():
    """Fournit une instance de session de base de données."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialise la base de données."""
    # Créer toutes les tables
    inspector = inspect(engine)
    
    # Vérifier si les tables existent déjà
    tables_needed = {'users', 'user_public_keys', 'conversations', 'participants', 'messages'}
    existing_tables = set(inspector.get_table_names())
    
    # Ne créer que les tables qui n'existent pas déjà
    if not tables_needed.issubset(existing_tables):
        Base.metadata.create_all(bind=engine)
        print("Base de données initialisée avec succès.")
    else:
        print("Les tables existent déjà. Aucune action nécessaire.")
