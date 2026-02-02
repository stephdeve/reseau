import os
from typing import AsyncGenerator, Generator, Any
from contextlib import contextmanager, asynccontextmanager

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, scoped_session, Session as _Session
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configuration de la base de données
SYNC_DATABASE_URL = os.getenv(
    "SYNC_DATABASE_URL",
    "mysql+pymysql://network_user:Network%40123@localhost:3306/gestion-reseau"
)

ASYNC_DATABASE_URL = os.getenv(
    "ASYNC_DATABASE_URL",
    "mysql+aiomysql://network_user:Network%40123@localhost:3306/gestion-reseau"
)

# Créer le moteur SQLAlchemy synchrone
engine = create_engine(
    SYNC_DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    echo=bool(os.getenv("SQL_ECHO", "False").lower() == "true")
)

# Créer une session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Session de base de données
db_session = scoped_session(SessionLocal)

# Importer les modèles après la définition de Base pour éviter les références circulaires
from .models import base

# Exporter Base pour les imports externes
Base = base.Base

# Gestionnaire de contexte pour les sessions de base de données
def get_db() -> Generator[_Session, None, None]:
    """Fournit une instance de session de base de données."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def get_db_ctx() -> Generator[_Session, None, None]:
    """Fournit une instance de session de base de données en tant que gestionnaire de contexte."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

def init_db():
    """Initialise la base de données en créant toutes les tables."""
    print("Création des tables...")
    base.Base.metadata.create_all(bind=engine)
    print("Tables créées avec succès!")

def drop_db():
    """Supprime toutes les tables de la base de données."""
    print("Suppression des tables...")
    base.Base.metadata.drop_all(bind=engine)
    print("Tables supprimées avec succès!")

def recreate_db():
    """Réinitialise complètement la base de données."""
    drop_db()
    init_db()

# Importer les modèles après la définition de Base pour éviter les références circulaires
from .models.user import User, UserPublicKey
from .models.conversation import Conversation, Participant
from .models.message import Message

# Créer le moteur asynchrone
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=bool(os.getenv("SQL_ECHO", "False").lower() == "true"),
    pool_pre_ping=True,
    poolclass=NullPool,  # NullPool ne nécessite pas pool_size ni max_overflow
    pool_recycle=3600
)

# Session factory asynchrone
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Générateur de session asynchrone
async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Fournit une instance de session de base de données asynchrone."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            raise e
        finally:
            await session.close()
