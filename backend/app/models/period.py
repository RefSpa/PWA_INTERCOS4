from sqlalchemy import Column, String, DateTime, Enum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from ..core.database import Base

class PeriodStatus(str, enum.Enum):
    """Period status according to INTERCOS workflow"""
    OPEN = "open"
    CLOSING = "closing"
    CLOSED = "closed"
    FROZEN = "frozen"

class Period(Base):
    """Accounting period model"""
    __tablename__ = "periods"
    
    # Period ID format: YYYY-MM (e.g., "2025-08")
    period_id = Column(String(7), primary_key=True)
    
    # Cut-off management
    cutoff_date = Column(DateTime, nullable=False)
    status = Column(Enum(PeriodStatus), nullable=False, default=PeriodStatus.OPEN)
    
    # Audit trail
    opened_by = Column(String(50), nullable=True)
    closed_by = Column(String(50), nullable=True)
    opened_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)
    
    # Control flags
    allow_late_submissions = Column(Boolean, default=False)
    
    # Relationships
    declarations = relationship("Declaration", back_populates="period")
    
    @property
    def is_open(self) -> bool:
        return self.status == PeriodStatus.OPEN
    
    @property
    def is_closed(self) -> bool:
        return self.status in [PeriodStatus.CLOSED, PeriodStatus.FROZEN]
    
    @property
    def is_frozen(self) -> bool:
        return self.status == PeriodStatus.FROZEN
    
    def __repr__(self):
        return f"<Period {self.period_id} ({self.status})>"