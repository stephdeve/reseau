from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from app.schemas import (
    UserCreate, UserUpdate, 
    ConversationCreate, ConversationUpdate,
    ParticipantCreate,
    MessageCreate, MessageUpdate
)
from . import models
import hashlib

# Opérations CRUD pour les utilisateurs
async def get_user(db: Session, user_id: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()

async def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()

async def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()

async def search_users(db: Session, q: str, skip: int = 0, limit: int = 10) -> List[models.User]:
    pattern = f"%{q}%"
    conditions = [
        models.User.username.ilike(pattern),
        models.User.email.ilike(pattern),
    ]
    if hasattr(models.User, 'first_name'):
        conditions.append(models.User.first_name.ilike(pattern))
    if hasattr(models.User, 'last_name'):
        conditions.append(models.User.last_name.ilike(pattern))

    return db.query(models.User).filter(or_(*conditions)).offset(skip).limit(limit).all()

async def create_user(db: Session, user: UserCreate) -> models.User:
    db_user = models.User(
        id=str(uuid.uuid4()),
        username=user.username,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        # Hasher le mot de passe avant de le stocker (SHA-256)
        hashed_password=hashlib.sha256(user.password.encode()).hexdigest(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

async def update_user(db: Session, user_id: str, user_update: UserUpdate) -> Optional[models.User]:
    db_user = await get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    if 'password' in update_data:
        # Hasher le mot de passe avant de le stocker (SHA-256)
        plain = update_data.pop('password')
        update_data['hashed_password'] = hashlib.sha256(plain.encode()).hexdigest()
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

# Opérations CRUD pour les conversations
async def create_conversation(db: Session, conversation: ConversationCreate) -> models.Conversation:
    """Crée une conversation. Pour les conversations directes (1:1),
    réutilise une conversation existante entre les deux utilisateurs si elle existe encore.
    """
    # Déterminer les participants uniques fournis
    participant_ids = list({p.user_id for p in (conversation.participants or [])})

    # Si c'est une conversation 1:1 non-groupe, tenter une recherche d'existant
    if not conversation.is_group and len(participant_ids) == 2:
        existing = await get_direct_conversation_between(db, participant_ids[0], participant_ids[1])
        if existing:
            return existing

    # Créer la conversation
    db_conversation = models.Conversation(
        id=str(uuid.uuid4()),
        name=conversation.name,
        is_group=conversation.is_group,
        created_by=participant_ids[0] if participant_ids else None,  # Le premier participant est le créateur
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_conversation)

    # Ajouter les participants
    for participant in conversation.participants:
        db_participant = models.Participant(
            id=str(uuid.uuid4()),
            user_id=participant.user_id,
            conversation_id=db_conversation.id,
            is_admin=participant.is_admin,
            is_muted=participant.is_muted
        )
        db.add(db_participant)

    db.commit()
    db.refresh(db_conversation)
    return db_conversation

async def get_direct_conversation_between(db: Session, user_a_id: str, user_b_id: str) -> Optional[models.Conversation]:
    """Retourne une conversation directe (non groupe) entre deux utilisateurs si elle existe.
    On considère une conversation directe comme ayant exactement 2 participants actifs (left_at IS NULL)
    et is_group == False.
    """
    users = {user_a_id, user_b_id}
    q = (
        db.query(models.Conversation)
        .join(models.Participant, models.Participant.conversation_id == models.Conversation.id)
        .filter(
            models.Conversation.is_group.is_(False),
            models.Participant.left_at.is_(None),
            models.Participant.user_id.in_(list(users)),
        )
        .group_by(models.Conversation.id)
        .having(func.count(func.distinct(models.Participant.user_id)) == 2)
        .order_by(models.Conversation.updated_at.desc())
    )
    conv = q.first()
    if conv:
        # Charger les participants et les users pour la sérialisation
        _ = conv.participants  # trigger lazy load
    return conv

async def get_conversation(db: Session, conversation_id: str) -> Optional[models.Conversation]:
    return db.query(models.Conversation).options(
        joinedload(models.Conversation.participants).joinedload(models.Participant.user)
    ).filter(models.Conversation.id == conversation_id).first()

async def get_user_conversations(
    db: Session,
    user_id: str,
    skip: int = 0,
    limit: int = 100,
) -> List[models.Conversation]:
    """Retourne les conversations auxquelles l'utilisateur participe (non quitté), sans doublons."""
    subq = (
        db.query(models.Participant.conversation_id)
        .filter(models.Participant.user_id == user_id, models.Participant.left_at.is_(None))
        .distinct()
        .subquery()
    )

    q = (
        db.query(models.Conversation)
        .join(subq, subq.c.conversation_id == models.Conversation.id)
        .options(joinedload(models.Conversation.participants).joinedload(models.Participant.user))
        .order_by(models.Conversation.updated_at.desc())
    )

    if skip:
        q = q.offset(skip)
    if limit:
        q = q.limit(limit)
    return q.all()

async def update_conversation(
    db: Session, 
    conversation_id: str, 
    conversation_update: ConversationUpdate,
) -> Optional[models.Conversation]:
    db_conversation = await get_conversation(db, conversation_id)
    if not db_conversation:
        return None
    
    update_data = conversation_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(db_conversation, field, value)
    
    db_conversation.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_conversation)
    return db_conversation

# Opérations CRUD pour les participants
async def add_participant(
    db: Session, 
    conversation_id: str, 
    participant: ParticipantCreate,
) -> models.Participant:
    db_participant = models.Participant(
        id=str(uuid.uuid4()),
        user_id=participant.user_id,
        conversation_id=conversation_id,
        # No joined_at field on model; created_at from BaseModel is sufficient
    )
    
    db.add(db_participant)
    db.commit()
    db.refresh(db_participant)
    
    # Mettre à jour la date de dernière activité de la conversation
    await update_conversation_last_activity(db, conversation_id)
    
    return db_participant

async def get_participant(
    db: Session, 
    conversation_id: str, 
    user_id: str
) -> Optional[models.Participant]:
    return db.query(models.Participant).filter(
        models.Participant.conversation_id == conversation_id,
        models.Participant.user_id == user_id,
        models.Participant.left_at.is_(None)
    ).first()

async def remove_participant(db: Session, participant_id: str) -> bool:
    participant = db.query(models.Participant).get(participant_id)
    if not participant:
        return False
    
    participant.left_at = datetime.utcnow()
    db.commit()
    return True

# Opérations CRUD pour les messages
async def create_message(
    db: Session, 
    message: MessageCreate, 
    sender_id: str
) -> models.Message:
    db_message = models.Message(
        id=str(uuid.uuid4()),
        conversation_id=message.conversation_id,
        sender_id=sender_id,
        content=message.content,
        message_type=message.message_type,
        reply_to_id=message.reply_to_id,
        status=models.MessageStatus.SENT,
        metadata_=message.metadata,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    
    # Mettre à jour la date de dernière activité de la conversation
    await update_conversation_last_activity(db, message.conversation_id)
    
    return db_message

async def get_message(db: Session, message_id: str) -> Optional[models.Message]:
    return db.query(models.Message).options(
        joinedload(models.Message.sender)
    ).filter(models.Message.id == message_id).first()

async def get_messages(
    db: Session, 
    conversation_id: str, 
    skip: int = 0, 
    limit: int = 50
) -> List[models.Message]:
    return db.query(models.Message).options(
        joinedload(models.Message.sender),
        joinedload(models.Message.reply_to)
    ).filter(
        models.Message.conversation_id == conversation_id
    ).order_by(
        models.Message.created_at.desc()
    ).offset(skip).limit(limit).all()

async def mark_message_as_read(
    db: Session, 
    message_id: str, 
    user_id: str
) -> bool:
    message = await get_message(db, message_id)
    if not message:
        return False

    # Déjà marqué comme lu ?
    if any(user.id == user_id for user in message.read_by):
        return True

    user = await get_user(db, user_id)
    if not user:
        return False

    message.read_by.append(user)

    # Mettre à jour le statut si tous les participants (hors émetteur) ont lu
    conversation = await get_conversation(db, message.conversation_id)
    if conversation:
        participant_ids = [p.user_id for p in conversation.participants if p.user_id != message.sender_id]
        read_by_ids = [r.id for r in message.read_by]

        if participant_ids and all(pid in read_by_ids for pid in participant_ids):
            message.status = models.MessageStatus.READ

    db.commit()
    db.refresh(message)
    return True

async def mark_messages_as_read(
    db: Session, 
    conversation_id: str, 
    user_id: str
) -> int:
    # Marquer tous les messages non lus comme lus
    unread_messages = db.query(models.Message).filter(
        models.Message.conversation_id == conversation_id,
        models.Message.sender_id != user_id,
        ~models.Message.read_by.any(models.User.id == user_id)
    ).all()
    
    read_count = 0
    for message in unread_messages:
        if await mark_message_as_read(db, message.id, user_id):
            read_count += 1
    
    return read_count

async def update_conversation_last_activity(db: Session, conversation_id: str) -> None:
    """Met à jour la date de dernière activité d'une conversation."""
    db_conversation = await get_conversation(db, conversation_id)
    if db_conversation:
        db_conversation.updated_at = datetime.utcnow()
        db.commit()

async def delete_message(db: Session, message_id: str) -> bool:
    message = await get_message(db, message_id)
    if not message:
        return False
    
    db.delete(message)
    db.commit()
    return True
