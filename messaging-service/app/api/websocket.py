"""
Gestion des WebSockets pour la messagerie en temps réel.
"""
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Union

from fastapi import WebSocket, WebSocketDisconnect, status
from fastapi.routing import APIRouter
from sqlalchemy.orm import Session

from ..db.database import SessionLocal
from ..models import Message, Participant, User
from ..schemas import (
    Message as MessageSchema,
    MessageCreate,
    MessageType,
    MessageStatus,
    WebSocketMessage
)
from ..auth_utils import get_current_user_ws
from ..connection_manager import manager as connection_manager

router = APIRouter()
logger = logging.getLogger(__name__)

# Gestion des messages entrants
async def handle_websocket_message(sender_id: str, message_data: Dict[str, Any]) -> None:
    """
    Traite un message WebSocket entrant.
    
    Args:
        sender_id: ID de l'expéditeur
        message_data: Données du message
    """
    try:
        # Valider le message avec le schéma
        ws_message = WebSocketMessage(**message_data)
        
        # Traiter le message en fonction de son type
        if ws_message.type == "message":
            await handle_chat_message(sender_id, ws_message.data)
        elif ws_message.type == "typing":
            await handle_typing_indicator(sender_id, ws_message.data)
        elif ws_message.type == "read":
            await handle_read_receipt(sender_id, ws_message.data)
        else:
            logger.warning(f"Type de message inconnu: {ws_message.type}")
    except Exception as e:
        logger.error(f"Erreur lors du traitement du message: {e}")
        logger.exception(e)  # Log l'exception complète pour le débogage

def create_message(db: Session, message_data: Dict[str, Any], sender_id: str) -> Message:
    """Crée un nouveau message dans la base de données."""
    try:
        # Valider les données avec le schéma
        message_create = MessageCreate(
            content=message_data["content"],
            conversation_id=message_data["conversation_id"],
            reply_to_id=message_data.get("reply_to_id"),
            message_type=MessageType(message_data.get("message_type", "text")),
            metadata=message_data.get("metadata")
        )
        
        # Créer l'objet Message
        db_message = Message(
            id=str(uuid.uuid4()),
            conversation_id=message_create.conversation_id,
            sender_id=sender_id,
            content=message_create.content,
            message_type=message_create.message_type,
            metadata_=message_create.metadata,
            reply_to_id=message_create.reply_to_id,
            status=MessageStatus.SENT
        )
        
        db.add(db_message)
        db.commit()
        db.refresh(db_message)
        
        return db_message
    except Exception as e:
        db.rollback()
        logger.error(f"Erreur lors de la création du message: {e}")
        raise

# Gestion des messages de chat
async def handle_chat_message(sender_id: str, data: Dict[str, Any]) -> None:
    """Traite un message de chat."""
    db = SessionLocal()
    try:
        # Créer le message dans la base de données
        message = create_message(db, data, sender_id)
        
        # Convertir le message en schéma Pydantic pour la diffusion
        message_schema = MessageSchema.from_orm(message)
        
        # Préparer le message à diffuser
        message_data = {
            "type": "message",
            "data": message_schema.dict()
        }
        
        # Diffuser le message à tous les participants sauf l'expéditeur
        await broadcast_to_conversation(
            message.conversation_id,
            message_data,
            exclude=[sender_id]
        )
        
        # Envoyer un accusé de réception à l'expéditeur
        if sender_id in connection_manager.active_connections:
            ack_message = {
                "type": "message_ack",
                "data": {
                    "message_id": str(message.id),
                    "status": "delivered"
                }
            }
            await connection_manager.send_personal_message(
                json.dumps(ack_message),
                sender_id
            )
            
    except Exception as e:
        logger.error(f"Erreur lors du traitement du message de chat: {e}")
        
        # Envoyer un message d'erreur à l'expéditeur
        if sender_id in connection_manager.active_connections:
            error_message = {
                "type": "error",
                "data": {
                    "message": "Erreur lors de l'envoi du message",
                    "code": "message_send_error"
                }
            }
            await connection_manager.send_personal_message(
                json.dumps(error_message),
                sender_id
            )
    finally:
        db.close()

# Gestion des indicateurs de frappe
async def handle_typing_indicator(sender_id: str, data: Dict[str, Any]) -> None:
    """Traite un indicateur de frappe."""
    try:
        conversation_id = data.get("conversation_id")
        if not conversation_id:
            return
            
        # Diffuser l'indicateur de frappe à tous les participants sauf l'expéditeur
        await broadcast_to_conversation(
            conversation_id,
            {
                "type": "typing",
                "user_id": sender_id,
                "conversation_id": conversation_id,
                "is_typing": data.get("is_typing", True)
            },
            exclude=[sender_id]
        )
    except Exception as e:
        logger.error(f"Erreur lors du traitement de l'indicateur de frappe: {e}")

