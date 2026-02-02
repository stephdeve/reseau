"""
Schémas Pydantic pour les messages.
"""
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """Types de messages pris en charge."""
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    SYSTEM = "system"


class MessageStatus(str, Enum):
    """États possibles d'un message."""
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class MessageBase(BaseModel):
    """Schéma de base pour un message."""
    content: str = Field(..., description="Contenu du message")
    message_type: MessageType = Field(default=MessageType.TEXT, description="Type de message")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Métadonnées supplémentaires")


class MessageCreate(MessageBase):
    """Schéma pour la création d'un message."""
    conversation_id: str = Field(..., description="ID de la conversation")
    reply_to_id: Optional[str] = Field(None, description="ID du message auquel répondre")


class MessageUpdate(BaseModel):
    """Schéma pour la mise à jour d'un message."""
    content: Optional[str] = Field(None, description="Nouveau contenu du message")
    status: Optional[MessageStatus] = Field(None, description="Nouvel état du message")


class MessageInDBBase(MessageBase):
    """Schéma de base pour un message en base de données."""
    id: str = Field(..., description="ID unique du message")
    conversation_id: str = Field(..., description="ID de la conversation")
    sender_id: str = Field(..., description="ID de l'expéditeur")
    reply_to_id: Optional[str] = Field(None, description="ID du message auquel répondre")
    status: MessageStatus = Field(default=MessageStatus.SENT, description="État du message")
    created_at: datetime = Field(..., description="Date de création")
    updated_at: datetime = Field(..., description="Date de dernière mise à jour")

    class Config:
        orm_mode = True


class Message(MessageInDBBase):
    """Schéma pour la lecture d'un message."""
    pass


class MessageInDB(MessageInDBBase):
    """Schéma pour un message en base de données."""
    pass


class WebSocketMessage(BaseModel):
    """Schéma pour les messages WebSocket."""
    type: str = Field(..., description="Type de message (message, typing, read)")
    data: Dict[str, Any] = Field(..., description="Données du message")
