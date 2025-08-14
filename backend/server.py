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
# Authentication endpoints
@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    """Login endpoint - returns JWT token"""
    try:
        # In a real implementation, validate credentials against database
        # For demo, accept specific test credentials
        if credentials.username == "admin" and credentials.password == "password":
            user_data = {
                "id": "user_001",
                "username": "admin", 
                "email": "admin@intercos.com",
                "entity_code": credentials.entity or "ENT_001",
                "role": "admin"
            }
            
            # Log login
            await log_audit(
                user_id=user_data["id"],
                action=AuditAction.LOGIN,
                description=f"User {credentials.username} logged in",
                entity_code=user_data["entity_code"]
            )
            
            return Token(
                access_token=f"fake-jwt-token-{uuid.uuid4()}",
                token_type="bearer", 
                expires_in=86400,  # 24 hours
                user=user_data
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@api_router.post("/auth/logout")
async def logout():
    """Logout endpoint"""
    return {"message": "Successfully logged out"}

# Dashboard endpoints
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(entity: Optional[str] = None, period: Optional[str] = None):
    """Get dashboard statistics"""
    try:
        # Build query filters
        match_filter = {}
        if entity:
            match_filter["entity_code"] = entity
        if period:
            match_filter["period_id"] = period
        
        # Get operations from declarations and operations collections
        operations = []
        async for declaration in db.declarations.find(match_filter):
            async for operation in db.operations.find({"declaration_id": declaration["id"]}):
                operation["entity_code"] = declaration["entity_code"]
                operation["period_id"] = declaration["period_id"]
                operations.append(operation)
        
        # Calculate statistics
        total_operations = len(operations)
        reconciled_operations = len([op for op in operations if op.get("is_reconciled", False)])
        
        reconciliation_rate = 0
        if total_operations > 0:
            reconciliation_rate = int((reconciled_operations / total_operations) * 100)
        
        # Calculate pending discrepancies
        pending_discrepancies = len([
            op for op in operations 
            if not op.get("is_reconciled", False)
        ])
        
        # Calculate total amount
        total_amount = sum(abs(op.get("amount_mad", 0)) for op in operations)
        
        return {
            "reconciliationRate": f"{reconciliation_rate}%",
            "pendingDiscrepancies": pending_discrepancies,
            "averageAge": "24 j",
            "unlocks": 2,
            "totalAmount": total_amount,
            "totalRows": total_operations
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard stats: {str(e)}"
        )

@api_router.get("/dashboard/entity-summaries")
async def get_entity_summaries(period: Optional[str] = None):
    """Get entity summaries for dashboard"""
    try:
        # Get sample entity pairs (in real app, this would be from entities collection)
        entity_pairs = [
            ("ENT_001", "ENT_002"),
            ("ENT_001", "ENT_003"), 
            ("ENT_002", "ENT_003")
        ]
        
        summaries = []
        for entity_a, entity_b in entity_pairs:
            # Calculate discrepancy between entities
            amount_a = await db.operations.count_documents({
                "counterpart_code": entity_b
            })
            amount_b = await db.operations.count_documents({
                "counterpart_code": entity_a  
            })
            
            discrepancy = abs(amount_a - amount_b) * 1000  # Mock calculation
            
            # Determine status
            if discrepancy < 100:
                status = "reconcilie"
            elif discrepancy < 1000:
                status = "en-cours"
            elif discrepancy < 5000:
                status = "ouvert"
            else:
                status = "bloque"
            
            summaries.append({
                "entityA": entity_a,
                "entityB": entity_b,
                "discrepancy": discrepancy,
                "status": status,
                "lastUpdate": datetime.utcnow().isoformat(),
                "reconciliationRate": 75 if status == "en-cours" else (90 if status == "reconcilie" else 45)
            })
        
        return summaries
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.get("/dashboard/alerts")
async def get_alerts(entity: Optional[str] = None):
    """Get alerts for dashboard"""
    try:
        alerts = []
        
        # Sample alerts
        alerts.append({
            "id": str(uuid.uuid4()),
            "type": "warning",
            "title": "Approche cut-off",
            "message": "Cut-off dans 5 jours pour la période en cours",
            "timestamp": datetime.utcnow().isoformat(),
            "entity": entity or "ENT_001"
        })
        
        # Check for high-value operations (mock)
        high_value_count = await db.operations.count_documents({
            "amount_mad": {"$gt": 50000}
        })
        
        if high_value_count > 0:
            alerts.append({
                "id": str(uuid.uuid4()),
                "type": "error", 
                "title": "Écarts critiques",
                "message": f"{high_value_count} écarts dépassent le seuil critique de 50 000 MAD",
                "timestamp": datetime.utcnow().isoformat()
            })
        
        return alerts
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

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
