from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import Base, BaseModel

class User(Base, BaseModel):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    hashed_password = Column(String(255), nullable=True)
    disabled = Column(Boolean, default=False)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    public_key = relationship("UserPublicKey", back_populates="user", uselist=False)
    conversations = relationship("Participant", back_populates="user")
    messages = relationship("Message", back_populates="sender")
    read_messages = relationship("Message", secondary="message_read_by", back_populates="read_by")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"

class UserPublicKey(Base):
    __tablename__ = "user_public_keys"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    public_key = Column(String, nullable=False)
    algorithm = Column(String, default="RSA-2048")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="public_key")

    def __repr__(self):
        return f"<UserPublicKey(user_id={self.user_id}, algorithm='{self.algorithm}')>"
