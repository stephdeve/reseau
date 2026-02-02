from fastapi import APIRouter
from . import websocket as websockets
from . import endpoints

# Créer le routeur principal
api_router = APIRouter()

# Inclure les routeurs des différents modules
api_router.include_router(
    websockets.router,
    prefix="/ws",
    tags=["WebSocket"]
)

api_router.include_router(
    endpoints.conversations.router,
    prefix="/api",
    tags=["conversations"]
)

api_router.include_router(
    endpoints.users.router,
    prefix="/api",
    tags=["users"]
)

api_router.include_router(
    endpoints.messages.router,
    prefix="/api",
    tags=["messages"]
)

# Auth endpoints
api_router.include_router(
    endpoints.auth.router,
    prefix="/api",
    tags=["auth"]
)

api_router.include_router(
    websockets.router,
    prefix="",
    tags=["websockets"]
)
