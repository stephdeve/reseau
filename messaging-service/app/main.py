# app/main.py
import os
import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime
import inspect

from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Try to import socketio (may be None if not installed)
try:
    import socketio  # type: ignore
except Exception:
    socketio = None

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("messaging_service.log")],
)
logger = logging.getLogger(__name__)

# Load env (project root .env)
load_dotenv()
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# Import DB init and routers (assume exist)
from .database import init_db  # must exist
from .database import get_db_ctx
from . import crud, models
from .schemas import MessageCreate
from .api import api_router  # must exist
# optional helper to auth via ws token (if you have it)
try:
    from .auth_utils import get_current_user_ws  # type: ignore
except Exception:
    get_current_user_ws = None  # optional

# Connection manager example (kept for regular WebSocket support)
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]

    async def send_personal_message(self, message: str, user_id: str):
        if user_id in self.active_connections:
            await self.active_connections[user_id].send_text(message)

    async def broadcast(self, message: str, exclude: List[str] = None):
        exclude = exclude or []
        for user_id, connection in list(self.active_connections.items()):
            if user_id not in exclude:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    logger.error("Error sending to %s: %s", user_id, e)
                    self.disconnect(user_id)


manager = ConnectionManager()

# Lifespan: init DB at startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down...")

# Create FastAPI app
app = FastAPI(
    title="Messaging Service API",
    description="API pour le service de messagerie en temps réel",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Static files for uploads (serve attachments)
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
try:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    logger.exception("Failed to create uploads directory: %s", UPLOAD_DIR)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# --- CORS setup ---
_allowed_env = os.getenv("ALLOWED_ORIGINS", "").strip()
if _allowed_env:
    allowed_origins = [o.strip() for o in _allowed_env.split(",") if o.strip()]
else:
    # sensible default during dev:
    allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

logger.info("CORS allowed origins: %s", allowed_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Socket.IO setup (if installed) ---
# We'll create sio, register events, then build the final ASGI app that wraps FastAPI.
asgi_app = app  # default if no socketio installed

if socketio is not None:
    # Use the SAME allowed_origins list for Socket.IO (explicit list, not regex)
    cors_origins = allowed_origins

    # Create server and register events
    sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=cors_origins)
    # Example mapping sid -> user id
    _sid_to_user: Dict[str, str] = {}

    async def _maybe_await(result):
        """Await the result only if it's awaitable.
        Some python-socketio methods are sync in certain versions/backends.
        """
        if inspect.isawaitable(result):
            return await result
        return result

    @sio.event
    async def connect(sid, environ, auth):
        try:
            logger.info("Socket.IO connect attempt sid=%s auth=%s", sid, auth)
            token = None
            if isinstance(auth, dict):
                token = auth.get("token") or auth.get("authorization") or auth.get("Authorization")
            if token and isinstance(token, str) and token.startswith("Bearer "):
                token = token.split(" ", 1)[1]
            if not token:
                logger.warning("Socket.IO no token provided; disconnecting sid=%s", sid)
                await sio.disconnect(sid)
                return
            user = None
            if token and get_current_user_ws:
                user = await get_current_user_ws(token)
            logger.info("Socket.IO token resolved sid=%s user=%s", sid, getattr(user, "id", None))
            if not user:
                logger.warning("Socket.IO auth failed; disconnecting sid=%s", sid)
                await sio.disconnect(sid)
                return
            _sid_to_user[sid] = str(user.id)
            logger.info("Socket.IO client connected: %s (user %s)", sid, user.id)
            # Diffuser la présence en ligne à tous les clients
            try:
                await _maybe_await(sio.emit("message", {"type": "user_online", "data": {"userId": str(user.id), "isOnline": True}}))
            except Exception:
                logger.exception("emit user_online on connect failed")
            # Envoyer au nouveau client l'instantané des utilisateurs déjà en ligne
            try:
                online_ids = list({uid for uid in _sid_to_user.values() if uid})
                await _maybe_await(
                    sio.emit(
                        "message",
                        {"type": "user_online_batch", "data": {"userIds": online_ids}},
                        room=sid,
                    )
                )
            except Exception:
                logger.exception("emit user_online_batch to new client failed")

            # Joindre automatiquement toutes les conversations de l'utilisateur
            try:
                with get_db_ctx() as db:
                    convs = await crud.get_user_conversations(db, user_id=str(user.id), skip=0, limit=500)
                    for conv in convs:
                        await _maybe_await(sio.enter_room(sid, _room_for(str(conv.id))))
            except Exception:
                logger.exception("auto join conversations on connect failed")
        except Exception as e:
            logger.exception("Error during Socket.IO connect: %s", e)
            await sio.disconnect(sid)

    @sio.event
    async def disconnect(sid):
        logger.info("Socket.IO client disconnected: %s", sid)
        uid = _sid_to_user.pop(sid, None)
        if uid:
            # Diffuser la présence hors-ligne
            try:
                await _maybe_await(
                    sio.emit(
                        "message",
                        {
                            "type": "user_online",
                            "data": {
                                "userId": uid,
                                "isOnline": False,
                                "lastSeen": datetime.utcnow().isoformat(),
                            },
                        },
                    )
                )
            except Exception:
                logger.exception("emit user_online on disconnect failed")

    def _room_for(conversation_id: str) -> str:
        return f"conv:{conversation_id}"

    @sio.event
    async def join(sid, data):
        try:
            conv_id = (data or {}).get("conversationId") or (data or {}).get("conversation_id")
            if not conv_id:
                return
            await _maybe_await(sio.enter_room(sid, _room_for(str(conv_id))))
        except Exception as e:
            logger.exception("join error: %s", e)

    @sio.event
    async def leave(sid, data):
        try:
            conv_id = (data or {}).get("conversationId") or (data or {}).get("conversation_id")
            if not conv_id:
                return
            await _maybe_await(sio.leave_room(sid, _room_for(str(conv_id))))
        except Exception as e:
            logger.exception("leave error: %s", e)

    @sio.event
    async def message(sid, payload):
        try:
            d = (payload or {}).get("data") if isinstance(payload, dict) else {}
            conv_id = (d or {}).get("conversationId") or (d or {}).get("conversation_id")
            if not conv_id:
                return

            # Déduire l'expéditeur depuis la connexion
            sender_id = _sid_to_user.get(sid) or (d or {}).get("senderId")

            saved = None
            try:
                # Persister le message en base si possible
                with get_db_ctx() as db:
                    # Vérifier que l'expéditeur fait partie de la conversation
                    participant = await crud.get_participant(db, conversation_id=str(conv_id), user_id=str(sender_id))
                    if participant:
                        msg_create = MessageCreate(
                            conversation_id=str(conv_id),
                            content=(d or {}).get("content", ""),
                            message_type=(d or {}).get("type", "text"),
                            reply_to_id=(d or {}).get("replyToId"),
                            metadata=(d or {}).get("metadata") or {},
                        )
                        saved = await crud.create_message(db=db, message=msg_create, sender_id=str(sender_id))
                        await crud.update_conversation_last_activity(db, str(conv_id))
            except Exception as e:
                logger.exception("message persist error: %s", e)

            # Construire le payload normalisé envoyé aux autres clients
            data_for_clients = dict(d or {})
            if saved is not None:
                md = saved.to_dict() if hasattr(saved, "to_dict") else None
                if md:
                    data_for_clients.update(
                        {
                            "id": md.get("id"),
                            "conversationId": md.get("conversation_id"),
                            "senderId": md.get("sender_id"),
                            "content": md.get("content"),
                            "type": md.get("message_type"),
                            "status": md.get("status"),
                            "metadata": md.get("metadata"),
                            "replyToId": md.get("reply_to_id"),
                            "createdAt": md.get("created_at"),
                            "updatedAt": md.get("updated_at"),
                        }
                    )

            out = {"type": "message", "data": data_for_clients}
            room_name = _room_for(str(conv_id))
            await _maybe_await(sio.emit("message", out, room=room_name, skip_sid=sid))

            # Sécu: envoyer directement aux SIDs des participants non encore dans la room
            try:
                target_user_ids = []
                if saved is not None:
                    # Charger les participants de la conversation
                    with get_db_ctx() as db:
                        conv = await crud.get_conversation(db, str(conv_id))
                        if conv:
                            target_user_ids = [p.user_id for p in conv.participants or [] if p.user_id]
                if not target_user_ids:
                    # fallback: si pas de conv, tenter la donnée d'entrée
                    part = (d or {}).get("participants") or []
                    if isinstance(part, list):
                        target_user_ids = [str(x) for x in part if isinstance(x, str)]

                # Pour chaque sid connu d'un participant, si pas déjà dans la room, envoyer directement
                for other_sid, uid in list(_sid_to_user.items()):
                    if not uid or uid == sender_id:
                        continue
                    if target_user_ids and uid not in target_user_ids:
                        continue
                    try:
                        rooms = sio.rooms(other_sid) if hasattr(sio, "rooms") else []
                        if not rooms or room_name not in list(rooms):
                            await _maybe_await(sio.emit("message", out, room=other_sid))
                    except Exception:
                        logger.exception("direct emit to sid=%s failed", other_sid)
            except Exception:
                logger.exception("fallback direct delivery failed")
        except Exception as e:
            logger.exception("message error: %s", e)

    @sio.event
    async def typing(sid, payload):
        try:
            d = (payload or {}).get("data") if isinstance(payload, dict) else None
            conv_id = (d or {}).get("conversationId") or (d or {}).get("conversation_id")
            if not conv_id:
                return
            out = {"type": "typing", "data": d}
            await _maybe_await(sio.emit("message", out, room=_room_for(str(conv_id)), skip_sid=sid))
        except Exception as e:
            logger.exception("typing error: %s", e)

    @sio.event
    async def read(sid, payload):
        try:
            d = (payload or {}).get("data") if isinstance(payload, dict) else None
            conv_id = (d or {}).get("conversationId") or (d or {}).get("conversation_id")
            if not conv_id:
                return
            out = {"type": "read_receipt", "data": d}
            await _maybe_await(sio.emit("message", out, room=_room_for(str(conv_id)), skip_sid=sid))
        except Exception as e:
            logger.exception("read error: %s", e)

    # Build ASGI app that serves socket.io and falls back to FastAPI for other paths
    socketio_asgi = socketio.ASGIApp(sio, other_asgi_app=app)
    asgi_app = socketio_asgi
    logger.info("Socket.IO configured and ASGI app created (CORS=%s)", cors_origins)
else:
    logger.warning("python-socketio not installed or failed to import; /socket.io will return 404. Install python-socketio and restart.")

# Include API routers (still target the FastAPI app)
app.include_router(api_router)  # this attaches under /api/... if your router configured so

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "messaging"}

# If run as script, run uvicorn on the ASGI app (this will include socketio if available)
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    # Note: we run the 'asgi_app' so Socket.IO is active when present.
    uvicorn.run("app.main:asgi_app", host="0.0.0.0", port=port, reload=True)
    