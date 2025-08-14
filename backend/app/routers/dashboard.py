from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from ..core.database import get_db
from ..models.declaration import Declaration, DeclarationStatus
from ..models.operation import Operation
from ..models.entity import Entity
from ..schemas.dashboard import DashboardStats, EntitySummary, AlertItem

router = APIRouter()

@router.get("/stats", response_model=dict)
async def get_dashboard_stats(
    entity: Optional[str] = None,
    period: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get dashboard statistics (compatible with frontend)"""
    
    try:
        # Base query
        query = db.query(Operation).join(Declaration)
        
        # Apply filters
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
        
        # Calculate pending discrepancies (operations in submitted but not reconciled)
        pending_discrepancies = len([
            op for op in operations 
            if op.declaration.status == DeclarationStatus.SUBMITTED and not op.is_reconciled
        ])
        
        # Calculate total amount
        total_amount = sum(abs(op.amount_mad) for op in operations) / 100.0
        
        # Mock some other stats for demo
        unlocks = 2  # Would be calculated from audit logs
        average_age = "24 j"  # Would be calculated from operation dates
        
        return {
            "reconciliationRate": f"{reconciliation_rate}%",
            "pendingDiscrepancies": pending_discrepancies,
            "averageAge": average_age,
            "unlocks": unlocks,
            "totalAmount": total_amount,
            "totalRows": total_operations
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard stats: {str(e)}"
        )

@router.get("/entity-summaries")
async def get_entity_summaries(
    period: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get entity summaries for dashboard"""
    
    try:
        # Get all entity pairs with operations
        entities = db.query(Entity).filter(Entity.is_active == True).all()
        summaries = []
        
        for i, entity_a in enumerate(entities):
            for entity_b in entities[i+1:]:
                # Get operations between these entities
                ops_a_to_b = db.query(Operation).join(Declaration).filter(
                    Declaration.entity_code == entity_a.code,
                    Operation.counterpart_code == entity_b.code
                ).all()
                
                ops_b_to_a = db.query(Operation).join(Declaration).filter(
                    Declaration.entity_code == entity_b.code,
                    Operation.counterpart_code == entity_a.code
                ).all()
                
                if ops_a_to_b or ops_b_to_a:
                    # Calculate discrepancy
                    amount_a = sum(op.amount_mad for op in ops_a_to_b) / 100.0
                    amount_b = sum(op.amount_mad for op in ops_b_to_a) / 100.0
                    discrepancy = amount_a + amount_b
                    
                    # Calculate reconciliation rate
                    total_ops = len(ops_a_to_b) + len(ops_b_to_a)
                    reconciled_ops = len([op for op in ops_a_to_b + ops_b_to_a if op.is_reconciled])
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

@router.get("/alerts")
async def get_alerts(
    entity: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get alerts for dashboard"""
    
    try:
        alerts = []
        
        # Sample alerts - in real implementation, these would be calculated
        alerts.append({
            "id": "1",
            "type": "warning",
            "title": "Approche cut-off",
            "message": "Cut-off dans 5 jours pour la période en cours",
            "timestamp": datetime.utcnow().isoformat(),
            "entity": "ENT_001"
        })
        
        # Check for critical discrepancies
        high_discrepancies = db.query(Operation).join(Declaration).filter(
            Operation.amount_mad > 5000000  # > 50,000 MAD
        ).count()
        
        if high_discrepancies > 0:
            alerts.append({
                "id": "2",
                "type": "error",
                "title": "Écarts critiques",
                "message": f"{high_discrepancies} écarts dépassent le seuil critique de 50 000 MAD",
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Success alert for completed reconciliations
        completed_reconciliations = db.query(Declaration).filter(
            Declaration.status == DeclarationStatus.FINAL
        ).count()
        
        if completed_reconciliations > 0:
            alerts.append({
                "id": "3",
                "type": "success",
                "title": "Réconciliations terminées",
                "message": f"{completed_reconciliations} réconciliation(s) finalisée(s)",
                "timestamp": datetime.utcnow().isoformat()
            })
        
        return alerts
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )