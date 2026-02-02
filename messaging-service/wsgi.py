""
Fichier WSGI pour le déploiement en production.
Ce module contient l'application FastAPI qui sera utilisée par le serveur WSGI.
"""
import os
from app.main import app

# Cette condition est nécessaire pour certains serveurs WSGI comme Gunicorn
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("ENV") == "development",
        workers=int(os.getenv("WORKERS", "4")),
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
