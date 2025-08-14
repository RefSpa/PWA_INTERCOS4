from fastapi import FastAPI, APIRouter, HTTPException, status, UploadFile, File, Form, Query
from fastapi.security import HTTPBearer
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
from enum import Enum
import pandas as pd
import io

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(
    title="INTERCOS API",
    description="API de réconciliation intragroupe - Backend FastAPI moderne",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Define Enums
class DeclarationStatus(str, Enum):
    DRAFT = "brouillon"
    SUBMITTED = "soumise" 
    RECONCILING = "reconciliation"
    READY = "prete"
    FINAL = "finale"

class AuditAction(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    IMPORT_FILE = "import_file"
    SUBMIT_DECLARATION = "submit_declaration"
    VALIDATE_DECLARATION = "validate_declaration"
    RECONCILE = "reconcile"
    ACCEPT_MATCH = "accept_match"
    EDIT_OPERATION = "edit_operation"

# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

class UserLogin(BaseModel):
    username: str
    password: str
    entity: Optional[str] = None
    
class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: Dict[str, Any]

class Operation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    declaration_id: str
    counterpart_code: str
    reference: str
    flow_nature: str
    local_account: str
    group_account: str
    document_date: datetime
    currency: str = "MAD"
    exchange_rate: float = 1.0
    amount_local: float
    amount_mad: float
    comment: Optional[str] = None
    is_reconciled: bool = False
    validation_errors: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Declaration(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    entity_code: str
    period_id: str
    status: DeclarationStatus = DeclarationStatus.DRAFT
    submitted_at: Optional[datetime] = None
    validated_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class AuditLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    action: AuditAction
    entity_code: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    description: str
    metadata: Dict[str, Any] = {}
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Helper functions
async def log_audit(user_id: str, action: AuditAction, description: str, entity_code: str = None, metadata: Dict = None):
    """Log audit trail"""
    audit_log = AuditLog(
        user_id=user_id,
        action=action,
        entity_code=entity_code,
        description=description,
        metadata=metadata or {}
    )
    await db.audit_logs.insert_one(audit_log.dict())

async def validate_operation_row(row_data: Dict) -> List[str]:
    """Validate operation data and return list of errors"""
    errors = []
    
    # Check required fields
    required_fields = ['contrepartie', 'reference', 'nature', 'compteLocal', 'compteGroupe', 'date', 'montantLocal']
    for field in required_fields:
        if not row_data.get(field):
            errors.append(f"Champ requis manquant: {field}")
    
    # Validate amounts
    try:
        amount_local = float(row_data.get('montantLocal', 0))
        if amount_local == 0:
            errors.append("Le montant local ne peut pas être zéro")
    except (ValueError, TypeError):
        errors.append("Format du montant local invalide")
    
    # Validate date
    try:
        datetime.fromisoformat(row_data.get('date', ''))
    except (ValueError, TypeError):
        errors.append("Format de date invalide")
    
    return errors

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "INTERCOS API v1.1.0 - Ready"}

@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "INTERCOS API",
        "version": "1.1.0"
    }

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
