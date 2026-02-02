"""
Module d'authentification partagé entre les services.
Fournit des fonctions pour valider et décoder les tokens JWT.
"""
import os
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from typing import Optional

# Configuration de base
SECRET_KEY = os.getenv("JWT_SECRET", "your-256-bit-secret-your-256-bit-secret-your-256-bit-secret")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Schéma pour le token
class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None
    role: Optional[str] = None

# Schéma pour l'utilisateur
class User(BaseModel):
    username: str
    user_id: str
    role: str
    disabled: bool = False

# Schéma pour la réponse d'authentification
class Token(BaseModel):
    access_token: str
    token_type: str

# Configuration OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Crée un nouveau token JWT"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> TokenData:
    """Vérifie et décode un token JWT"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: str = payload.get("user_id")
        role: str = payload.get("role")
        
        if username is None or user_id is None:
            raise credentials_exception
            
        return TokenData(username=username, user_id=user_id, role=role)
    except JWTError:
        raise credentials_exception

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """Récupère l'utilisateur actuel à partir du token"""
    token_data = verify_token(token)
    
    # Ici, vous pourriez récupérer plus d'informations sur l'utilisateur depuis une base de données
    # Pour l'instant, nous utilisons les informations du token
    return User(
        username=token_data.username,
        user_id=token_data.user_id,
        role=token_data.role or "user"
    )

# Dépendance pour protéger les routes
def get_current_active_user(current_user: User = Depends(get_current_user)):
    """Vérifie que l'utilisateur est actif"""
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
