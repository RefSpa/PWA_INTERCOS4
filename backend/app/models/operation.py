from sqlalchemy import Column, String, Date, Integer, ForeignKey, Text, Index, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from ..core.database import Base

class Operation(Base):
    """Operation model - individual financial operations"""
    __tablename__ = "operations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    declaration_id = Column(UUID(as_uuid=True), ForeignKey("declarations.id"), nullable=False)
    
    # Operation details
    counterpart_code = Column(String(10), ForeignKey("entities.code"), nullable=False)
    reference = Column(String(50), nullable=False, index=True)
    flow_nature = Column(String(50), nullable=False)  # VENTE, ACHAT, etc.
    
    # Accounting details
    local_account = Column(String(20), nullable=False)
    group_account = Column(String(20), nullable=True)
    document_date = Column(Date, nullable=False)
    
    # Amounts and currency
    amount_local = Column(Integer, nullable=False)  # Store in smallest unit (cents)
    currency = Column(String(3), nullable=False, default="MAD")
    exchange_rate = Column(Integer, nullable=False, default=10000)  # Store with 4 decimals * 10000
    amount_mad = Column(Integer, nullable=False)  # Auto-calculated
    
    # Additional information
    comment = Column(Text, nullable=True)
    
    # Reconciliation status
    is_reconciled = Column(Boolean, default=False)
    reconciled_with = Column(UUID(as_uuid=True), nullable=True)  # References another operation
    
    # Relationships
    declaration = relationship("Declaration", back_populates="operations")
    counterpart = relationship("Entity", foreign_keys=[counterpart_code])
    
    # Business logic properties
    @property
    def amount_local_decimal(self) -> float:
        """Get amount in decimal format"""
        return self.amount_local / 100.0
    
    @property
    def amount_mad_decimal(self) -> float:
        """Get MAD amount in decimal format"""
        return self.amount_mad / 100.0
    
    @property
    def exchange_rate_decimal(self) -> float:
        """Get exchange rate in decimal format"""
        return self.exchange_rate / 10000.0
    
    def calculate_mad_amount(self):
        """Calculate MAD amount from local amount and exchange rate"""
        if self.currency == "MAD":
            self.amount_mad = self.amount_local
        else:
            # amount_mad = amount_local * exchange_rate
            self.amount_mad = int((self.amount_local * self.exchange_rate) / 10000)
    
    def __repr__(self):
        return f"<Operation {self.reference}: {self.amount_mad_decimal} MAD>"

# Indexes for performance
Index('idx_operations_reconciliation', 
      Operation.counterpart_code, 
      Operation.reference, 
      Operation.amount_mad)

Index('idx_operations_declaration', 
      Operation.declaration_id)

Index('idx_operations_date', 
      Operation.document_date)