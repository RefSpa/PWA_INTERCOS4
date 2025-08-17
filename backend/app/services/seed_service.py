from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
import uuid

from ..core.database import SessionLocal
from ..models.user import User, UserRole
from ..models.entity import Entity
from ..models.period import Period, PeriodStatus
from ..models.declaration import Declaration, DeclarationStatus
from ..models.operation import Operation
from ..core.security import get_password_hash

async def create_sample_data():
    """Create sample data for testing INTERCOS"""
    
    db = SessionLocal()
    
    try:
        # Check if data already exists
        if db.query(User).first():
            return  # Data already seeded
        
        # Create entities
        entities = [
            Entity(code="DISLOG", name="DISLOG", country_code="MA", currency="MAD"),
            Entity(code="HMI", name="HMI", country_code="MA", currency="MAD"),
            Entity(code="KPH", name="KPH", country_code="MA", currency="MAD"),
        ]

        for entity in entities:
            db.add(entity)
        
        # Create users
        users = [
            User(
                username="userDISLOG",
                email="filiale001@intercos.ma",
                hashed_password=get_password_hash("password123"),
                full_name="Utilisateur Filiale 001",
                role=UserRole.FILIALE,
                entity_code="DISLOG"
            ),
            User(
                username="userHMI",
                email="filiale002@intercos.ma",
                hashed_password=get_password_hash("password123"),
                full_name="Utilisateur Filiale 002",
                role=UserRole.FILIALE,
                entity_code="HMI"
            ),
            User(
                username="siege",
                email="siege@intercos.ma",
                hashed_password=get_password_hash("password123"),
                full_name="Utilisateur Siège",
                role=UserRole.SIEGE
            ),
            User(
                username="direction",
                email="direction@intercos.ma",
                hashed_password=get_password_hash("password123"),
                full_name="Utilisateur Direction",
                role=UserRole.DIRECTION
            )
        ]
        
        for user in users:
            db.add(user)
        
        # Create current period
        current_month = datetime.now().strftime("%Y-%m")
        next_month = (datetime.now() + timedelta(days=32)).replace(day=1)
        cutoff_date = next_month.replace(day=5)  # Cut-off on 5th of next month
        
        period = Period(
            period_id=current_month,
            cutoff_date=cutoff_date,
            status=PeriodStatus.OPEN,
            opened_by="system",
            opened_at=datetime.utcnow()
        )
        db.add(period)
        
        # Commit entities, users, and period first
        db.commit()
        
        # Create sample declarations
        declarations = []
        
        # Declaration for DISLOG
        decl_001 = Declaration(
            entity_code="DISLOG",
            period_id=current_month,
            status=DeclarationStatus.RECONCILING,
            total_lines=5,
            total_amount_mad=500000,  # 5000 MAD in centimes
            submitted_at=datetime.utcnow() - timedelta(days=2),
            validated_at=datetime.utcnow() - timedelta(days=1),
            submitted_by="filiale001",
            validated_by="filiale001"
        )
        declarations.append(decl_001)
        
        # Declaration for ENT_002
        decl_002 = Declaration(
            entity_code="ENT_002",
            period_id=current_month,
            status=DeclarationStatus.RECONCILING,
            total_lines=3,
            total_amount_mad=-480000,  # -4800 EUR in centimes (converted)
            submitted_at=datetime.utcnow() - timedelta(days=1),
            validated_at=datetime.utcnow(),
            submitted_by="filiale002",
            validated_by="filiale002"
        )
        declarations.append(decl_002)
        
        for decl in declarations:
            db.add(decl)
        
        db.commit()
        
        # Create sample operations
        operations = []
        
        # Operations for DISLOG -> HMI
        ops_001 = [
            Operation(
                declaration_id=decl_001.id,
                counterpart_code="HMI",
                reference="FAC-2025-001",
                flow_nature="VENTE",
                local_account="701100",
                group_account="INT-REV",
                document_date=date.today() - timedelta(days=10),
                amount_local=100000,  # 1000 MAD in centimes
                currency="MAD",
                exchange_rate=10000,  # 1.0000
                amount_mad=100000
            ),
            Operation(
                declaration_id=decl_001.id,
                counterpart_code="HMI",
                reference="FAC-2025-002",
                flow_nature="VENTE",
                local_account="701100",
                group_account="INT-REV",
                document_date=date.today() - timedelta(days=8),
                amount_local=200000,  # 2000 MAD in centimes
                currency="MAD",
                exchange_rate=10000,
                amount_mad=200000
            ),
            Operation(
                declaration_id=decl_001.id,
                counterpart_code="HMI",
                reference="FAC-2025-003",
                flow_nature="VENTE",
                local_account="701100",
                group_account="INT-REV",
                document_date=date.today() - timedelta(days=5),
                amount_local=150000,  # 1500 MAD in centimes
                currency="MAD",
                exchange_rate=10000,
                amount_mad=150000
            )
        ]
        
        # Operations for HMI -> DISLOG (counterpart operations)
        ops_002 = [
            Operation(
                declaration_id=decl_002.id,
                counterpart_code="DISLOG",
                reference="FAC-2025-001",
                flow_nature="ACHAT",
                local_account="601100",
                group_account="INT-PURCH",
                document_date=date.today() - timedelta(days=10),
                amount_local=-9259,  # -92.59 EUR in centimes
                currency="EUR",
                exchange_rate=108000,  # 10.8000
                amount_mad=-100000  # Equivalent to -1000 MAD
            ),
            Operation(
                declaration_id=decl_002.id,
                counterpart_code="DISLOG",
                reference="FAC-2025-002",
                flow_nature="ACHAT",
                local_account="601100",
                group_account="INT-PURCH",
                document_date=date.today() - timedelta(days=8),
                amount_local=-18519,  # -185.19 EUR in centimes
                currency="EUR",
                exchange_rate=108000,
                amount_mad=-200000  # Equivalent to -2000 MAD
            )
            # Note: Missing FAC-2025-003 to create a reconciliation gap
        ]
        
        for op in ops_001 + ops_002:
            db.add(op)
        
        db.commit()
        
        print("✅ Sample data created successfully")
        print("🔑 Test users:")
        print("   - userDISLOG/password123 (DISLOG)")
        print("   - userHMI/password123 (HMI)")
        print("   - siege/password123 (Siège)")
        print("   - direction/password123 (Direction)")
        
    except Exception as e:
        print(f"❌ Error creating sample data: {e}")
        db.rollback()
    finally:
        db.close()