from sqlalchemy import Column, String, DateTime, Integer, Boolean, ForeignKey, Text, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from ..core.database import Base

class DeclarationStatus(str, enum.Enum):
    """Declaration status according to INTERCOS workflow"""
    DRAFT = "brouillon"
    SUBMITTED = "soumise"
    RECONCILING = "reconciliation"
    READY = "prete"
    FINAL = "definitif"
    FROZEN = "gel"

class Declaration(Base):
    """Declaration model - represents entity submissions"""
    __tablename__ = "declarations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Entity and period
    entity_code = Column(String(10), ForeignKey("entities.code"), nullable=False)
    period_id = Column(String(7), ForeignKey("periods.period_id"), nullable=False)
    
    # Status and workflow
    status = Column(Enum(DeclarationStatus), nullable=False, default=DeclarationStatus.DRAFT)
    version = Column(Integer, default=1)
    
    # Timestamps and user tracking
    created_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)
    validated_at = Column(DateTime, nullable=True)
    
    submitted_by = Column(String(50), nullable=True)
    validated_by = Column(String(50), nullable=True)
    
    # Control fields
    total_lines = Column(Integer, default=0)
    total_amount_mad = Column(Integer, default=0)  # Store in centimes
    
    # Comments and notes
    comments = Column(Text, nullable=True)
    
    # Relationships
    entity = relationship("Entity", back_populates="declarations")
    period = relationship("Period", back_populates="declarations") 
    operations = relationship("Operation", back_populates="declaration", cascade="all, delete-orphan")
    
    # State machine methods
    def can_submit(self) -> bool:
        """Check if declaration can be submitted"""
        return self.status == DeclarationStatus.DRAFT and self.total_lines > 0
    
    def can_validate(self) -> bool:
        """Check if declaration can be validated"""
        return self.status == DeclarationStatus.SUBMITTED
    
    def submit(self, user_id: str):
        """Submit declaration"""
        if not self.can_submit():
            raise ValueError(f"Cannot submit declaration in status {self.status}")
        
        self.status = DeclarationStatus.SUBMITTED
        self.submitted_at = datetime.utcnow()
        self.submitted_by = user_id
    
    def validate(self, user_id: str):
        """Validate declaration - opens cross-visibility"""
        if not self.can_validate():
            raise ValueError(f"Cannot validate declaration in status {self.status}")
        
        self.status = DeclarationStatus.RECONCILING
        self.validated_at = datetime.utcnow()
        self.validated_by = user_id
    
    def __repr__(self):
        return f"<Declaration {self.entity_code}-{self.period_id} ({self.status})>"