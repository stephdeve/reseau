"""
Script simplifié d'initialisation de la base de données.
Ce script crée toutes les tables nécessaires dans la base de données.
"""
import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, MetaData, Table, Column, String, Integer, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import declarative_base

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

# Créer une base déclarative
Base = declarative_base()

# Définir les modèles directement ici pour éviter les imports circulaires
class UserPublicKey(Base):
    __tablename__ = "user_public_keys"
    
    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    public_key = Column(Text, nullable=False)
    algorithm = Column(String(50), default="RSA-2048")
    created_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(50), primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    hashed_password = Column(String(255), nullable=True)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    disabled = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime, server_default="CURRENT_TIMESTAMP", onupdate="CURRENT_TIMESTAMP")

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String(50), primary_key=True, index=True)
    title = Column(String(100), nullable=True)
    is_group = Column(Boolean, default=False)
    created_by = Column(String(50), nullable=False)
    created_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime, server_default="CURRENT_TIMESTAMP", onupdate="CURRENT_TIMESTAMP")

class Participant(Base):
    __tablename__ = "participants"
    
    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id = Column(String(50), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    joined_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")
    left_at = Column(DateTime, nullable=True)
    is_admin = Column(Boolean, default=False)
    
    __table_args__ = (
        {'mysql_charset': 'utf8mb4', 'mysql_engine': 'InnoDB'},
    )

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(String(50), primary_key=True, index=True)
    conversation_id = Column(String(50), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    sender_id = Column(String(50), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    content_type = Column(String(20), default="text")
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime, server_default="CURRENT_TIMESTAMP", onupdate="CURRENT_TIMESTAMP")

class MessageRead(Base):
    __tablename__ = "message_reads"
    
    id = Column(String(50), primary_key=True, index=True)
    message_id = Column(String(50), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    read_at = Column(DateTime, server_default="CURRENT_TIMESTAMP")
    
    __table_args__ = (
        {'mysql_charset': 'utf8mb4', 'mysql_engine': 'InnoDB'},
    )

def init_database():
    """Crée toutes les tables dans la base de données."""
    print("Création des tables dans la base de données...")
    
    # Créer toutes les tables
    Base.metadata.create_all(bind=engine)
    print("Tables créées avec succès!")

if __name__ == "__main__":
    init_database()
