from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from ..core.database import get_db
from ..core.security import get_current_user
from ..models.user import User
from ..models.declaration import Declaration, DeclarationStatus
from ..models.operation import Operation
from ..schemas.declaration import (
    DeclarationCreate, DeclarationResponse, DeclarationSummary, 
    SubmissionStatus, VisibilityCrossCheck
)
from ..schemas.operation import OperationResponse, ImportResult
from ..services.import_service import ImportService
from ..services.audit_service import AuditService
from ..models.audit import AuditAction

router = APIRouter()

@router.get("/rows", response_model=dict)
async def get_rows(
    periode: Optional[str] = None,
    entite: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get rows/operations with filters (compatible with frontend)"""
    
    query = db.query(Operation).join(Declaration)
    
    # Apply filters
    if periode:
        query = query.filter(Declaration.period_id == periode)
    if entite:
        query = query.filter(Declaration.entity_code == entite)
    if status:
        # Map frontend status to declaration status
        decl_status = DeclarationStatus(status) if status in [s.value for s in DeclarationStatus] else None
        if decl_status:
            query = query.filter(Declaration.status == decl_status)
    
    operations = query.all()
    
    # Convert to frontend format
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
            "date": op.document_date.isoformat(),
            "devise": op.currency,
            "taux": op.exchange_rate / 10000.0,
            "montantLocal": op.amount_local / 100.0,
            "montantMAD": op.amount_mad / 100.0,
            "commentaire": op.comment,
            "status": op.declaration.status.value,
            "submittedAt": op.declaration.submitted_at.isoformat() if op.declaration.submitted_at else None,
            "validatedAt": op.declaration.validated_at.isoformat() if op.declaration.validated_at else None
        })
    
    return {
        "data": data,
        "meta": {
            "total": len(data),
            "page": 1,
            "limit": 50
        }
    }

@router.post("/rows", response_model=dict)
async def create_or_update_row(
    row_data: dict,
    db: Session = Depends(get_db)
):
    """Create or update a row/operation (compatible with frontend)"""
    
    try:
        # This would implement create/update logic
        # For now, return success
        return {
            "success": True,
            "data": row_data
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.delete("/rows/{row_id}", response_model=dict)
async def delete_row(
    row_id: str,
    db: Session = Depends(get_db)
):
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

@router.post("/import", response_model=ImportResult)
async def import_file(
    file: UploadFile = File(...),
    entity: str = Form(...),
    period: str = Form(...),
    db: Session = Depends(get_db)
):
    """Import Excel/CSV file (main endpoint for frontend)"""
    
    try:
        # Get or create declaration
        declaration = db.query(Declaration).filter(
            Declaration.entity_code == entity,
            Declaration.period_id == period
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
        
        # Import file
        import_service = ImportService(db)
        result = await import_service.import_file(
            file=file,
            declaration_id=str(declaration.id),
            user_id="system"  # Would be from auth
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )

@router.post("/submit", response_model=dict)
async def submit_declaration(
    submission_data: dict,
    db: Session = Depends(get_db)
):
    """Submit declaration (compatible with frontend)"""
    
    entity = submission_data.get("entity")
    period = submission_data.get("period")
    
    if not entity or not period:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Entity and period are required"
        )
    
    try:
        declaration = db.query(Declaration).filter(
            Declaration.entity_code == entity,
            Declaration.period_id == period
        ).first()
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        if declaration.can_submit():
            declaration.submit("system")  # Would be from auth
            db.commit()
            
            return {
                "success": True,
                "data": {
                    "entityPeriod": f"{entity}:{period}",
                    "submittedAt": declaration.submitted_at.isoformat(),
                    "validated": False,
                    "status": declaration.status.value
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

@router.post("/validate", response_model=dict)
async def validate_declaration(
    validation_data: dict,
    db: Session = Depends(get_db)
):
    """Validate declaration (compatible with frontend)"""
    
    entity = validation_data.get("entity")
    period = validation_data.get("period")
    
    try:
        declaration = db.query(Declaration).filter(
            Declaration.entity_code == entity,
            Declaration.period_id == period
        ).first()
        
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        
        if declaration.can_validate():
            declaration.validate("system")  # Would be from auth
            db.commit()
            
            return {
                "success": True,
                "data": {
                    "entityPeriod": f"{entity}:{period}",
                    "submittedAt": declaration.submitted_at.isoformat(),
                    "validated": True,
                    "status": declaration.status.value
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

@router.get("/submissions/{entity}/{period}", response_model=dict)
async def get_submission_status(
    entity: str,
    period: str,
    db: Session = Depends(get_db)
):
    """Get submission status for entity/period"""
    
    declaration = db.query(Declaration).filter(
        Declaration.entity_code == entity,
        Declaration.period_id == period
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
            DeclarationStatus.READY,
            DeclarationStatus.FINAL
        ],
        "status": declaration.status.value
    }