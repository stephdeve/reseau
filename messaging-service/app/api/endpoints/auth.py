from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from typing import Optional
import hashlib

from ...database import get_db
from ... import crud, models
from ...schemas.user import User as UserSchema, UserCreate
from ...auth_utils import create_access_token, SECRET_KEY, ALGORITHM
from ...dependencies import get_current_user
from jose import jwt

router = APIRouter(prefix="/auth", tags=["auth"])

class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    confirmPassword: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/register")
async def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Vérifier confirmPassword
    if payload.confirmPassword is not None and payload.password != payload.confirmPassword:
        raise HTTPException(status_code=400, detail={"message": "Les mots de passe ne correspondent pas"})

    # Unicité username/email
    if await crud.get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail={"message": "Nom d'utilisateur déjà utilisé"})
    if await crud.get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail={"message": "Email déjà utilisé"})

    # Créer l'utilisateur (hash mot de passe)
    user_create = UserCreate(
        username=payload.username,
        email=payload.email,
        password=payload.password,
    )
    # Le hash est géré dans crud si nécessaire, sinon on transmet le clair et crud hash
    user = await crud.create_user(db, user_create)

    return {
        "success": True,
        "data": {
            "user": UserSchema.model_validate(user, from_attributes=True)
        }
    }

@router.post("/login")
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = await crud.get_user_by_email(db, payload.email)
    if not user:
        raise HTTPException(status_code=401, detail={"message": "Identifiants invalides"})

    # Vérifier mot de passe (hash SHA-256)
    expected_hash = user.hashed_password or ""
    provided_hash = hashlib.sha256(payload.password.encode()).hexdigest()
    if expected_hash != provided_hash:
        raise HTTPException(status_code=401, detail={"message": "Identifiants invalides"})

    access_token = create_access_token({"sub": user.id})
    refresh_token = access_token  # simple placeholder

    return {
        "success": True,
        "data": {
            "user": UserSchema.model_validate(user, from_attributes=True),
            "accessToken": access_token,
            "refreshToken": refresh_token,
        }
    }

@router.post("/logout")
async def logout():
    return {"success": True, "data": {"message": "Logged out"}}


# --- New endpoints expected by the frontend ---
class RefreshTokenRequest(BaseModel):
    refreshToken: str


@router.get("/me")
async def get_me(current_user: models.User = Depends(get_current_user)):
    """Return the authenticated user (used by the frontend on startup)."""
    return {
        "success": True,
        "data": {
            "user": UserSchema.model_validate(current_user, from_attributes=True)
        },
    }


@router.post("/refresh-token")
async def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Issue a new access token from the provided refresh token.
    For simplicity in dev, we validate by decoding and re-issuing a token with same subject.
    """
    try:
        decoded = jwt.decode(payload.refreshToken, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[str] = decoded.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail={"message": "Invalid token"})

        user = await crud.get_user(db, user_id=user_id)
        if not user:
            raise HTTPException(status_code=401, detail={"message": "User not found"})

        new_access = create_access_token({"sub": user.id})
        new_refresh = new_access  # simple placeholder

        return {
            "success": True,
            "data": {
                "accessToken": new_access,
                "refreshToken": new_refresh,
            },
        }
    except Exception:
        raise HTTPException(status_code=401, detail={"message": "Invalid or expired refresh token"})
