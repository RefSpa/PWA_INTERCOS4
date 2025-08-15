from fastapi import FastAPI, APIRouter, HTTPException, status, UploadFile, File, Form, Query, Depends
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from dotenv import load_dotenv
import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, date
import pandas as pd
import io
import json

# Import our modules
from database import get_db, create_tables, engine
from models import Entity, Period, Declaration, Operation, AuditLog, User, DeclarationStatus, PeriodStatus
from schemas import (
    UserLogin, Token, UserResponse, EntityResponse, PeriodResponse, 
    DeclarationResponse, OperationResponse, OperationCreate, OperationUpdate,
    ImportResult, DashboardStats, ReconciliationRequest, ReconciliationResult,
    AuditLogResponse, SubmissionRequest, ValidationRequest
)

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Create tables on startup
try:
    create_tables()
    print("✅ Database tables created successfully")
except Exception as e:
    print(f"❌ Error creating tables: {e}")

# Create the main app
app = FastAPI(
    title="INTERCOS API",
    description="API de réconciliation intragroupe - Backend FastAPI avec SQL Server",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Router with /api prefix
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Helper functions
def log_audit(db: Session, user_id: str, action: str, description: str, entity_code: str = None, metadata: Dict = None):
    """Log audit trail"""
    audit_log = AuditLog(
        user_id=user_id,
        action=action,
        entity_code=entity_code,
        description=description,
        metadata=json.dumps(metadata or {})
    )
    db.add(audit_log)
    db.commit()

def validate_operation_row(row_data: Dict) -> List[str]:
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
        if isinstance(row_data.get('date'), str):
            datetime.fromisoformat(row_data.get('date', '').replace('Z', '+00:00'))
    except (ValueError, TypeError):
        errors.append("Format de date invalide")
    
    return errors

def seed_data(db: Session):
    """Seed database with initial data"""
    try:
        # Check if entities exist
        if db.query(Entity).count() == 0:
            entities = [
                Entity(code="ENT_001", name="Filiale Maroc", currency="MAD"),
                Entity(code="ENT_002", name="Filiale France", currency="EUR"),
                Entity(code="ENT_003", name="Filiale Espagne", currency="EUR"),
                Entity(code="ENT_004", name="Filiale Tunisie", currency="TND"),
                Entity(code="ENT_005", name="Siège Social", currency="MAD")
            ]
            db.add_all(entities)
        
        # Check if periods exist
        if db.query(Period).count() == 0:
            periods = [
                Period(period_id="2024-01", status=PeriodStatus.CLOSED, opened_by="system"),
                Period(period_id="2024-02", status=PeriodStatus.CLOSED, opened_by="system"),
                Period(period_id="2024-12", status=PeriodStatus.OPEN, opened_by="system"),
                Period(period_id="2025-01", status=PeriodStatus.OPEN, opened_by="system")
            ]
            db.add_all(periods)
        
        # Check if users exist
        if db.query(User).count() == 0:
            admin_user = User(
                username="admin",
                email="admin@intercos.com",
                hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # secret
                entity_code="ENT_001",
                role="admin"
            )
            db.add(admin_user)
        
        db.commit()
        print("✅ Database seeded with initial data")
    except Exception as e:
        print(f"❌ Error seeding database: {e}")
        db.rollback()

# Seed data on startup
try:
    db = next(get_db())
    seed_data(db)
except Exception as e:
    print(f"❌ Error during seeding: {e}")

# Routes
@api_router.get("/")
async def root():
    return {"message": "INTERCOS API v1.1.0 - Ready with SQL Server"}

@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        db = next(get_db())
        # Test database connection
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "service": "INTERCOS API",
            "version": "1.1.0",
            "database": "connected",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)}")

