from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from uuid import UUID
import uuid

# Auth Schemas
class UserLogin(BaseModel):
    username: str
    password: str
    entity: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    entity_code: str
    role: str
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse

# Entity Schemas
class EntityBase(BaseModel):
    code: str
    name: str
    currency: str = "MAD"
    active: bool = True

class EntityCreate(EntityBase):
    pass

class EntityResponse(EntityBase):
    class Config:
        from_attributes = True

# Period Schemas
class PeriodBase(BaseModel):
    period_id: str  # Format: YYYY-MM
    cutoff_date: Optional[datetime] = None
    status: str = "OPEN"
    opened_by: Optional[str] = None
    closed_by: Optional[str] = None

class PeriodCreate(PeriodBase):
    pass

class PeriodResponse(PeriodBase):
    class Config:
        from_attributes = True

# Declaration Schemas
class DeclarationBase(BaseModel):
    entity_code: str
    period_id: str
    status: str = "DRAFT"
    version: int = 1

class DeclarationCreate(DeclarationBase):
    pass

class DeclarationResponse(DeclarationBase):
    id: UUID
    submitted_at: Optional[datetime] = None
    submitted_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Operation Schemas
class OperationBase(BaseModel):
    counterpart_code: str
    reference: str
    flow_nature: str
    local_account: str
    group_account: str
    document_date: date
    amount_local: float
    currency: str = "MAD"
    exchange_rate: float = 1.0
    amount_mad: float
    comment: Optional[str] = None

class OperationCreate(OperationBase):
    declaration_id: UUID

class OperationUpdate(OperationBase):
    id: UUID

class OperationResponse(OperationBase):
    id: UUID
    declaration_id: UUID
    is_reconciled: bool = False
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Import Schemas
class ImportResult(BaseModel):
    success: bool
    message: str
    stats: Dict[str, Any]
    operations_created: Optional[int] = 0
    operations_with_errors: Optional[int] = 0

# Dashboard Schemas
class DashboardStats(BaseModel):
    reconciliationRate: str
    pendingDiscrepancies: int
    averageAge: str
    unlocks: int
    totalAmount: float
    totalRows: int

class EntitySummary(BaseModel):
    entityA: str
    entityB: str
    discrepancy: float
    status: str
    lastUpdate: str
    reconciliationRate: int

class AlertItem(BaseModel):
    id: str
    type: str
    title: str
    message: str
    timestamp: str
    entity: Optional[str] = None

# Reconciliation Schemas
class ReconciliationRequest(BaseModel):
    entityA: str
    entityB: str
    period: str

class ReconciliationMatch(BaseModel):
    operation_a: OperationResponse
    operation_b: OperationResponse
    status: str
    comment: Optional[str] = None

class ReconciliationSummary(BaseModel):
    totalA: float
    totalB: float
    matched: float
    unmatchedA: int
    unmatchedB: int

class ReconciliationResult(BaseModel):
    matches: List[ReconciliationMatch]
    unmatchedA: List[OperationResponse]
    unmatchedB: List[OperationResponse]
    summary: ReconciliationSummary

# Audit Schemas
class AuditLogResponse(BaseModel):
    id: str
    userId: str
    action: str
    timestamp: str
    entityId: Optional[str] = None
    details: Dict[str, Any]

class PaginatedResponse(BaseModel):
    data: List[Any]
    meta: Dict[str, Any]

# Submission Schemas
class SubmissionRequest(BaseModel):
    entity: str
    period: str

class ValidationRequest(BaseModel):
    entity: str
    period: str

class SubmissionStatus(BaseModel):
    submitted: bool
    validated: bool
    status: str