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
        metadata_json=json.dumps(metadata or {})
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
        # Test database connection with SQLAlchemy text
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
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

@api_router.post("/rows")
async def create_or_update_row(row_data: Dict[str, Any], db: Session = Depends(get_db)):
    """Create or update a row/operation"""
    try:
        # Validate the row data
        errors = validate_operation_row(row_data)
        
        if "id" in row_data and row_data["id"]:
            # Update existing operation
            operation = db.query(Operation).filter(Operation.id == row_data["id"]).first()
            if not operation:
                raise HTTPException(status_code=404, detail="Operation not found")
            
            # Update fields
            for key, value in row_data.items():
                if hasattr(operation, key) and key != "id":
                    setattr(operation, key, value)
            
            db.commit()
            db.refresh(operation)
        else:
            # Create new operation
            if not row_data.get("declaration_id"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="declaration_id is required for new operations"
                )
            
            operation_data = {
                "declaration_id": row_data["declaration_id"],
                "counterpart_code": row_data.get("contrepartie"),
                "reference": row_data.get("reference"),
                "flow_nature": row_data.get("nature"),
                "local_account": row_data.get("compteLocal"),
                "group_account": row_data.get("compteGroupe"),
                "document_date": datetime.fromisoformat(row_data.get("date")).date() if row_data.get("date") else None,
                "amount_local": row_data.get("montantLocal"),
                "currency": row_data.get("devise", "MAD"),
                "exchange_rate": row_data.get("taux", 1.0),
                "amount_mad": row_data.get("montantMAD", row_data.get("montantLocal")),
                "comment": row_data.get("commentaire")
            }
            
            operation = Operation(**operation_data)
            db.add(operation)
            db.commit()
            db.refresh(operation)
        
        return {
            "success": True,
            "data": {
                "id": str(operation.id),
                "validation_errors": errors
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.delete("/rows/{row_id}")
async def delete_row(row_id: str, db: Session = Depends(get_db)):
    """Delete a row/operation"""
    try:
        operation = db.query(Operation).filter(Operation.id == row_id).first()
        
        if not operation:
            raise HTTPException(status_code=404, detail="Operation not found")
        
        db.delete(operation)
        db.commit()
        
        return {"success": True}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.post("/import")
async def import_file(
    file: UploadFile = File(...),
    entity: str = Form(...),
    period: str = Form(...),
    db: Session = Depends(get_db)
):
    """Import Excel/CSV file"""
    try:
        # Check file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ['.xlsx', '.xls', '.csv']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Use .xlsx, .xls, or .csv"
            )
        
        # Read file content
        content = await file.read()
        
        # Parse file based on extension
        if file_ext == '.csv':
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
        
        # Validate required columns
        required_columns = ['contrepartie', 'reference', 'nature', 'compteLocal', 'compteGroupe', 'date', 'montantLocal']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        # Get or create declaration
        declaration = db.query(Declaration).filter(
            and_(Declaration.entity_code == entity, Declaration.period_id == period)
        ).first()
        
        if not declaration:
            declaration = Declaration(
                entity_code=entity,
                period_id=period,
                status=DeclarationStatus.DRAFT
            )
            db.add(declaration)
            db.commit()
            db.refresh(declaration)
        
        # Process rows
        operations_created = 0
        operations_with_errors = 0
        
        for index, row in df.iterrows():
            try:
                # Convert row to dict and clean data
                row_data = row.to_dict()
                
                # Create operation
                operation_data = {
                    "declaration_id": declaration.id,
                    "counterpart_code": str(row_data.get('contrepartie', '')),
                    "reference": str(row_data.get('reference', '')),
                    "flow_nature": str(row_data.get('nature', '')),
                    "local_account": str(row_data.get('compteLocal', '')),
                    "group_account": str(row_data.get('compteGroupe', '')),
                    "document_date": pd.to_datetime(row_data.get('date')).date(),
                    "currency": str(row_data.get('devise', 'MAD')),
                    "exchange_rate": float(row_data.get('taux', 1.0)),
                    "amount_local": float(row_data.get('montantLocal', 0)),
                    "amount_mad": float(row_data.get('montantMAD', row_data.get('montantLocal', 0))),
                    "comment": str(row_data.get('commentaire', ''))
                }
                
                operation = Operation(**operation_data)
                
                # Validate operation
                validation_errors = validate_operation_row(row_data)
                if validation_errors:
                    operations_with_errors += 1
                
                db.add(operation)
                operations_created += 1
                
            except Exception as row_error:
                operations_with_errors += 1
                print(f"Row {index + 1} error: {row_error}")
        
        db.commit()
        
        # Log import
        log_audit(
            db, "system", "IMPORT_FILE",
            f"Imported {operations_created} operations from {file.filename}",
            entity,
            {
                "filename": file.filename,
                "operations_created": operations_created,
                "operations_with_errors": operations_with_errors
            }
        )
        
        return {
            "success": True,
            "message": f"File imported successfully",
            "stats": {
                "total_rows": len(df),
                "operations_created": operations_created,
                "operations_with_errors": operations_with_errors
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )

# Submission and validation endpoints
@api_router.post("/submit")
async def submit_declaration(submission_data: Dict[str, Any], db: Session = Depends(get_db)):
    """Submit declaration"""
    entity = submission_data.get("entity")
    period = submission_data.get("period")
    
    if not entity or not period:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Entity and period are required"
        )
    
    try:
        declaration = db.query(Declaration).filter(
            and_(Declaration.entity_code == entity, Declaration.period_id == period)
        ).first()
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        # Check if can submit
        if declaration.can_submit():
            declaration.submit("system")
            db.commit()
            
            # Log submission
            log_audit(db, "system", "SUBMIT_DECLARATION", 
                     f"Declaration submitted for {entity} - {period}", entity)
            
            return {
                "success": True,
                "data": {
                    "entityPeriod": f"{entity}:{period}",
                    "submittedAt": declaration.submitted_at.isoformat(),
                    "validated": False,
                    "status": declaration.status
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot submit declaration in status {declaration.status}"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.post("/validate")
async def validate_declaration(validation_data: Dict[str, Any], db: Session = Depends(get_db)):
    """Validate declaration"""
    entity = validation_data.get("entity")
    period = validation_data.get("period")
    
    try:
        declaration = db.query(Declaration).filter(
            and_(Declaration.entity_code == entity, Declaration.period_id == period)
        ).first()
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        if declaration.can_validate():
            declaration.validate("system")
            db.commit()
            
            # Log validation
            log_audit(db, "system", "VALIDATE_DECLARATION",
                     f"Declaration validated for {entity} - {period}", entity)
            
            return {
                "success": True,
                "data": {
                    "entityPeriod": f"{entity}:{period}",
                    "submittedAt": declaration.submitted_at.isoformat() if declaration.submitted_at else None,
                    "validated": True,
                    "status": declaration.status
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,  
                detail=f"Cannot validate declaration in status {declaration.status}"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.get("/submissions/{entity}/{period}")
async def get_submission_status(entity: str, period: str, db: Session = Depends(get_db)):
    """Get submission status for entity/period"""
    declaration = db.query(Declaration).filter(
        and_(Declaration.entity_code == entity, Declaration.period_id == period)
    ).first()
    
    if not declaration:
        return {
            "submitted": False,
            "validated": False,
            "status": "brouillon"
        }
    
    return {
        "submitted": declaration.status != DeclarationStatus.DRAFT,
        "validated": declaration.status in [
            DeclarationStatus.RECONCILING,
            DeclarationStatus.FINAL
        ],
        "status": declaration.status
    }

# Reconciliation endpoints
@api_router.post("/reconcile") 
async def reconcile_entities(reconciliation_data: Dict[str, Any], db: Session = Depends(get_db)):
    """Reconcile two entities"""
    entity_a = reconciliation_data.get("entityA")
    entity_b = reconciliation_data.get("entityB")
    period = reconciliation_data.get("period")
    
    if not all([entity_a, entity_b, period]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="entityA, entityB, and period are required"
        )
    
    try:
        # Get operations from both entities
        ops_a = db.query(Operation).join(Declaration).filter(
            and_(
                Declaration.entity_code == entity_a,
                Operation.counterpart_code == entity_b,
                Declaration.period_id == period
            )
        ).all()
        
        ops_b = db.query(Operation).join(Declaration).filter(
            and_(
                Declaration.entity_code == entity_b,
                Operation.counterpart_code == entity_a,
                Declaration.period_id == period
            )
        ).all()
        
        # Simple matching logic
        matches = []
        unmatched_a = list(ops_a)
        unmatched_b = list(ops_b)
        
        for op_a in ops_a:
            for op_b in ops_b:
                # Match based on reference and amount (1 MAD tolerance)
                if (op_a.reference == op_b.reference and 
                    abs(float(op_a.amount_mad or 0) + float(op_b.amount_mad or 0)) < 1):
                    
                    matches.append({
                        "a": {
                            "id": str(op_a.id),
                            "reference": op_a.reference,
                            "amount_mad": float(op_a.amount_mad or 0)
                        },
                        "b": {
                            "id": str(op_b.id),
                            "reference": op_b.reference,
                            "amount_mad": float(op_b.amount_mad or 0)
                        },
                        "status": "matched",
                        "comment": "Auto-matched by reference and amount"
                    })
                    
                    if op_a in unmatched_a:
                        unmatched_a.remove(op_a)
                    if op_b in unmatched_b:
                        unmatched_b.remove(op_b)
                    break
        
        # Calculate summary
        total_a = sum(float(op.amount_mad or 0) for op in ops_a)
        total_b = sum(float(op.amount_mad or 0) for op in ops_b)
        matched_amount = sum(float(match["a"]["amount_mad"]) for match in matches)
        
        return {
            "matches": matches,
            "unmatchedA": [{"id": str(op.id), "reference": op.reference, "amount_mad": float(op.amount_mad or 0)} for op in unmatched_a],
            "unmatchedB": [{"id": str(op.id), "reference": op.reference, "amount_mad": float(op.amount_mad or 0)} for op in unmatched_b],
            "summary": {
                "totalA": total_a,
                "totalB": total_b,
                "matched": matched_amount,
                "unmatchedA": len(unmatched_a),
                "unmatchedB": len(unmatched_b)
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reconciliation failed: {str(e)}"
        )

# Audit endpoints
@api_router.get("/audit")
async def get_audit_logs(
    entity: Optional[str] = Query(None),
    period: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get audit logs with filters and pagination"""
    try:
        # Build query filter
        query = db.query(AuditLog)
        
        if entity:
            query = query.filter(AuditLog.entity_code == entity)
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if action:
            query = query.filter(AuditLog.action == action)
        
        # Get total count
        total = query.count()
        
        # Get paginated logs
        skip = (page - 1) * limit
        logs = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
        
        # Format for frontend
        data = []
        for log in logs:
            data.append({
                "id": str(log.id),
                "userId": log.user_id,
                "action": log.action,
                "timestamp": log.timestamp.isoformat(),
                "entityId": log.entity_code,
                "details": {
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "description": log.description,
                    "metadata": json.loads(log.metadata_json) if log.metadata_json else {}
                }
            })
        
        total_pages = (total + limit - 1) // limit
        
        return {
            "data": data,
            "meta": {
                "total": total,
                "page": page,
                "limit": limit,
                "totalPages": total_pages
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit logs: {str(e)}"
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