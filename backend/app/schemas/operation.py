from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import date
from decimal import Decimal

class OperationBase(BaseModel):
    """Base operation schema"""
    counterpart_code: str
    reference: str
    flow_nature: str
    local_account: str
    group_account: Optional[str] = None
    document_date: date
    amount_local: float
    currency: str = "MAD"
    exchange_rate: float = 1.0
    comment: Optional[str] = None

class OperationCreate(OperationBase):
    """Operation creation schema"""
    declaration_id: str

class OperationUpdate(BaseModel):
    """Operation update schema"""
    counterpart_code: Optional[str] = None
    reference: Optional[str] = None
    flow_nature: Optional[str] = None
    local_account: Optional[str] = None
    group_account: Optional[str] = None
    document_date: Optional[date] = None
    amount_local: Optional[float] = None
    currency: Optional[str] = None
    exchange_rate: Optional[float] = None
    comment: Optional[str] = None

class OperationResponse(OperationBase):
    """Operation response schema"""
    id: str
    declaration_id: str
    amount_mad: float
    is_reconciled: bool = False
    reconciled_with: Optional[str] = None
    
    @validator('amount_local', 'amount_mad', pre=True)
    def convert_amounts(cls, v):
        """Convert from centimes to decimal"""
        if isinstance(v, int):
            return v / 100.0
        return v
    
    @validator('exchange_rate', pre=True)
    def convert_exchange_rate(cls, v):
        """Convert from stored format to decimal"""
        if isinstance(v, int):
            return v / 10000.0
        return v
    
    class Config:
        from_attributes = True

class OperationImport(BaseModel):
    """Schema for Excel/CSV import"""
    entite: str
    contrepartie: str
    periode: str
    reference: str
    nature: str
    compte_local: str
    compte_groupe: Optional[str] = None
    date: str  # Will be parsed to date
    devise: str
    taux: float
    montant_local: float
    montant_mad: Optional[float] = None
    commentaire: Optional[str] = None

class ImportResult(BaseModel):
    """Import operation result"""
    success: bool
    total_rows: int
    imported: int
    errors: List[dict]
    warnings: List[dict]
    data: List[OperationResponse]

class ImportError(BaseModel):
    """Import error details"""
    line: int
    field: str
    value: str
    message: str

class BulkOperationResult(BaseModel):
    """Bulk operation result"""
    success: bool
    processed: int
    errors: List[str]
    created_ids: List[str]