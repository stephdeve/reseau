from datetime import datetime
from sqlalchemy import Column, DateTime, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.mysql import VARCHAR

Base = declarative_base()

UUID_LEN = 50


def UUIDColumn(foreign_key=None, **kwargs):
    args = []
    if foreign_key:
        args.append(ForeignKey(foreign_key, ondelete="CASCADE"))
    return Column(VARCHAR(UUID_LEN, collation="utf8mb4_unicode_ci"), *args, **kwargs)



class BaseModel:
    """Classe de base pour tous les modèles, avec timestamps."""
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        """Convertit le modèle en dictionnaire."""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
