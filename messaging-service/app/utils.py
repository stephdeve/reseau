# app/utils.py
def _room_for(conversation_id: str) -> str:
    """Retourne le nom de la room Socket.IO pour une conversation donnée."""
    return f"conv:{conversation_id}"
