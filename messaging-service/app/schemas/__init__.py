"""Export des schémas Pydantic."""

from .message import (
    MessageType,
    MessageStatus,
    MessageBase,
    MessageCreate,
    MessageUpdate,
    MessageInDBBase,
    Message,
    MessageInDB,
    WebSocketMessage,
)

from .user import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserPublicKeyBase,
    UserPublicKeyCreate,
    UserPublicKey,
    UserInDBBase,
    User,
    UserInDB,
)

# Modèles de conversation
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from .user import User
# L'import de Message est déjà disponible via le module message importé plus haut

class ParticipantBase(BaseModel):
    user_id: str
    is_admin: bool = False
    is_muted: bool = False

class ParticipantCreate(ParticipantBase):
    pass

class ParticipantUpdate(BaseModel):
    is_admin: Optional[bool] = None
    is_muted: Optional[bool] = None

class Participant(ParticipantBase):
    id: str
    conversation_id: str
    joined_at: datetime
    left_at: Optional[datetime] = None
    user: User

    class Config:
        orm_mode = True

class ConversationBase(BaseModel):
    name: Optional[str] = None
    is_group: bool = False
    participants: List[ParticipantCreate] = []

class ConversationCreate(ConversationBase):
    pass

class ConversationUpdate(BaseModel):
    name: Optional[str] = None
    is_group: Optional[bool] = None

class Conversation(ConversationBase):
    id: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    participants: List[Participant] = []
    message_count: int = 0
    unread_count: int = 0

    class Config:
        orm_mode = True

from pydantic import Field

class ConversationDetail(Conversation):
    messages: List['Message'] = Field(default_factory=list)

class TypingNotification(BaseModel):
    user_id: str
    username: str
    conversation_id: str
    is_typing: bool
    timestamp: datetime

class NewMessageNotification(BaseModel):
    message: 'Message'  # Utilisation d'une chaîne pour éviter les imports circulaires
    conversation_id: str

class MessageDeletedNotification(BaseModel):
    message_id: str
    conversation_id: str
    deleted_by: str
    timestamp: datetime

__all__ = [
    # Message models
    "MessageType",
    "MessageStatus",
    "MessageBase",
    "MessageCreate",
    "MessageUpdate",
    "MessageInDBBase",
    "Message",
    "MessageInDB",
    "WebSocketMessage",
    
    # User models
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserPublicKeyBase",
    "UserPublicKeyCreate",
    "UserPublicKey",
    "UserInDBBase",
    "User",
    "UserInDB",
    
    # Conversation models
    "ParticipantBase",
    "ParticipantCreate",
    "ParticipantUpdate",
    "Participant",
    "ConversationBase",
    "ConversationCreate",
    "ConversationUpdate",
    "Conversation",
    "ConversationDetail",
    "TypingNotification",
    "NewMessageNotification",
    "MessageDeletedNotification",
]
