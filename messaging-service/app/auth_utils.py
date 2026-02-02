"""
Utilitaires d'authentification pour l'API et les WebSockets.
"""
from typing import Optional
from jose import jwt
from fastapi import HTTPException, status, WebSocket
from fastapi.security import OAuth2PasswordBearer

from .database import SessionLocal
import os
from dotenv import load_dotenv
from .models import User

# Configuration JWT (alignée avec app.dependencies)
load_dotenv()
SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-here")
ALGORITHM = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user_ws(token: str) -> Optional[User]:
    """
    Authentifie un utilisateur à partir d'un token JWT pour WebSocket.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les informations d'identification",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Décoder le token JWT
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        
        if user_id is None:
            return None
            
        # Récupérer l'utilisateur depuis la base de données
        db = SessionLocal()
        user = db.query(User).filter(User.id == user_id).first()
        db.close()
        
        return user
        
    except jwt.PyJWTError:
        return None
    except Exception as e:
        print(f"Erreur d'authentification WebSocket: {e}")
        return None

def create_access_token(data: dict) -> str:
    """
    Crée un nouveau token JWT.
    """
    to_encode = data.copy()
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
