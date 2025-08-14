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
def serialize_mongo_doc(doc):
    """Convert MongoDB document to JSON serializable format"""
    if doc is None:
        return None
    if isinstance(doc, list):
        return [serialize_mongo_doc(item) for item in doc]
    if isinstance(doc, dict):
        result = {}
        for key, value in doc.items():
            if key == '_id':
                continue  # Skip MongoDB _id field
            result[key] = serialize_mongo_doc(value)
        return result
    if isinstance(doc, datetime):
        return doc.isoformat()
    if hasattr(doc, '__dict__'):
        return serialize_mongo_doc(doc.__dict__)
    return doc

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
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}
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

# Operations/Rows endpoints  
@api_router.get("/rows")
async def get_rows(
    periode: Optional[str] = None,
    entite: Optional[str] = None, 
    status: Optional[str] = None
):
    """Get rows/operations with filters"""
    try:
        # Build query for declarations
        decl_filter = {}
        if periode:
            decl_filter["period_id"] = periode
        if entite:
            decl_filter["entity_code"] = entite
        if status:
            decl_filter["status"] = status
        
        # Get operations with declaration info
        data = []
        async for declaration in db.declarations.find(decl_filter):
            async for operation in db.operations.find({"declaration_id": declaration["id"]}):
                data.append({
                    "id": operation["id"],
                    "entite": declaration["entity_code"],
                    "contrepartie": operation["counterpart_code"],
                    "periode": declaration["period_id"],
                    "reference": operation["reference"],
                    "nature": operation["flow_nature"],
                    "compteLocal": operation["local_account"],
                    "compteGroupe": operation["group_account"],
                    "date": operation["document_date"],
                    "devise": operation.get("currency", "MAD"),
                    "taux": operation.get("exchange_rate", 1.0),
                    "montantLocal": operation["amount_local"],
                    "montantMAD": operation["amount_mad"],
                    "commentaire": operation.get("comment", ""),
                    "status": declaration["status"],
                    "submittedAt": declaration.get("submitted_at"),
                    "validatedAt": declaration.get("validated_at"),
                    "validationErrors": operation.get("validation_errors", [])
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
async def create_or_update_row(row_data: Dict[str, Any]):
    """Create or update a row/operation"""
    try:
        # Validate the row data
        errors = await validate_operation_row(row_data)
        
        # Update validation errors in the row
        row_data["validation_errors"] = errors
        row_data["updated_at"] = datetime.utcnow()
        
        if "id" in row_data and row_data["id"]:
            # Update existing operation
            result = await db.operations.update_one(
                {"id": row_data["id"]},
                {"$set": row_data}
            )
            success = result.modified_count > 0
        else:
            # Create new operation (need declaration_id)
            if not row_data.get("declaration_id"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="declaration_id is required for new operations"
                )
            
            row_data["id"] = str(uuid.uuid4())
            row_data["created_at"] = datetime.utcnow()
            result = await db.operations.insert_one(row_data)
            success = result.inserted_id is not None
        
        return {
            "success": success,
            "data": serialize_mongo_doc(row_data)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.delete("/rows/{row_id}")
async def delete_row(row_id: str):
    """Delete a row/operation"""
    try:
        result = await db.operations.delete_one({"id": row_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Operation not found")
        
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
    period: str = Form(...)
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
        
        # Validate required columns (adapt based on your Excel structure)
        required_columns = ['contrepartie', 'reference', 'nature', 'compteLocal', 'compteGroupe', 'date', 'montantLocal']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        # Get or create declaration
        declaration = await db.declarations.find_one({
            "entity_code": entity,
            "period_id": period
        })
        
        if not declaration:
            declaration = Declaration(
                entity_code=entity,
                period_id=period,
                status=DeclarationStatus.DRAFT
            ).dict()
            result = await db.declarations.insert_one(declaration)
            declaration["_id"] = result.inserted_id
        
        # Process rows
        operations_created = 0
        operations_with_errors = 0
        
        for index, row in df.iterrows():
            try:
                # Convert row to dict and clean data
                row_data = row.to_dict()
                
                # Create operation
                operation = Operation(
                    declaration_id=declaration["id"],
                    counterpart_code=str(row_data.get('contrepartie', '')),
                    reference=str(row_data.get('reference', '')),
                    flow_nature=str(row_data.get('nature', '')),
                    local_account=str(row_data.get('compteLocal', '')),
                    group_account=str(row_data.get('compteGroupe', '')),
                    document_date=pd.to_datetime(row_data.get('date')),
                    currency=str(row_data.get('devise', 'MAD')),
                    exchange_rate=float(row_data.get('taux', 1.0)),
                    amount_local=float(row_data.get('montantLocal', 0)),
                    amount_mad=float(row_data.get('montantMAD', row_data.get('montantLocal', 0))),
                    comment=str(row_data.get('commentaire', ''))
                ).dict()
                
                # Validate operation
                operation["validation_errors"] = await validate_operation_row(row_data)
                if operation["validation_errors"]:
                    operations_with_errors += 1
                
                # Insert operation
                await db.operations.insert_one(operation)
                operations_created += 1
                
            except Exception as row_error:
                operations_with_errors += 1
                # Create operation with error
                error_operation = {
                    "id": str(uuid.uuid4()),
                    "declaration_id": declaration["id"],
                    "validation_errors": [f"Row {index + 1}: {str(row_error)}"],
                    "raw_data": row_data,
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
                await db.operations.insert_one(error_operation)
        
        # Log import
        await log_audit(
            user_id="system",
            action=AuditAction.IMPORT_FILE,
            description=f"Imported {operations_created} operations from {file.filename}",
            entity_code=entity,
            metadata={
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
async def submit_declaration(submission_data: Dict[str, Any]):
    """Submit declaration"""
    entity = submission_data.get("entity")
    period = submission_data.get("period")
    
    if not entity or not period:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Entity and period are required"
        )
    
    try:
        declaration = await db.declarations.find_one({
            "entity_code": entity,
            "period_id": period
        })
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        # Check if can submit (no errors in operations)
        operations_with_errors = await db.operations.count_documents({
            "declaration_id": declaration["id"],
            "validation_errors": {"$ne": []}
        })
        
        if operations_with_errors > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot submit declaration with {operations_with_errors} operations containing errors"
            )
        
        # Update declaration status
        submitted_at = datetime.utcnow()
        await db.declarations.update_one(
            {"id": declaration["id"]},
            {
                "$set": {
                    "status": DeclarationStatus.SUBMITTED,
                    "submitted_at": submitted_at,
                    "updated_at": submitted_at
                }
            }
        )
        
        # Log submission
        await log_audit(
            user_id="system",
            action=AuditAction.SUBMIT_DECLARATION,
            description=f"Declaration submitted for {entity} - {period}",
            entity_code=entity
        )
        
        return {
            "success": True,
            "data": {
                "entityPeriod": f"{entity}:{period}",
                "submittedAt": submitted_at.isoformat(),
                "validated": False,
                "status": DeclarationStatus.SUBMITTED
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.post("/validate")
async def validate_declaration(validation_data: Dict[str, Any]):
    """Validate declaration"""
    entity = validation_data.get("entity")
    period = validation_data.get("period")
    
    try:
        declaration = await db.declarations.find_one({
            "entity_code": entity,
            "period_id": period
        })
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        if declaration["status"] != DeclarationStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot validate declaration in status {declaration['status']}"
            )
        
        # Update declaration status
        validated_at = datetime.utcnow()
        await db.declarations.update_one(
            {"id": declaration["id"]},
            {
                "$set": {
                    "status": DeclarationStatus.READY,
                    "validated_at": validated_at,
                    "updated_at": validated_at
                }
            }
        )
        
        # Log validation
        await log_audit(
            user_id="system",
            action=AuditAction.VALIDATE_DECLARATION,
            description=f"Declaration validated for {entity} - {period}",
            entity_code=entity
        )
        
        return {
            "success": True,
            "data": {
                "entityPeriod": f"{entity}:{period}",
                "submittedAt": declaration.get("submitted_at"),
                "validated": True,
                "status": DeclarationStatus.READY
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@api_router.get("/submissions/{entity}/{period}")
async def get_submission_status(entity: str, period: str):
    """Get submission status for entity/period"""
    declaration = await db.declarations.find_one({
        "entity_code": entity,
        "period_id": period
    })
    
    if not declaration:
        return {
            "submitted": False,
            "validated": False,
            "status": "brouillon"
        }
    
    return {
        "submitted": declaration["status"] != DeclarationStatus.DRAFT,
        "validated": declaration["status"] in [
            DeclarationStatus.RECONCILING,
            DeclarationStatus.READY,
            DeclarationStatus.FINAL
        ],
        "status": declaration["status"]
    }

# Reconciliation endpoints
@api_router.post("/reconcile") 
async def reconcile_entities(reconciliation_data: Dict[str, Any]):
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
        ops_a = []
        decl_a = await db.declarations.find_one({"entity_code": entity_a, "period_id": period})
        if decl_a:
            async for op in db.operations.find({"declaration_id": decl_a["id"], "counterpart_code": entity_b}):
                ops_a.append(op)
        
        ops_b = []
        decl_b = await db.declarations.find_one({"entity_code": entity_b, "period_id": period})
        if decl_b:
            async for op in db.operations.find({"declaration_id": decl_b["id"], "counterpart_code": entity_a}):
                ops_b.append(op)
        
        # Simple matching logic (can be enhanced)
        matches = []
        unmatched_a = ops_a.copy()
        unmatched_b = ops_b.copy()
        
        for op_a in ops_a:
            for op_b in ops_b:
                # Match based on reference and amount
                if (op_a["reference"] == op_b["reference"] and 
                    abs(op_a["amount_mad"] + op_b["amount_mad"]) < 1):  # 1 MAD tolerance
                    matches.append({
                        "a": op_a,
                        "b": op_b,
                        "status": "matched",
                        "comment": "Auto-matched by reference and amount"
                    })
                    if op_a in unmatched_a:
                        unmatched_a.remove(op_a)
                    if op_b in unmatched_b:
                        unmatched_b.remove(op_b)
                    break
        
        # Calculate summary
        total_a = sum(op["amount_mad"] for op in ops_a)
        total_b = sum(op["amount_mad"] for op in ops_b)
        matched_amount = sum(match["a"]["amount_mad"] for match in matches)
        
        return {
            "matches": serialize_mongo_doc(matches),
            "unmatchedA": serialize_mongo_doc(unmatched_a),
            "unmatchedB": serialize_mongo_doc(unmatched_b),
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
    limit: int = Query(20, ge=1, le=100)
):
    """Get audit logs with filters and pagination"""
    try:
        # Build query filter
        query_filter = {}
        if entity:
            query_filter["entity_code"] = entity
        if user_id:
            query_filter["user_id"] = user_id
        if action:
            query_filter["action"] = action
        
        # Get total count
        total = await db.audit_logs.count_documents(query_filter)
        
        # Get paginated logs
        skip = (page - 1) * limit
        logs = await db.audit_logs.find(query_filter).sort("timestamp", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Format for frontend
        data = []
        for log in logs:
            data.append({
                "id": log["id"],
                "userId": log["user_id"],
                "action": log["action"],
                "timestamp": log["timestamp"].isoformat() if isinstance(log["timestamp"], datetime) else log["timestamp"],
                "entityId": log.get("entity_code"),
                "details": {
                    "resource_type": log.get("resource_type"),
                    "resource_id": log.get("resource_id"),
                    "description": log["description"],
                    "metadata": log.get("metadata", {})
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

# Legacy endpoints for compatibility
@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Include the API router
app.include_router(api_router)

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
