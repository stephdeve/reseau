"""
Module partagé entre le backend principal et le service de messagerie.
Contient les modèles et utilitaires communs.
"""

class BaseUser:
    """Classe de base pour les utilisateurs."""
    
    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.username = kwargs.get('username')
        self.email = kwargs.get('email')
        self.disabled = kwargs.get('disabled', False)
        self.first_name = kwargs.get('first_name')
        self.last_name = kwargs.get('last_name')
        self.created_at = kwargs.get('created_at')
        self.updated_at = kwargs.get('updated_at')
        self.hashed_password = kwargs.get('hashed_password')
        
    @property
    def is_authenticated(self):
        return not self.disabled
    
    def get_id(self):
        return str(self.id) if self.id else None
