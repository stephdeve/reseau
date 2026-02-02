from typing import Dict, List, Optional
from fastapi import WebSocket
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Gestionnaire des connexions WebSocket actives."""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_rooms: Dict[str, List[str]] = {}
        self.room_users: Dict[str, List[str]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client connecté: {client_id}")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            # Retirer l'utilisateur de toutes les salles
            if client_id in self.user_rooms:
                for room in self.user_rooms[client_id]:
                    if room in self.room_users:
                        self.room_users[room].remove(client_id)
                del self.user_rooms[client_id]
            logger.info(f"Client déconnecté: {client_id}")

    async def send_personal_message(self, message: str, client_id: str):
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            await websocket.send_text(message)

    async def broadcast(self, message: str, room: str):
        if room in self.room_users:
            for user_id in self.room_users[room]:
                if user_id in self.active_connections:
                    await self.active_connections[user_id].send_text(message)

    async def join_room(self, user_id: str, room: str):
        if user_id not in self.user_rooms:
            self.user_rooms[user_id] = []
        if room not in self.room_users:
            self.room_users[room] = []
            
        if room not in self.user_rooms[user_id]:
            self.user_rooms[user_id].append(room)
            self.room_users[room].append(user_id)
            logger.info(f"Utilisateur {user_id} a rejoint la salle {room}")

    async def leave_room(self, user_id: str, room: str):
        if user_id in self.user_rooms and room in self.user_rooms[user_id]:
            self.user_rooms[user_id].remove(room)
            if room in self.room_users and user_id in self.room_users[room]:
                self.room_users[room].remove(user_id)
            logger.info(f"Utilisateur {user_id} a quitté la salle {room}")

# Créer une instance globale du gestionnaire de connexions
manager = ConnectionManager()
