from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import EmailStr
from sqlalchemy.orm import Session

from ...database import get_db
from ... import crud, models
from ...dependencies import get_current_user
from ...schemas.user import User as UserSchema

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/by-email")
async def get_user_by_email(
    email: EmailStr,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Retourne un utilisateur par email (réservé aux utilisateurs authentifiés)."""
    user = await crud.get_user_by_email(db, email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Utilisateur non trouvé"}
        )
    return {"success": True, "data": {"user": UserSchema.model_validate(user, from_attributes=True)}}

@router.get("/search")
async def search_users(
    q: str,
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Recherche d'utilisateurs par nom, email, prénom ou nom. Exclut l'utilisateur courant."""
    users = await crud.search_users(db, q=q, skip=skip, limit=limit)
    users = [u for u in users if u.id != current_user.id]
    return {
        "success": True,
        "data": {"users": [UserSchema.model_validate(u, from_attributes=True) for u in users]},
    }
