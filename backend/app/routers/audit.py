from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from ..core.database import get_db
from ..services.audit_service import AuditService
from ..models.audit import AuditAction
from ..schemas.dashboard import AuditLogResponse, PaginatedResponse

router = APIRouter()

@router.get("", response_model=dict)
async def get_audit_logs(
    entity: Optional[str] = Query(None),
    period: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get audit logs with filters and pagination (compatible with frontend)"""
    
    try:
        audit_service = AuditService(db)
        
        # Convert action string to enum if provided
        action_enum = None
        if action:
            try:
                action_enum = AuditAction(action)
            except ValueError:
                pass  # Invalid action, ignore
        
        logs, total = audit_service.get_logs(
            entity_code=entity,
            period_id=period,
            user_id=user_id,
            action=action_enum,
            page=page,
            per_page=limit
        )
        
        # Convert to frontend format
        data = []
        for log in logs:
            data.append({
                "id": str(log.id),
                "userId": log.user_id,
                "action": log.action.value,
                "timestamp": log.timestamp.isoformat(),
                "entityId": log.entity_code,
                "details": {
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "description": log.description,
                    "metadata": log.metadata
                }
            })
        
        # Calculate pagination info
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

@router.get("/activity/{entity_code}")
async def get_entity_activity(
    entity_code: str,
    period_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get activity summary for an entity"""
    
    try:
        audit_service = AuditService(db)
        
        if period_id:
            activity = audit_service.get_entity_activity_summary(entity_code, period_id)
        else:
            # Get recent activity if no period specified
            recent_logs = audit_service.get_user_activity(entity_code, limit=20)
            activity = {}
            for log in recent_logs:
                action_key = log.action.value
                activity[action_key] = activity.get(action_key, 0) + 1
        
        return {
            "entity_code": entity_code,
            "period_id": period_id,
            "activity": activity
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/report/{entity_code}/{period_id}")
async def generate_audit_report(
    entity_code: str,
    period_id: str,
    db: Session = Depends(get_db)
):
    """Generate comprehensive audit trail report"""
    
    try:
        audit_service = AuditService(db)
        
        report = audit_service.create_audit_trail_report(
            entity_code=entity_code,
            period_id=period_id
        )
        
        return report
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/actions")
async def get_available_actions():
    """Get list of available audit actions for filtering"""
    
    actions = [
        {"value": action.value, "label": action.value.replace("_", " ").title()}
        for action in AuditAction
    ]
    
    return {"actions": actions}