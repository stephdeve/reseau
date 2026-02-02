from fastapi import Depends, HTTPException, status, WebSocket
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from . import models, schemas, crud
from .database import get_db, get_async_db
import os
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configuration JWT
SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 jours

# Schéma d'authentification
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/token")

# Fonctions d'authentification
def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Crée un nouveau token JWT."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> models.User:
    """Récupère l'utilisateur actuellement authentifié à partir du token JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les informations d'identification",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await crud.get_user(db, user_id=user_id)
    if user is None:
        raise credentials_exception
    
    return user

async def get_current_user_ws(
    token: str,
    db: Session = Depends(get_db)
) -> Optional[models.User]:
    """Version WebSocket de get_current_user qui ne lève pas d'exception."""
    if not token:
        return None
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
    except JWTError:
        return None
    
    return await crud.get_user(db, user_id=user_id)

# Vérification des rôles
def get_current_active_user(current_user: models.User = Depends(get_current_user)):
    """Vérifie que l'utilisateur est actif."""
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Utilisateur inactif")
    return current_user

# Vérification des permissions
def check_permission(required_permission: str):
    """Décorateur pour vérifier les permissions."""
    async def permission_checker(current_user: models.User = Depends(get_current_user)):
        # Implémentez la logique de vérification des permissions ici
        # Par exemple, vérifiez si l'utilisateur a le rôle requis
        return current_user
    
    return permission_checker

# Gestion des erreurs WebSocket
class WebSocketException(Exception):
    """Exception personnalisée pour les erreurs WebSocket."""
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message

# Dépendances pour les WebSockets
async def get_websocket_user(
    websocket: WebSocket,
    token: str,
    db: Session = Depends(get_db)
) -> Optional[models.User]:
    """Récupère l'utilisateur à partir du token WebSocket."""
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    
    user = await get_current_user_ws(token, db)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    
    return user

# Dépendances pour les opérations de base de données
def get_db_context():
    """Fournit un contexte de base de données."""
    db = next(get_db())
    try:
        yield db
    finally:
        db.close()

# Dépendances pour les opérations asynchrones
async def get_async_db_context():
    """Fournit un contexte de base de données asynchrone."""
    async with get_async_db() as db:
        try:
            yield db
        finally:
            await db.close()

# Dépendances pour les tâches en arrière-plan
class BackgroundTasks:
    """Classe utilitaire pour les tâches en arrière-plan."""
    def __init__(self):
        self.tasks = []
    
    def add_task(self, func, *args, **kwargs):
        """Ajoute une tâche à exécuter en arrière-plan."""
        self.tasks.append((func, args, kwargs))
    
    async def run_tasks(self):
        """Exécute toutes les tâches en arrière-plan."""
        for func, args, kwargs in self.tasks:
            try:
                if asyncio.iscoroutinefunction(func):
                    await func(*args, **kwargs)
                else:
                    # Exécute les fonctions synchrones dans un thread séparé
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(None, func, *args, **kwargs)
            except Exception as e:
                # Log l'erreur mais ne la fait pas remonter
                print(f"Erreur lors de l'exécution d'une tâche en arrière-plan: {e}")
