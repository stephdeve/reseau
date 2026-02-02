from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from sqlalchemy.orm import Session
from app.schemas import (
    Conversation, ConversationCreate, ConversationUpdate, ConversationDetail,
    Participant, ParticipantCreate
)
from ... import crud, models
from ...database import get_db
from ...dependencies import get_current_user
from datetime import datetime
import uuid

router = APIRouter(prefix="/conversations", tags=["conversations"])

@router.post("/", response_model=Conversation)
async def create_conversation(
    conversation: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Crée une nouvelle conversation."""
    # Vérifier que l'utilisateur actuel fait partie des participants
    if current_user.id not in [p.user_id for p in conversation.participants]:
        conversation.participants.append(ParticipantCreate(user_id=current_user.id, is_admin=True))
    
    # Créer la conversation
    db_conversation = await crud.create_conversation(db=db, conversation=conversation)
    return db_conversation

@router.get("/", response_model=List[Conversation])
async def list_conversations(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Liste les conversations de l'utilisateur connecté."""
    conversations = await crud.get_user_conversations(db, user_id=current_user.id, skip=skip, limit=limit)
    return conversations

@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Récupère les détails d'une conversation spécifique."""
    # Vérifier que l'utilisateur fait partie de la conversation
    participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=current_user.id)
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas accès à cette conversation"
        )
    
    conversation = await crud.get_conversation(db, conversation_id=conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation non trouvée"
        )
    
    return conversation

@router.post("/{conversation_id}/participants", response_model=Participant)
async def add_participant(
    conversation_id: str,
participant: ParticipantCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Ajoute un participant à une conversation."""
    # Vérifier que l'utilisateur est administrateur de la conversation
    admin_participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=current_user.id)
    if not admin_participant or not admin_participant.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action non autorisée"
        )
    
    # Vérifier que l'utilisateur à ajouter n'est pas déjà dans la conversation
    existing_participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=participant.user_id)
    if existing_participant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="L'utilisateur fait déjà partie de la conversation"
        )
    
    return await crud.add_participant(db=db, conversation_id=conversation_id, participant=participant)

@router.delete("/{conversation_id}/participants/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_participant(
    conversation_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Retire un participant d'une conversation."""
    # Vérifier que l'utilisateur est administrateur ou se retire lui-même
    if current_user.id != user_id:
        admin_participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=current_user.id)
        if not admin_participant or not admin_participant.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Action non autorisée"
            )
    
    # Vérifier que l'utilisateur à retirer est bien dans la conversation
    participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=user_id)
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Participant non trouvé"
        )
    
    await crud.remove_participant(db, participant_id=participant.id)
    return {"status": "success", "message": "Participant retiré avec succès"}

@router.put("/{conversation_id}", response_model=Conversation)
async def update_conversation(
    conversation_id: str,
conversation_update: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Met à jour les informations d'une conversation."""
    # Vérifier que l'utilisateur est administrateur de la conversation
    participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=current_user.id)
    if not participant or not participant.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action non autorisée"
        )
    
    return await crud.update_conversation(db, conversation_id=conversation_id, conversation=conversation_update)

@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Supprime une conversation."""
    # Vérifier que l'utilisateur est administrateur de la conversation
    participant = await crud.get_participant(db, conversation_id=conversation_id, user_id=current_user.id)
    if not participant or not participant.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action non autorisée"
        )
    
    await crud.delete_conversation(db, conversation_id=conversation_id)
    return {"status": "success", "message": "Conversation supprimée avec succès"}
