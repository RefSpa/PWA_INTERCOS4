from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from ..core.database import Base

class Entity(Base):
    """Entity model - represents group companies"""
    __tablename__ = "entities"
    
    code = Column(String(10), primary_key=True)  # ENT_001, ENT_002, etc.
    name = Column(String(100), nullable=False)
    legal_name = Column(String(200), nullable=True)
    
    # Location and currency
    country_code = Column(String(2), nullable=False, default="MA")
    currency = Column(String(3), nullable=False, default="MAD")
    
    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    declarations = relationship("Declaration", back_populates="entity")
    
    def __repr__(self):
        return f"<Entity {self.code}: {self.name}>"