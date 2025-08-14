from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime

class DashboardStats(BaseModel):
    """Dashboard statistics according to INTERCOS specs"""
    # Core KPIs
    reconciliation_rate: str  # Percentage as string (e.g., "78%")
    pending_discrepancies: int
    average_age: str  # Age in days (e.g., "24 j")
    unlocks: int
    
    # Financial metrics
    total_amount: float
    total_rows: int
    
    # Period context
    period_id: str
    entity_code: Optional[str] = None

class EntitySummary(BaseModel):
    """Entity summary for dashboard"""
    entity_a: str
    entity_b: str
    discrepancy: float
    status: str  # en-cours, reconcilie, ouvert, bloque
    last_update: datetime
    reconciliation_rate: int  # 0-100

class AlertItem(BaseModel):
    """Alert item for dashboard"""
    id: str
    type: str  # error, warning, info, success
    title: str
    message: str
    timestamp: datetime
    entity: Optional[str] = None

class ReconciliationSummary(BaseModel):
    """Reconciliation summary between two entities"""
    entity_a: str
    entity_b: str
    period_id: str
    
    # Match statistics
    total_a: int
    total_b: int
    matched: int
    unmatched_a: int
    unmatched_b: int
    
    # Financial summaries
    amount_a: float
    amount_b: float
    discrepancy: float
    
    # Status
    status: str
    last_reconciliation: Optional[datetime] = None

class ReconciliationMatch(BaseModel):
    """Individual reconciliation match"""
    operation_a: dict
    operation_b: dict
    status: str  # pending, accepted, rejected
    confidence: float  # 0-1 matching confidence
    discrepancy: float
    comment: Optional[str] = None

class ReconciliationResult(BaseModel):
    """Full reconciliation result"""
    summary: ReconciliationSummary
    matches: List[ReconciliationMatch]
    unmatched_a: List[dict]
    unmatched_b: List[dict]
    
class AuditLogResponse(BaseModel):
    """Audit log response"""
    id: str
    user_id: str
    action: str
    timestamp: datetime
    entity_code: Optional[str] = None
    period_id: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict] = None
    
    class Config:
        from_attributes = True

class PaginatedResponse(BaseModel):
    """Paginated response wrapper"""
    data: List[dict]
    total: int
    page: int
    per_page: int
    pages: int
    has_next: bool
    has_prev: bool