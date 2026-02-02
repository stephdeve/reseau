"""
Schémas Pydantic pour les utilisateurs.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, HttpUrl

class UserBase(BaseModel):
    """Schéma de base pour un utilisateur."""
    username: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[HttpUrl] = None

class UserCreate(UserBase):
    """Schéma pour la création d'un utilisateur."""
    password: str

class UserUpdate(BaseModel):
    """Schéma pour la mise à jour d'un utilisateur."""
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    password: Optional[str] = None
    avatar_url: Optional[HttpUrl] = None

class UserPublicKeyBase(BaseModel):
    """Schéma de base pour une clé publique d'utilisateur."""
    public_key: str
    algorithm: str = "RSA-2048"

class UserPublicKeyCreate(UserPublicKeyBase):
    """Schéma pour la création d'une clé publique d'utilisateur."""
    pass

class UserPublicKey(UserPublicKeyBase):
    """Schéma pour une clé publique d'utilisateur."""
    id: str
    user_id: str
    created_at: datetime

    class Config:
        orm_mode = True

class UserInDBBase(UserBase):
    """Schéma de base pour un utilisateur en base de données."""
    id: str
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class User(UserInDBBase):
    """Schéma pour la lecture d'un utilisateur."""
    pass

class UserInDB(UserInDBBase):
    """Schéma pour un utilisateur en base de données."""
    hashed_password: str
