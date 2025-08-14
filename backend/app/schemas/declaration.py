from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import datetime

from ..models.declaration import DeclarationStatus

class DeclarationBase(BaseModel):
    """Base declaration schema"""
    entity_code: str
    period_id: str
    comments: Optional[str] = None

class DeclarationCreate(DeclarationBase):
    """Declaration creation schema"""
    pass

class DeclarationUpdate(BaseModel):
    """Declaration update schema"""
    comments: Optional[str] = None
    status: Optional[DeclarationStatus] = None

class DeclarationResponse(DeclarationBase):
    """Declaration response schema"""
    id: str
    status: DeclarationStatus
    version: int
    total_lines: int
    total_amount_mad: float
    
    created_at: datetime
    submitted_at: Optional[datetime] = None
    validated_at: Optional[datetime] = None
    
    submitted_by: Optional[str] = None
    validated_by: Optional[str] = None
    
    @validator('total_amount_mad', pre=True)
    def convert_amount_mad(cls, v):
        """Convert from centimes to decimal"""
        if isinstance(v, int):
            return v / 100.0
        return v
    
    class Config:
        from_attributes = True

class DeclarationSummary(BaseModel):
    """Declaration summary for lists"""
    id: str
    entity_code: str
    period_id: str
    status: DeclarationStatus
    total_lines: int
    total_amount_mad: float
    submitted_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class SubmissionStatus(BaseModel):
    """Submission status response"""
    entity_code: str
    period_id: str
    submitted: bool
    validated: bool
    status: DeclarationStatus
    can_view_counterpart: bool = False

class VisibilityCrossCheck(BaseModel):
    """Cross-visibility check according to INTERCOS specs"""
    entity_a: str
    entity_b: str
    period_id: str
    both_submitted: bool
    a_validated: bool
    b_validated: bool
    cross_visibility_enabled: bool