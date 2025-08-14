from sqlalchemy import Column, String, DateTime, Text, Enum, JSON
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
import enum

from ..core.database import Base

class AuditAction(str, enum.Enum):
    """Audit actions according to INTERCOS specs"""
    # Declaration actions
    CREATE_DECLARATION = "create_declaration"
    SUBMIT_DECLARATION = "submit_declaration" 
    VALIDATE_DECLARATION = "validate_declaration"
    
    # Operation actions
    CREATE_OPERATION = "create_operation"
    UPDATE_OPERATION = "update_operation"
    DELETE_OPERATION = "delete_operation"
    IMPORT_OPERATIONS = "import_operations"
    
    # Reconciliation actions
    START_RECONCILIATION = "start_reconciliation"
    ACCEPT_MATCH = "accept_match"
    REJECT_MATCH = "reject_match"
    JUSTIFY_GAP = "justify_gap"
    
    # Period actions
    OPEN_PERIOD = "open_period"
    CLOSE_PERIOD = "close_period"
    FREEZE_PERIOD = "freeze_period"
    UNLOCK_PERIOD = "unlock_period"
    
    # User actions
    LOGIN = "login"
    LOGOUT = "logout"
    
    # Admin actions
    CREATE_USER = "create_user"
    UPDATE_USER = "update_user"

class AuditLog(Base):
    """Audit log model for complete traceability"""
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Who, What, When
    user_id = Column(String(50), nullable=False, index=True)
    action = Column(Enum(AuditAction), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Context
    entity_code = Column(String(10), nullable=True, index=True)
    period_id = Column(String(7), nullable=True, index=True)
    
    # Details
    resource_type = Column(String(50), nullable=True)  # declaration, operation, etc.
    resource_id = Column(String(50), nullable=True)
    
    # Data
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    metadata = Column(JSON, nullable=True)
    
    # IP and User Agent for security
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Business description
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<AuditLog {self.action} by {self.user_id} at {self.timestamp}>"
    
    @classmethod
    def create_log(cls, user_id: str, action: AuditAction, **kwargs):
        """Factory method to create audit log entries"""
        return cls(
            user_id=user_id,
            action=action,
            entity_code=kwargs.get('entity_code'),
            period_id=kwargs.get('period_id'),
            resource_type=kwargs.get('resource_type'),
            resource_id=kwargs.get('resource_id'),
            old_values=kwargs.get('old_values'),
            new_values=kwargs.get('new_values'),
            metadata=kwargs.get('metadata'),
            ip_address=kwargs.get('ip_address'),
            user_agent=kwargs.get('user_agent'),
            description=kwargs.get('description')
        )