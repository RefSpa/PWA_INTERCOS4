from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any

from ..core.database import get_db
from ..services.reconciliation_service import ReconciliationService
from ..schemas.dashboard import ReconciliationResult

router = APIRouter()

@router.post("/reconcile", response_model=dict)
async def reconcile_entities(
    reconciliation_data: dict,
    db: Session = Depends(get_db)
):
    """Reconcile two entities (compatible with frontend)"""
    
    entity_a = reconciliation_data.get("entityA")
    entity_b = reconciliation_data.get("entityB")
    period = reconciliation_data.get("period")
    
    if not all([entity_a, entity_b, period]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="entityA, entityB, and period are required"
        )
    
    try:
        reconciliation_service = ReconciliationService(db)
        result = reconciliation_service.reconcile_entities(
            entity_a=entity_a,
            entity_b=entity_b,
            period_id=period,
            user_id="system"  # Would be from auth
        )
        
        # Convert to frontend format
        return {
            "matches": [
                {
                    "a": match.operation_a,
                    "b": match.operation_b,
                    "status": match.status,
                    "comment": match.comment
                }
                for match in result.matches
            ],
            "unmatchedA": result.unmatched_a,
            "unmatchedB": result.unmatched_b,
            "summary": {
                "totalA": result.summary.total_a,
                "totalB": result.summary.total_b,
                "matched": result.summary.matched,
                "unmatchedA": result.summary.unmatched_a,
                "unmatchedB": result.summary.unmatched_b
            }
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reconciliation failed: {str(e)}"
        )

@router.get("/reconciliation/{entity_a}/{entity_b}/{period}")
async def get_reconciliation_status(
    entity_a: str,
    entity_b: str,
    period: str,
    db: Session = Depends(get_db)
):
    """Get reconciliation status between two entities"""
    
    try:
        reconciliation_service = ReconciliationService(db)
        
        # Check cross-visibility
        visibility = reconciliation_service.check_cross_visibility(
            entity_a, entity_b, period
        )
        
        # Get gaps
        global_gaps = reconciliation_service.get_global_gaps(
            entity_a, entity_b, period
        )
        
        account_gaps = reconciliation_service.get_account_gaps(
            entity_a, entity_b, period
        )
        
        return {
            "visibility": visibility,
            "global_gaps": global_gaps,
            "account_gaps": account_gaps
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/reconciliation/matches/{match_id}/accept")
async def accept_match(
    match_id: str,
    match_data: dict,
    db: Session = Depends(get_db)
):
    """Accept a reconciliation match"""
    
    try:
        reconciliation_service = ReconciliationService(db)
        
        operation_a_id = match_data.get("operation_a_id")
        operation_b_id = match_data.get("operation_b_id")
        comment = match_data.get("comment")
        
        success = reconciliation_service.accept_match(
            operation_a_id=operation_a_id,
            operation_b_id=operation_b_id,
            user_id="system",  # Would be from auth
            comment=comment
        )
        
        return {"success": success}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )