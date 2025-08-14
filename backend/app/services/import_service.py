import pandas as pd
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException
from datetime import datetime, date
import io
import uuid

from ..models.declaration import Declaration
from ..models.operation import Operation
from ..models.entity import Entity
from ..schemas.operation import ImportResult, ImportError, OperationResponse
from .audit_service import AuditService
from ..models.audit import AuditAction

class ImportService:
    """Service for Excel/CSV import functionality"""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
    
    async def import_file(
        self, 
        file: UploadFile, 
        declaration_id: str,
        user_id: str
    ) -> ImportResult:
        """Import Excel/CSV file and create operations"""
        
        try:
            # Read file content
            content = await file.read()
            
            # Determine file type and read accordingly
            if file.filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(io.BytesIO(content))
            elif file.filename.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(content))
            else:
                raise HTTPException(status_code=400, detail="Format de fichier non supporté")
            
            # Validate file structure
            validation_errors = self._validate_dataframe(df)
            if validation_errors:
                return ImportResult(
                    success=False,
                    total_rows=len(df),
                    imported=0,
                    errors=validation_errors,
                    warnings=[],
                    data=[]
                )
            
            # Get declaration
            declaration = self.db.query(Declaration).filter(
                Declaration.id == declaration_id
            ).first()
            
            if not declaration:
                raise HTTPException(status_code=404, detail="Déclaration non trouvée")
            
            # Process each row
            operations = []
            errors = []
            warnings = []
            
            for index, row in df.iterrows():
                try:
                    operation = self._create_operation_from_row(
                        row, declaration_id, index + 1
                    )
                    operations.append(operation)
                except Exception as e:
                    errors.append({
                        "line": index + 1,
                        "field": "general",
                        "value": str(row.to_dict()),
                        "message": str(e)
                    })
            
            # Save operations to database
            created_operations = []
            if not errors:  # Only save if no errors
                for operation in operations:
                    self.db.add(operation)
                    created_operations.append(operation)
                
                # Update declaration totals
                declaration.total_lines = len(created_operations)
                declaration.total_amount_mad = sum(op.amount_mad for op in created_operations)
                
                self.db.commit()
                
                # Refresh operations to get IDs
                for operation in created_operations:
                    self.db.refresh(operation)
                
                # Log import action
                self.audit_service.log_action(
                    user_id=user_id,
                    action=AuditAction.IMPORT_OPERATIONS,
                    entity_code=declaration.entity_code,
                    period_id=declaration.period_id,
                    resource_type="declaration",
                    resource_id=declaration_id,
                    description=f"Imported {len(created_operations)} operations from {file.filename}",
                    metadata={
                        "filename": file.filename,
                        "total_rows": len(df),
                        "imported": len(created_operations),
                        "errors": len(errors)
                    }
                )
            
            # Convert to response format
            operation_responses = [
                OperationResponse.from_orm(op) for op in created_operations
            ]
            
            return ImportResult(
                success=len(errors) == 0,
                total_rows=len(df),
                imported=len(created_operations),
                errors=errors,
                warnings=warnings,
                data=operation_responses
            )
            
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"Erreur lors de l'import: {str(e)}"
            )
    
    def _validate_dataframe(self, df: pd.DataFrame) -> List[ImportError]:
        """Validate DataFrame structure and content"""
        errors = []
        
        # Required columns mapping (user-friendly -> internal)
        required_columns = {
            'entite': ['entite', 'entity', 'entité'],
            'contrepartie': ['contrepartie', 'counterpart'],
            'periode': ['periode', 'period', 'période'],
            'reference': ['reference', 'ref', 'référence'],
            'nature': ['nature', 'flow_nature', 'type'],
            'compte_local': ['compte_local', 'local_account', 'compte'],
            'date': ['date', 'document_date', 'date_document'],
            'devise': ['devise', 'currency', 'curr'],
            'taux': ['taux', 'exchange_rate', 'rate'],
            'montant_local': ['montant_local', 'amount_local', 'montant'],
            'montant_mad': ['montant_mad', 'amount_mad', 'mad']
        }
        
        # Normalize column names
        df.columns = df.columns.str.lower().str.strip()
        
        # Check required columns
        missing_columns = []
        for required, possible_names in required_columns.items():
            found = False
            for possible in possible_names:
                if possible in df.columns:
                    # Rename to standard name
                    df.rename(columns={possible: required}, inplace=True)
                    found = True
                    break
            
            if not found and required not in ['montant_mad', 'compte_groupe']:  # Optional columns
                missing_columns.append(required)
        
        if missing_columns:
            errors.append(ImportError(
                line=0,
                field="structure",
                value="",
                message=f"Colonnes manquantes: {', '.join(missing_columns)}"
            ))
        
        # Validate data types and content
        if not errors:  # Only validate content if structure is OK
            for index, row in df.iterrows():
                line_num = index + 1
                
                # Validate entity exists
                if pd.notna(row.get('entite')):
                    entity = self.db.query(Entity).filter(
                        Entity.code == row['entite']
                    ).first()
                    if not entity:
                        errors.append(ImportError(
                            line=line_num,
                            field="entite",
                            value=str(row['entite']),
                            message=f"Entité {row['entite']} non trouvée"
                        ))
                
                # Validate counterpart exists
                if pd.notna(row.get('contrepartie')):
                    counterpart = self.db.query(Entity).filter(
                        Entity.code == row['contrepartie']
                    ).first()
                    if not counterpart:
                        errors.append(ImportError(
                            line=line_num,
                            field="contrepartie",
                            value=str(row['contrepartie']),
                            message=f"Contrepartie {row['contrepartie']} non trouvée"
                        ))
                
                # Validate amounts are numeric
                for amount_field in ['montant_local', 'taux']:
                    if pd.notna(row.get(amount_field)):
                        try:
                            float(row[amount_field])
                        except (ValueError, TypeError):
                            errors.append(ImportError(
                                line=line_num,
                                field=amount_field,
                                value=str(row[amount_field]),
                                message=f"{amount_field} doit être numérique"
                            ))
                
                # Validate date format
                if pd.notna(row.get('date')):
                    try:
                        pd.to_datetime(row['date'])
                    except:
                        errors.append(ImportError(
                            line=line_num,
                            field="date",
                            value=str(row['date']),
                            message="Format de date invalide (attendu: YYYY-MM-DD)"
                        ))
        
        return errors
    
    def _create_operation_from_row(
        self, 
        row: pd.Series, 
        declaration_id: str, 
        line_number: int
    ) -> Operation:
        """Create Operation object from DataFrame row"""
        
        # Parse and validate data
        try:
            amount_local = float(row['montant_local'])
            exchange_rate = float(row.get('taux', 1.0))
            document_date = pd.to_datetime(row['date']).date()
            
            # Calculate MAD amount if not provided
            amount_mad = row.get('montant_mad')
            if pd.isna(amount_mad):
                if row.get('devise', 'MAD').upper() == 'MAD':
                    amount_mad = amount_local
                else:
                    amount_mad = amount_local * exchange_rate
            else:
                amount_mad = float(amount_mad)
            
            # Create operation
            operation = Operation(
                id=uuid.uuid4(),
                declaration_id=declaration_id,
                counterpart_code=row['contrepartie'],
                reference=row['reference'],
                flow_nature=row['nature'],
                local_account=row['compte_local'],
                group_account=row.get('compte_groupe'),
                document_date=document_date,
                amount_local=int(amount_local * 100),  # Store in centimes
                currency=row.get('devise', 'MAD').upper(),
                exchange_rate=int(exchange_rate * 10000),  # Store with 4 decimals
                amount_mad=int(amount_mad * 100),  # Store in centimes
                comment=row.get('commentaire')
            )
            
            return operation
            
        except Exception as e:
            raise ValueError(f"Ligne {line_number}: {str(e)}")
    
    def generate_template(self) -> pd.DataFrame:
        """Generate Excel template for import"""
        
        template_data = {
            'entite': ['ENT_001'],
            'contrepartie': ['ENT_002'],
            'periode': ['2025-08'],
            'reference': ['FAC-2025-001'],
            'nature': ['VENTE'],
            'compte_local': ['701100'],
            'compte_groupe': ['INT-REV'],
            'date': ['2025-08-14'],
            'devise': ['EUR'],
            'taux': [10.8],
            'montant_local': [1000.00],
            'montant_mad': [10800.00],
            'commentaire': ['Exemple de ligne d\'import']
        }
        
        return pd.DataFrame(template_data)