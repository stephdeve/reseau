from fastapi import APIRouter

# Créer un routeur pour les endpoints
router = APIRouter()

# Importer les routeurs des différents endpoints
from . import conversations, messages
from . import auth
from . import users

# Inclure les routeurs
router.include_router(conversations.router)
router.include_router(messages.router)
router.include_router(auth.router)
router.include_router(users.router)
