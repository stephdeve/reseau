from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Enum, JSON, Table
from sqlalchemy.orm import relationship
from .base import Base, BaseModel, UUIDColumn
from sqlalchemy.dialects.mysql import VARCHAR

import uuid

class MessageType(PyEnum):
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    SYSTEM = "system"

class MessageStatus(PyEnum):
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"

# Table d'association pour read_by
UUID_LEN = 50
message_read_by = Table(
    "message_read_by",
    Base.metadata,
    Column(
        "message_id",
        VARCHAR(UUID_LEN, collation="utf8mb4_unicode_ci"),
        ForeignKey("messages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "user_id",
        VARCHAR(UUID_LEN, collation="utf8mb4_unicode_ci"),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Message(Base, BaseModel):
    __tablename__ = "messages"

    id = UUIDColumn(primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = UUIDColumn("conversations.id", nullable=False)
    sender_id = UUIDColumn("users.id", nullable=False)
    reply_to_id = UUIDColumn("messages.id", nullable=True)
    content = Column(Text, nullable=False)
    message_type = Column(Enum(MessageType), default=MessageType.TEXT, nullable=False)
    status = Column(Enum(MessageStatus), default=MessageStatus.SENT, nullable=False)
    metadata_ = Column("metadata", JSON, nullable=True)

    sender = relationship("User", back_populates="messages")
    conversation = relationship("Conversation", back_populates="messages")
    reply_to = relationship("Message", remote_side=[id], post_update=True)
    read_by = relationship("User", secondary=message_read_by, back_populates="read_messages")


    def __repr__(self):
        return f"<Message(id={self.id}, type='{self.message_type}', status='{self.status}')>"

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "sender_id": self.sender_id,
            "content": self.content,
            "message_type": self.message_type.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "reply_to_id": self.reply_to_id,
            "metadata": self.metadata_ or {},
            "read_by": [user.id for user in self.read_by],
        }
