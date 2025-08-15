from sqlalchemy import Column, String, Boolean, Integer, DateTime, Date, DECIMAL, Text, ForeignKey
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import uuid
from datetime import datetime
from enum import Enum

class PeriodStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED" 
    FROZEN = "FROZEN"

class DeclarationStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    RECONCILING = "RECONCILING"
    FINAL = "FINAL"

class Entity(Base):
    __tablename__ = "entities"
    
    code = Column(String(10), primary_key=True)
    name = Column(String(100))
    currency = Column(String(3))
    active = Column(Boolean, default=True)
    
    # Relationships
    declarations = relationship("Declaration", back_populates="entity")
    operations_as_counterpart = relationship("Operation", foreign_keys="Operation.counterpart_code", back_populates="counterpart")

class Period(Base):
    __tablename__ = "periods"
    
    period_id = Column(String(7), primary_key=True)  # 2025-07
    cutoff_date = Column(DateTime)
    status = Column(String(20), default=PeriodStatus.OPEN)
    opened_by = Column(String(50))
    closed_by = Column(String(50))
    
    # Relationships
    declarations = relationship("Declaration", back_populates="period")

class Declaration(Base):
    __tablename__ = "declarations"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_code = Column(String(10), ForeignKey("entities.code"))
    period_id = Column(String(7), ForeignKey("periods.period_id"))
    status = Column(String(20), default=DeclarationStatus.DRAFT)
    version = Column(Integer, default=1)
    submitted_at = Column(DateTime)
    submitted_by = Column(String(50))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    entity = relationship("Entity", back_populates="declarations")
    period = relationship("Period", back_populates="declarations")
    operations = relationship("Operation", back_populates="declaration", cascade="all, delete-orphan")
    
    def can_submit(self):
        """Check if declaration can be submitted"""
        return self.status == DeclarationStatus.DRAFT
    
    def submit(self, user_id: str):
        """Submit the declaration"""
        if self.can_submit():
            self.status = DeclarationStatus.SUBMITTED
            self.submitted_at = datetime.utcnow()
            self.submitted_by = user_id
    
    def can_validate(self):
        """Check if declaration can be validated"""
        return self.status == DeclarationStatus.SUBMITTED
    
    def validate(self, user_id: str):
        """Validate the declaration"""
        if self.can_validate():
            self.status = DeclarationStatus.RECONCILING

class Operation(Base):
    __tablename__ = "operations"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    declaration_id = Column(String(36), ForeignKey("declarations.id"))
    counterpart_code = Column(String(10), ForeignKey("entities.code"))
    reference = Column(String(50))
    flow_nature = Column(String(50))
    local_account = Column(String(20))
    group_account = Column(String(20))
    document_date = Column(Date)
    amount_local = Column(DECIMAL(15, 2))
    currency = Column(String(3))
    exchange_rate = Column(DECIMAL(10, 4))
    amount_mad = Column(DECIMAL(15, 2))
    comment = Column(Text)
    is_reconciled = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    declaration = relationship("Declaration", back_populates="operations")
    counterpart = relationship("Entity", foreign_keys=[counterpart_code], back_populates="operations_as_counterpart")

# Audit Log table for tracking changes
class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(50))
    action = Column(String(50))
    entity_code = Column(String(10))
    resource_type = Column(String(50))
    resource_id = Column(String(50))
    description = Column(Text)
    metadata = Column(Text)  # JSON string
    timestamp = Column(DateTime, default=func.now())

# Users table for authentication
class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255))
    entity_code = Column(String(10), ForeignKey("entities.code"))
    role = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    entity = relationship("Entity")