from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
import uuid

from ..models.declaration import Declaration, DeclarationStatus
from ..models.operation import Operation
from ..models.entity import Entity
from ..schemas.dashboard import ReconciliationSummary, ReconciliationMatch, ReconciliationResult
from .audit_service import AuditService
from ..models.audit import AuditAction
from ..core.config import settings

class ReconciliationService:
    """Service for reconciliation functionality according to INTERCOS specs"""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
        self.tolerance = settings.RECONCILIATION_TOLERANCE
    
    def check_cross_visibility(
        self, 
        entity_a: str, 
        entity_b: str, 
        period_id: str
    ) -> Dict[str, bool]:
        """Check cross-visibility according to INTERCOS conditional visibility rules"""
        
        # Get declarations for both entities
        decl_a = self.db.query(Declaration).filter(
            and_(
                Declaration.entity_code == entity_a,
                Declaration.period_id == period_id
            )
        ).first()
        
        decl_b = self.db.query(Declaration).filter(
            and_(
                Declaration.entity_code == entity_b,
                Declaration.period_id == period_id
            )
        ).first()
        
        # Visibility rules according to INTERCOS specs
        both_submitted = (
            decl_a and decl_a.status != DeclarationStatus.DRAFT and
            decl_b and decl_b.status != DeclarationStatus.DRAFT
        )
        
        a_validated = decl_a and decl_a.status in [
            DeclarationStatus.RECONCILING, 
            DeclarationStatus.READY, 
            DeclarationStatus.FINAL
        ]
        
        b_validated = decl_b and decl_b.status in [
            DeclarationStatus.RECONCILING, 
            DeclarationStatus.READY, 
            DeclarationStatus.FINAL
        ]
        
        return {
            "both_submitted": both_submitted,
            "a_validated": a_validated,
            "b_validated": b_validated,
            "can_see_summary": both_submitted,
            "can_see_detail_a": a_validated,
            "can_see_detail_b": b_validated,
            "cross_visibility_enabled": both_submitted
        }
    
    def reconcile_entities(
        self, 
        entity_a: str, 
        entity_b: str, 
        period_id: str,
        user_id: str
    ) -> ReconciliationResult:
        """Perform reconciliation between two entities"""
        
        # Check cross-visibility first
        visibility = self.check_cross_visibility(entity_a, entity_b, period_id)
        if not visibility["can_see_summary"]:
            raise ValueError("Réconciliation impossible: soumission bilatérale requise")
        
        # Get operations for both entities
        ops_a = self._get_operations_for_reconciliation(entity_a, entity_b, period_id)
        ops_b = self._get_operations_for_reconciliation(entity_b, entity_a, period_id)
        
        # Perform multi-level reconciliation
        matches, unmatched_a, unmatched_b = self._find_matches(ops_a, ops_b)
        
        # Calculate summary
        summary = self._calculate_reconciliation_summary(
            entity_a, entity_b, period_id, ops_a, ops_b, matches
        )
        
        # Log reconciliation action
        self.audit_service.log_action(
            user_id=user_id,
            action=AuditAction.START_RECONCILIATION,
            entity_code=entity_a,
            period_id=period_id,
            description=f"Réconciliation {entity_a} ↔ {entity_b} pour {period_id}",
            metadata={
                "entity_b": entity_b,
                "total_a": len(ops_a),
                "total_b": len(ops_b),
                "matches": len(matches),
                "unmatched_a": len(unmatched_a),
                "unmatched_b": len(unmatched_b)
            }
        )
        
        return ReconciliationResult(
            summary=summary,
            matches=matches,
            unmatched_a=[self._operation_to_dict(op) for op in unmatched_a],
            unmatched_b=[self._operation_to_dict(op) for op in unmatched_b]
        )
    
    def _get_operations_for_reconciliation(
        self, 
        entity_code: str, 
        counterpart_code: str, 
        period_id: str
    ) -> List[Operation]:
        """Get operations for reconciliation"""
        
        return self.db.query(Operation).join(Declaration).filter(
            and_(
                Declaration.entity_code == entity_code,
                Declaration.period_id == period_id,
                Operation.counterpart_code == counterpart_code,
                Declaration.status.in_([
                    DeclarationStatus.SUBMITTED,
                    DeclarationStatus.RECONCILING,
                    DeclarationStatus.READY,
                    DeclarationStatus.FINAL
                ])
            )
        ).all()
    
    def _find_matches(
        self, 
        ops_a: List[Operation], 
        ops_b: List[Operation]
    ) -> Tuple[List[ReconciliationMatch], List[Operation], List[Operation]]:
        """Find matches using INTERCOS reconciliation algorithms"""
        
        matches = []
        unmatched_a = ops_a.copy()
        unmatched_b = ops_b.copy()
        
        # Level 1: Exact reference and amount match (1-1)
        for op_a in ops_a.copy():
            for op_b in ops_b.copy():
                if (op_a.reference == op_b.reference and 
                    abs(op_a.amount_mad + op_b.amount_mad) <= self.tolerance * 100):  # Tolerance in centimes
                    
                    match = ReconciliationMatch(
                        operation_a=self._operation_to_dict(op_a),
                        operation_b=self._operation_to_dict(op_b),
                        status="pending",
                        confidence=1.0,
                        discrepancy=abs(op_a.amount_mad + op_b.amount_mad) / 100.0,
                        comment=f"Correspondance exacte: {op_a.reference}"
                    )
                    matches.append(match)
                    
                    if op_a in unmatched_a:
                        unmatched_a.remove(op_a)
                    if op_b in unmatched_b:
                        unmatched_b.remove(op_b)
        
        # Level 2: Reference match with amount tolerance (1-1)
        for op_a in unmatched_a.copy():
            for op_b in unmatched_b.copy():
                if (op_a.reference == op_b.reference and 
                    abs(op_a.amount_mad + op_b.amount_mad) <= 1000 * 100):  # 1000 MAD tolerance
                    
                    match = ReconciliationMatch(
                        operation_a=self._operation_to_dict(op_a),
                        operation_b=self._operation_to_dict(op_b),
                        status="pending",
                        confidence=0.8,
                        discrepancy=abs(op_a.amount_mad + op_b.amount_mad) / 100.0,
                        comment=f"Correspondance avec écart: {op_a.reference}"
                    )
                    matches.append(match)
                    
                    unmatched_a.remove(op_a)
                    unmatched_b.remove(op_b)
        
        # Level 3: Amount match with different references (potential 1-n or n-n)
        # This would be more complex and could be implemented based on business needs
        
        return matches, unmatched_a, unmatched_b
    
    def _calculate_reconciliation_summary(
        self,
        entity_a: str,
        entity_b: str,
        period_id: str,
        ops_a: List[Operation],
        ops_b: List[Operation],
        matches: List[ReconciliationMatch]
    ) -> ReconciliationSummary:
        """Calculate reconciliation summary statistics"""
        
        amount_a = sum(op.amount_mad for op in ops_a) / 100.0
        amount_b = sum(op.amount_mad for op in ops_b) / 100.0
        
        return ReconciliationSummary(
            entity_a=entity_a,
            entity_b=entity_b,
            period_id=period_id,
            total_a=len(ops_a),
            total_b=len(ops_b),
            matched=len(matches),
            unmatched_a=len(ops_a) - len(matches),
            unmatched_b=len(ops_b) - len(matches),
            amount_a=amount_a,
            amount_b=amount_b,
            discrepancy=amount_a + amount_b,  # B should be negative
            status="en-cours",
            last_reconciliation=datetime.utcnow()
        )
    
    def _operation_to_dict(self, operation: Operation) -> Dict[str, Any]:
        """Convert operation to dictionary for API response"""
        return {
            "id": str(operation.id),
            "reference": operation.reference,
            "counterpart_code": operation.counterpart_code,
            "flow_nature": operation.flow_nature,
            "local_account": operation.local_account,
            "document_date": operation.document_date.isoformat(),
            "amount_local": operation.amount_local / 100.0,
            "currency": operation.currency,
            "exchange_rate": operation.exchange_rate / 10000.0,
            "amount_mad": operation.amount_mad / 100.0,
            "comment": operation.comment
        }
    
    def accept_match(
        self, 
        operation_a_id: str, 
        operation_b_id: str, 
        user_id: str,
        comment: Optional[str] = None
    ) -> bool:
        """Accept a reconciliation match"""
        
        op_a = self.db.query(Operation).filter(Operation.id == operation_a_id).first()
        op_b = self.db.query(Operation).filter(Operation.id == operation_b_id).first()
        
        if not op_a or not op_b:
            return False
        
        # Mark as reconciled
        op_a.is_reconciled = True
        op_a.reconciled_with = uuid.UUID(operation_b_id)
        op_b.is_reconciled = True
        op_b.reconciled_with = uuid.UUID(operation_a_id)
        
        self.db.commit()
        
        # Log acceptance
        self.audit_service.log_action(
            user_id=user_id,
            action=AuditAction.ACCEPT_MATCH,
            description=f"Match accepté: {op_a.reference} ↔ {op_b.reference}",
            metadata={
                "operation_a": operation_a_id,
                "operation_b": operation_b_id,
                "comment": comment
            }
        )
        
        return True
    
    def get_global_gaps(self, entity_a: str, entity_b: str, period_id: str) -> Dict[str, float]:
        """Get global gaps between entities (Level 1 reconciliation)"""
        
        ops_a = self._get_operations_for_reconciliation(entity_a, entity_b, period_id)
        ops_b = self._get_operations_for_reconciliation(entity_b, entity_a, period_id)
        
        total_a = sum(op.amount_mad for op in ops_a) / 100.0
        total_b = sum(op.amount_mad for op in ops_b) / 100.0
        
        return {
            "entity_a_total": total_a,
            "entity_b_total": total_b,
            "global_gap": total_a + total_b
        }
    
    def get_account_gaps(
        self, 
        entity_a: str, 
        entity_b: str, 
        period_id: str
    ) -> Dict[str, Dict[str, float]]:
        """Get gaps by account (Level 2 reconciliation)"""
        
        ops_a = self._get_operations_for_reconciliation(entity_a, entity_b, period_id)
        ops_b = self._get_operations_for_reconciliation(entity_b, entity_a, period_id)
        
        # Group by account
        accounts_a = {}
        for op in ops_a:
            account = op.local_account
            if account not in accounts_a:
                accounts_a[account] = 0
            accounts_a[account] += op.amount_mad / 100.0
        
        accounts_b = {}
        for op in ops_b:
            account = op.local_account
            if account not in accounts_b:
                accounts_b[account] = 0
            accounts_b[account] += op.amount_mad / 100.0
        
        # Calculate gaps
        all_accounts = set(accounts_a.keys()) | set(accounts_b.keys())
        account_gaps = {}
        
        for account in all_accounts:
            amount_a = accounts_a.get(account, 0.0)
            amount_b = accounts_b.get(account, 0.0)
            gap = amount_a + amount_b
            
            if abs(gap) > self.tolerance:
                account_gaps[account] = {
                    "amount_a": amount_a,
                    "amount_b": amount_b,
                    "gap": gap
                }
        
        return account_gaps