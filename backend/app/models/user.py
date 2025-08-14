from sqlalchemy import Column, String, Boolean, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from ..core.database import Base

class UserRole(str, enum.Enum):
    """User roles according to INTERCOS specs"""
    FILIALE = "filiale"
    SIEGE = "siege" 
    DIRECTION = "direction"

class User(Base):
    """User model with role-based access"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    
    # Role and entity access
    role = Column(Enum(UserRole), nullable=False)
    entity_code = Column(String(10), nullable=True)  # For FILIALE users
    
    # Status and timestamps
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
    
    @property
    def is_filiale(self) -> bool:
        return self.role == UserRole.FILIALE
    
    @property
    def is_siege(self) -> bool:
        return self.role == UserRole.SIEGE
    
    @property
    def is_direction(self) -> bool:
        return self.role == UserRole.DIRECTION