# Gestion des accusés de lecture
async def handle_read_receipt(sender_id: str, data: Dict[str, Any]) -> None:
    """Traite un accusé de lecture."""
    db = SessionLocal()
    try:
        message_id = data.get("message_id")
        if not message_id:
            return
            
        # Enregistrer la lecture dans la base de données
        read = MessageRead(
            id=str(uuid.uuid4()),
            message_id=message_id,
            user_id=sender_id
        )
        
        db.add(read)
        db.commit()
        
        # Récupérer les informations du message
        message = db.query(Message).filter(Message.id == message_id).first()
        if not message:
            return
            
        # Diffuser l'accusé de lecture à l'expéditeur du message
        if str(message.sender_id) != sender_id:
            await connection_manager.send_personal_message(
                json.dumps({
                    "type": "read_receipt",
                    "message_id": message_id,
                    "user_id": sender_id,
                    "read_at": read.read_at.isoformat()
                }),
                str(message.sender_id)
            )
            
    except Exception as e:
        db.rollback()
        logger.error(f"Erreur lors du traitement de l'accusé de lecture: {e}")
    finally:
        db.close()

# Diffusion des messages
async def broadcast_to_conversation(
    conversation_id: str,
    message: Dict[str, Any],
    exclude: Optional[List[str]] = None
) -> None:
    """
    Diffuse un message à tous les participants d'une conversation.
    
    Args:
        conversation_id: ID de la conversation
        message: Données du message à diffuser
        exclude: Liste des IDs d'utilisateurs à exclure de la diffusion
    """
    exclude = exclude or []
    db = SessionLocal()
    
    try:
        # Récupérer les participants actifs de la conversation
        participants = db.query(Participant).filter(
            Participant.conversation_id == conversation_id,
            Participant.left_at.is_(None)
        ).all()
        
        # Préparer le message à envoyer
        message_json = json.dumps(message, default=str)
        
        # Envoyer le message à chaque participant connecté
        for participant in participants:
            user_id = str(participant.user_id)
            if user_id not in exclude and user_id in connection_manager.active_connections:
                try:
                    await connection_manager.send_personal_message(
                        message_json,
                        user_id
                    )
                except Exception as e:
                    logger.error(f"Erreur lors de l'envoi au participant {user_id}: {e}")
                    # Gérer la déconnexion si nécessaire
                    connection_manager.disconnect(user_id)
                    
        # Mettre à jour le statut des messages si nécessaire
        if message.get("type") == "message":
            message_id = message.get("data", {}).get("id")
            if message_id:
                db_message = db.query(Message).filter(Message.id == message_id).first()
                if db_message and db_message.status == MessageStatus.SENDING:
                    db_message.status = MessageStatus.DELIVERED
                    db.commit()
                    
    except Exception as e:
        logger.error(f"Erreur lors de la diffusion du message: {e}")
        logger.exception(e)
    finally:
        db.close()

# Point d'entrée WebSocket
@router.websocket("/{conversation_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    conversation_id: str,
    token: str
):
    """
    Point d'entrée WebSocket pour la messagerie en temps réel.
    
    Args:
        websocket: Connexion WebSocket
        conversation_id: ID de la conversation
        token: JWT pour l'authentification
    """
    # Authentifier l'utilisateur
    user = await get_current_user_ws(token)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    user_id = str(user.id)
    
    # Accepter la connexion WebSocket
    await websocket.accept()
    
    # Enregistrer la connexion
    await connection_manager.connect(websocket, user_id)
    
    try:
        # Vérifier que l'utilisateur est bien un participant de la conversation
        db = SessionLocal()
        participant = db.query(Participant).filter(
            Participant.user_id == user_id,
            Participant.conversation_id == conversation_id,
            Participant.left_at.is_(None)
        ).first()
        
        if not participant:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            logger.warning(f"Accès refusé: utilisateur {user_id} non autorisé dans la conversation {conversation_id}")
            return
            
        # Rejoindre la conversation
        await connection_manager.join_room(user_id, conversation_id)
        logger.info(f"Utilisateur {user_id} connecté à la conversation {conversation_id}")
        
        # Envoyer un message de confirmation de connexion
        await connection_manager.send_personal_message(
            json.dumps({
                "type": "connection_established",
                "data": {
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }),
            user_id
        )
        
        # Boucle principale de réception des messages
        while True:
            try:
                # Attendre un message du client
                data = await websocket.receive_text()
                logger.debug(f"Message reçu de {user_id}: {data}")
                
                # Traiter le message
                try:
                    message_data = json.loads(data)
                    await handle_websocket_message(user_id, message_data)
                except json.JSONDecodeError:
                    logger.error(f"Message JSON invalide reçu: {data}")
                    await connection_manager.send_personal_message(
                        json.dumps({
                            "type": "error",
                            "data": {
                                "message": "Format de message invalide",
                                "code": "invalid_message_format"
                            }
                        }),
                        user_id
                    )
                
            except WebSocketDisconnect:
                logger.info(f"Déconnexion de l'utilisateur {user_id}")
                break
            except Exception as e:
                logger.error(f"Erreur lors du traitement du message: {e}")
                logger.exception(e)
                
    except Exception as e:
        logger.error(f"Erreur WebSocket: {e}")
        logger.exception(e)
    finally:
        # Nettoyage
        if db:
            db.close()
        await connection_manager.leave_room(user_id, conversation_id)
        connection_manager.disconnect(user_id)
        logger.info(f"Connexion WebSocket fermée pour l'utilisateur {user_id}")
        connection_manager.disconnect(user_id)
