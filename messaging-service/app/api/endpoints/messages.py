from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, UploadFile, File
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.schemas import (
    Message, MessageCreate, MessageUpdate, MessageStatus,
    TypingNotification, NewMessageNotification, MessageDeletedNotification,
    Conversation, User
)
from ... import crud, models
from ...database import get_db
from ...dependencies import get_current_user, get_current_user_ws
from datetime import datetime
import json
import asyncio
import uuid
from pathlib import Path

router = APIRouter(prefix="/messages", tags=["messages"])

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self.user_conversations: dict[str, set[str]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        self.user_conversations[user_id] = set()

    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
        if user_id in self.user_conversations:
            del self.user_conversations[user_id]

    async def subscribe_to_conversation(self, user_id: str, conversation_id: str):
        if user_id in self.user_conversations:
            self.user_conversations[user_id].add(conversation_id)

    async def unsubscribe_from_conversation(self, user_id: str, conversation_id: str):
        if user_id in self.user_conversations:
            self.user_conversations[user_id].discard(conversation_id)

    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            try:
                await websocket.send_json(message)
            except Exception as e:
                print(f"Error sending message to {user_id}: {e}")
                self.disconnect(user_id)

    async def broadcast_to_conversation(self, message: dict, conversation_id: str, exclude: list[str] = None):
        if exclude is None:
            exclude = []
            
        for user_id, conversations in self.user_conversations.items():
            if user_id not in exclude and conversation_id in conversations:
                await self.send_personal_message(message, user_id)

manager = ConnectionManager()

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str, db: Session = Depends(get_db)):
    """Endpoint WebSocket pour la messagerie en temps réel."""
    try:
        user = await get_current_user_ws(token, db)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        await manager.connect(websocket, user.id)
        
        try:
            while True:
                data = await websocket.receive_text()
                try:
                    message_data = json.loads(data)
                    action = message_data.get("action")
                    
                    if action == "subscribe":
                        conversation_id = message_data.get("conversation_id")
                        if conversation_id:
                            await manager.subscribe_to_conversation(user.id, conversation_id)
                    
                    elif action == "unsubscribe":
                        conversation_id = message_data.get("conversation_id")
                        if conversation_id:
                            await manager.unsubscribe_from_conversation(user.id, conversation_id)
                    
                    elif action == "typing":
                        conversation_id = message_data.get("conversation_id")
                        if conversation_id:
                            await manager.broadcast_to_conversation(
                                {
                                    "type": "typing",
                                    "user_id": user.id,
                                    "conversation_id": conversation_id,
                                    "is_typing": message_data.get("is_typing", True)
                                },
                                conversation_id,
                                exclude=[user.id]
                            )
                    
                    elif action == "message":
                        message = await handle_new_message(
                            message_data=message_data,
                            user_id=user.id,
                            db=db
                        )
                        if message:
                            await manager.broadcast_to_conversation(
                                {
                                    "type": "new_message",
                                    "message": message.dict()
                                },
                                message.conversation_id,
                                exclude=[user.id]
                            )
                
                except json.JSONDecodeError:
                    print(f"Invalid JSON received from {user.id}")
                except Exception as e:
                    print(f"Error processing message: {e}")
        
        except WebSocketDisconnect:
            manager.disconnect(user.id)
    
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        if user and hasattr(user, 'id'):
            manager.disconnect(user.id)

async def handle_new_message(message_data: dict, user_id: str, db: Session) -> Optional[Message]:
    """Traite un nouveau message et le sauvegarde en base de données."""
    try:
        message_create = MessageCreate(
            conversation_id=message_data["conversation_id"],
            content=message_data["content"],
            message_type=message_data.get("message_type", "text"),
            reply_to_id=message_data.get("reply_to_id"),
            metadata=message_data.get("metadata", {})
        )
        
        # Vérifier que l'utilisateur fait partie de la conversation
        participant = await crud.get_participant(
            db,
            conversation_id=message_create.conversation_id,
            user_id=user_id
        )
        
        if not participant:
            return None
        
        # Créer le message
        message = await crud.create_message(
            db=db,
            message=message_create,
            sender_id=user_id
        )
        
        # Mettre à jour la date de dernière activité de la conversation
        await crud.update_conversation_last_activity(
            db,
            conversation_id=message.conversation_id
        )
        
        return message
    
    except Exception as e:
        print(f"Error handling new message: {e}")
        return None

@router.get("/{conversation_id}", response_model=List[Message])
async def get_messages(
    conversation_id: str,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Récupère les messages d'une conversation."""
    # Vérifier que l'utilisateur fait partie de la conversation
    participant = await crud.get_participant(
        db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )
    
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas accès à cette conversation"
        )
    
    # Marquer les messages comme lus
    await crud.mark_messages_as_read(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )
    
    # Récupérer les messages
    messages = await crud.get_messages(
        db=db,
        conversation_id=conversation_id,
        skip=skip,
        limit=limit
    )
    
    return messages

@router.post("/{conversation_id}/typing")
async def send_typing_indicator(
    conversation_id: str,
    is_typing: bool = True,
    current_user: models.User = Depends(get_current_user)
):
    """Envoie un indicateur de frappe en temps réel."""
    await manager.broadcast_to_conversation(
        {
            "type": "typing",
            "user_id": current_user.id,
            "username": current_user.username,
            "conversation_id": conversation_id,
            "is_typing": is_typing,
            "timestamp": datetime.utcnow().isoformat()
        },
        conversation_id,
        exclude=[current_user.id]
    )
    
    return {"status": "success"}


# -------- Upload d'attachements --------
@router.post("/upload")
async def upload_attachment(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
):
    """Upload un fichier et retourne son URL téléchargeable.
    Les fichiers sont stockés dans le dossier /uploads et servis via /uploads/<filename>.
    """
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Nom de fichier manquant")

        # Dossier uploads (même que main.py)
        base_dir = Path(__file__).resolve().parents[2]
        upload_dir = base_dir / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Générer un nom unique pour éviter les collisions
        ext = Path(file.filename).suffix
        safe_name = f"{uuid.uuid4().hex}{ext}"
        dest_path = upload_dir / safe_name

        content = await file.read()
        # Optionnel: limiter la taille (ex: 20 Mo)
        max_size = 20 * 1024 * 1024
        if len(content) > max_size:
            raise HTTPException(status_code=413, detail="Fichier trop volumineux")

        with dest_path.open("wb") as f:
            f.write(content)

        url_path = f"/uploads/{safe_name}"
        return {
            "success": True,
            "data": {
                "url": url_path,
                "name": file.filename,
                "size": len(content),
                "type": file.content_type or "application/octet-stream",
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail="Échec de l'upload")

@router.post("/{message_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_as_read(
    message_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Marque un message comme lu."""
    await crud.mark_message_as_read(
        db=db,
        message_id=message_id,
        user_id=current_user.id
    )
    
    return {"status": "success"}

@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    message_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Supprime un message."""
    message = await crud.get_message(db, message_id=message_id)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message non trouvé"
        )
    
    # Vérifier que l'utilisateur est l'expéditeur
    if message.sender_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez pas supprimer ce message"
        )
    
    await crud.delete_message(db, message_id=message_id)
    
    # Notifier les autres participants
    await manager.broadcast_to_conversation(
        {
            "type": "message_deleted",
            "message_id": message_id,
            "conversation_id": message.conversation_id,
            "deleted_by": current_user.id,
            "timestamp": datetime.utcnow().isoformat()
        },
        message.conversation_id,
        exclude=[current_user.id]
    )
    
    return {"status": "success"}
