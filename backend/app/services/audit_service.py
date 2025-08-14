from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from datetime import datetime

from ..models.audit import AuditLog, AuditAction

class AuditService:
    """Audit service for complete traceability"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_action(
        self,
        user_id: str,
        action: AuditAction,
        entity_code: Optional[str] = None,
        period_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        description: Optional[str] = None
    ) -> AuditLog:
        """Log an audit action"""
        
        audit_log = AuditLog.create_log(
            user_id=user_id,
            action=action,
            entity_code=entity_code,
            period_id=period_id,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=old_values,
            new_values=new_values,
            metadata=metadata,
            ip_address=ip_address,
            user_agent=user_agent,
            description=description
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def get_logs(
        self,
        entity_code: Optional[str] = None,
        period_id: Optional[str] = None,
        user_id: Optional[str] = None,
        action: Optional[AuditAction] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        per_page: int = 50
    ) -> tuple[List[AuditLog], int]:
        """Get audit logs with filters and pagination"""
        
        query = self.db.query(AuditLog)
        
        # Apply filters
        if entity_code:
            query = query.filter(AuditLog.entity_code == entity_code)
        
        if period_id:
            query = query.filter(AuditLog.period_id == period_id)
        
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        
        if action:
            query = query.filter(AuditLog.action == action)
        
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        
        # Order by timestamp descending
        query = query.order_by(desc(AuditLog.timestamp))
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * per_page
        logs = query.offset(offset).limit(per_page).all()
        
        return logs, total
    
    def get_entity_activity_summary(self, entity_code: str, period_id: str) -> Dict[str, int]:
        """Get activity summary for an entity in a period"""
        
        query = self.db.query(AuditLog).filter(
            and_(
                AuditLog.entity_code == entity_code,
                AuditLog.period_id == period_id
            )
        )
        
        # Count by action type
        actions = {}
        for log in query.all():
            action_key = log.action.value
            actions[action_key] = actions.get(action_key, 0) + 1
        
        return actions
    
    def get_user_activity(self, user_id: str, limit: int = 10) -> List[AuditLog]:
        """Get recent activity for a user"""
        
        return self.db.query(AuditLog).filter(
            AuditLog.user_id == user_id
        ).order_by(desc(AuditLog.timestamp)).limit(limit).all()
    
    def create_audit_trail_report(
        self, 
        entity_code: str, 
        period_id: str
    ) -> Dict[str, Any]:
        """Create comprehensive audit trail report"""
        
        logs, total = self.get_logs(entity_code=entity_code, period_id=period_id)
        activity_summary = self.get_entity_activity_summary(entity_code, period_id)
        
        # Group by date
        daily_activity = {}
        for log in logs:
            date_key = log.timestamp.strftime('%Y-%m-%d')
            if date_key not in daily_activity:
                daily_activity[date_key] = []
            daily_activity[date_key].append({
                'time': log.timestamp.strftime('%H:%M:%S'),
                'user': log.user_id,
                'action': log.action.value,
                'description': log.description
            })
        
        return {
            'entity_code': entity_code,
            'period_id': period_id,
            'total_actions': total,
            'activity_summary': activity_summary,
            'daily_activity': daily_activity,
            'generated_at': datetime.utcnow().isoformat()
        }