# Authentication endpoints
@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login endpoint - returns JWT token"""
    try:
        # For demo, accept admin/password
        if credentials.username == "admin" and credentials.password == "password":
            user = db.query(User).filter(User.username == "admin").first()
            
            if not user:
                # Create default admin user if not exists
                user = User(
                    username="admin",
                    email="admin@intercos.com",
                    hashed_password="hashed_password",
                    entity_code=credentials.entity or "ENT_001",
                    role="admin"
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            
            user_data = UserResponse(
                id=str(user.id),
                username=user.username,
                email=user.email,
                entity_code=user.entity_code,
                role=user.role
            )
            
            # Log login
            log_audit(db, str(user.id), "LOGIN", f"User {credentials.username} logged in", user.entity_code)
            
            return Token(
                access_token=f"fake-jwt-token-{uuid.uuid4()}",
                token_type="bearer", 
                expires_in=86400,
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
async def get_dashboard_stats(
    entity: Optional[str] = None, 
    period: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get dashboard statistics"""
    try:
        # Build query filters
        query = db.query(Operation).join(Declaration)
        
        if entity:
            query = query.filter(Declaration.entity_code == entity)
        if period:
            query = query.filter(Declaration.period_id == period)
        
        operations = query.all()
        
        # Calculate statistics
        total_operations = len(operations)
        reconciled_operations = len([op for op in operations if op.is_reconciled])
        
        reconciliation_rate = 0
        if total_operations > 0:
            reconciliation_rate = int((reconciled_operations / total_operations) * 100)
        
        # Calculate pending discrepancies
        pending_discrepancies = len([
            op for op in operations 
            if not op.is_reconciled
        ])
        
        # Calculate total amount
        total_amount = sum(float(op.amount_mad or 0) for op in operations)
        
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
async def get_entity_summaries(
    period: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get entity summaries for dashboard"""
    try:
        # Get all active entities
        entities = db.query(Entity).filter(Entity.active == True).all()
        summaries = []
        
        for i, entity_a in enumerate(entities):
            for entity_b in entities[i+1:]:
                # Get operations between these entities
                ops_query_a = db.query(Operation).join(Declaration).filter(
                    Declaration.entity_code == entity_a.code,
                    Operation.counterpart_code == entity_b.code
                )
                if period:
                    ops_query_a = ops_query_a.filter(Declaration.period_id == period)
                
                ops_query_b = db.query(Operation).join(Declaration).filter(
                    Declaration.entity_code == entity_b.code,
                    Operation.counterpart_code == entity_a.code
                )
                if period:
                    ops_query_b = ops_query_b.filter(Declaration.period_id == period)
                
                ops_a = ops_query_a.all()
                ops_b = ops_query_b.all()
                
                if ops_a or ops_b:
                    # Calculate discrepancy
                    amount_a = sum(float(op.amount_mad or 0) for op in ops_a)
                    amount_b = sum(float(op.amount_mad or 0) for op in ops_b)
                    discrepancy = amount_a + amount_b
                    
                    # Calculate reconciliation rate
                    total_ops = len(ops_a) + len(ops_b)
                    reconciled_ops = len([op for op in ops_a + ops_b if op.is_reconciled])
                    reconciliation_rate = int((reconciled_ops / total_ops) * 100) if total_ops > 0 else 0
                    
                    # Determine status
                    if abs(discrepancy) < 0.01:
                        status = "reconcilie"
                    elif reconciliation_rate > 70:
                        status = "en-cours"
                    elif reconciliation_rate > 30:
                        status = "ouvert"
                    else:
                        status = "bloque"
                    
                    summaries.append({
                        "entityA": entity_a.code,
                        "entityB": entity_b.code,
                        "discrepancy": discrepancy,
                        "status": status,
                        "lastUpdate": datetime.utcnow().isoformat(),
                        "reconciliationRate": reconciliation_rate
                    })
        
        return summaries
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.get("/dashboard/alerts")
async def get_alerts(
    entity: Optional[str] = None,
    db: Session = Depends(get_db)
):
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
        
        # Check for high-value operations
        high_value_count = db.query(Operation).filter(
            Operation.amount_mad > 50000
        ).count()
        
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

# Operations/Rows endpoints  
@api_router.get("/rows")
async def get_rows(
    periode: Optional[str] = None,
    entite: Optional[str] = None, 
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get rows/operations with filters"""
    try:
        # Build query
        query = db.query(Operation).join(Declaration)
        
        if periode:
            query = query.filter(Declaration.period_id == periode)
        if entite:
            query = query.filter(Declaration.entity_code == entite)
        if status:
            query = query.filter(Declaration.status == status)
        
        operations = query.all()
        
        # Format data for frontend
        data = []
        for op in operations:
            data.append({
                "id": str(op.id),
                "entite": op.declaration.entity_code,
                "contrepartie": op.counterpart_code,
                "periode": op.declaration.period_id,
                "reference": op.reference,
                "nature": op.flow_nature,
                "compteLocal": op.local_account,
                "compteGroupe": op.group_account,
                "date": op.document_date.isoformat() if op.document_date else None,
                "devise": op.currency,
                "taux": float(op.exchange_rate) if op.exchange_rate else 1.0,
                "montantLocal": float(op.amount_local) if op.amount_local else 0.0,
                "montantMAD": float(op.amount_mad) if op.amount_mad else 0.0,
                "commentaire": op.comment or "",
                "status": op.declaration.status,
                "submittedAt": op.declaration.submitted_at.isoformat() if op.declaration.submitted_at else None,
                "validatedAt": None,  # Would come from validation timestamp
                "validationErrors": []  # Would come from validation logic
            })
        
        return {
            "data": data,
            "meta": {
                "total": len(data),
                "page": 1,
                "limit": 50
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

# Include the API router
app.include_router(api_router)

# CORS middleware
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app", 
        host="0.0.0.0", 
        port=8001, 
        reload=True,
        log_level="info"
    )