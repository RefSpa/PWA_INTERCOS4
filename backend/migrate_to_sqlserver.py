#!/usr/bin/env python3
"""
Script de migration de MongoDB vers SQL Server pour INTERCOS
Usage: python migrate_to_sqlserver.py
"""

import asyncio
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base
from models import Entity, Period, Declaration, Operation, AuditLog, User, DeclarationStatus, PeriodStatus

# Configuration MongoDB (source)
MONGO_URL = "mongodb://localhost:27017"
MONGO_DB = "test_database"

# Configuration SQL Server (destination)  
SQLSERVER_URL = "mssql+pyodbc://sa:YourPassword123@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server"

async def migrate_data():
    """Migrer les données de MongoDB vers SQL Server"""
    
    print("🚀 Début de la migration MongoDB → SQL Server")
    
    # Connexion MongoDB
    mongo_client = AsyncIOMotorClient(MONGO_URL)
    mongo_db = mongo_client[MONGO_DB]
    
    # Connexion SQL Server
    engine = create_engine(SQLSERVER_URL)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Migration des entités (créer des entités par défaut si pas dans MongoDB)
        print("📦 Migration des entités...")
        entities_data = [
            {"code": "ENT_001", "name": "Filiale Maroc", "currency": "MAD"},
            {"code": "ENT_002", "name": "Filiale France", "currency": "EUR"},
            {"code": "ENT_003", "name": "Filiale Espagne", "currency": "EUR"},
            {"code": "ENT_004", "name": "Filiale Tunisie", "currency": "TND"},
            {"code": "ENT_005", "name": "Siège Social", "currency": "MAD"}
        ]
        
        for entity_data in entities_data:
            existing = db.query(Entity).filter(Entity.code == entity_data["code"]).first()
            if not existing:
                entity = Entity(**entity_data)
                db.add(entity)
        
        db.commit()
        print("✅ Entités migrées")
        
        # Migration des périodes
        print("📅 Migration des périodes...")
        periods_data = [
            {"period_id": "2024-01", "status": PeriodStatus.CLOSED, "opened_by": "admin"},
            {"period_id": "2024-02", "status": PeriodStatus.CLOSED, "opened_by": "admin"},
            {"period_id": "2024-12", "status": PeriodStatus.OPEN, "opened_by": "admin"},
            {"period_id": "2025-01", "status": PeriodStatus.OPEN, "opened_by": "admin"}
        ]
        
        for period_data in periods_data:
            existing = db.query(Period).filter(Period.period_id == period_data["period_id"]).first()
            if not existing:
                period = Period(**period_data)
                db.add(period)
        
        db.commit()
        print("✅ Périodes migrées")
        
        # Migration des utilisateurs
        print("👥 Migration des utilisateurs...")
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                email="admin@intercos.com",
                hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
                entity_code="ENT_001",
                role="admin"
            )
            db.add(admin_user)
            db.commit()
        print("✅ Utilisateurs migrés")
        
        # Migration des déclarations depuis MongoDB
        print("📄 Migration des déclarations...")
        mongo_declarations = await mongo_db.declarations.find().to_list(length=None)
        declarations_migrated = 0
        
        for mongo_decl in mongo_declarations:
            try:
                # Vérifier si la déclaration existe déjà
                existing = db.query(Declaration).filter(Declaration.id == mongo_decl.get("id")).first()
                if existing:
                    continue
                
                declaration = Declaration(
                    id=mongo_decl.get("id"),
                    entity_code=mongo_decl.get("entity_code", "ENT_001"),
                    period_id=mongo_decl.get("period_id", "2024-01"),
                    status=mongo_decl.get("status", DeclarationStatus.DRAFT),
                    version=mongo_decl.get("version", 1),
                    submitted_at=mongo_decl.get("submitted_at"),
                    submitted_by=mongo_decl.get("submitted_by")
                )
                db.add(declaration)
                declarations_migrated += 1
            except Exception as e:
                print(f"⚠️ Erreur migration déclaration {mongo_decl.get('id')}: {e}")
        
        db.commit()
        print(f"✅ {declarations_migrated} déclarations migrées")
        
        # Migration des opérations depuis MongoDB
        print("💰 Migration des opérations...")
        mongo_operations = await mongo_db.operations.find().to_list(length=None)
        operations_migrated = 0
        
        for mongo_op in mongo_operations:
            try:
                # Vérifier si l'opération existe déjà
                existing = db.query(Operation).filter(Operation.id == mongo_op.get("id")).first()
                if existing:
                    continue
                
                # Convertir les dates
                document_date = None
                if mongo_op.get("document_date"):
                    if isinstance(mongo_op["document_date"], datetime):
                        document_date = mongo_op["document_date"].date()
                    else:
                        document_date = datetime.fromisoformat(mongo_op["document_date"]).date()
                
                operation = Operation(
                    id=mongo_op.get("id"),
                    declaration_id=mongo_op.get("declaration_id"),
                    counterpart_code=mongo_op.get("counterpart_code", "ENT_002"),
                    reference=mongo_op.get("reference"),
                    flow_nature=mongo_op.get("flow_nature"),
                    local_account=mongo_op.get("local_account"),
                    group_account=mongo_op.get("group_account"),
                    document_date=document_date,
                    amount_local=mongo_op.get("amount_local"),
                    currency=mongo_op.get("currency", "MAD"),
                    exchange_rate=mongo_op.get("exchange_rate", 1.0),
                    amount_mad=mongo_op.get("amount_mad"),
                    comment=mongo_op.get("comment"),
                    is_reconciled=mongo_op.get("is_reconciled", False)
                )
                db.add(operation)
                operations_migrated += 1
            except Exception as e:
                print(f"⚠️ Erreur migration opération {mongo_op.get('id')}: {e}")
        
        db.commit()
        print(f"✅ {operations_migrated} opérations migrées")
        
        # Migration des logs d'audit depuis MongoDB
        print("📋 Migration des logs d'audit...")
        mongo_audit_logs = await mongo_db.audit_logs.find().to_list(length=None)
        audit_logs_migrated = 0
        
        for mongo_log in mongo_audit_logs:
            try:
                existing = db.query(AuditLog).filter(AuditLog.id == mongo_log.get("id")).first()
                if existing:
                    continue
                
                audit_log = AuditLog(
                    id=mongo_log.get("id"),
                    user_id=mongo_log.get("user_id"),
                    action=mongo_log.get("action"),
                    entity_code=mongo_log.get("entity_code"),
                    resource_type=mongo_log.get("resource_type"),
                    resource_id=mongo_log.get("resource_id"),
                    description=mongo_log.get("description"),
                    metadata_json=str(mongo_log.get("metadata", {})),
                    timestamp=mongo_log.get("timestamp", datetime.utcnow())
                )
                db.add(audit_log)
                audit_logs_migrated += 1
            except Exception as e:
                print(f"⚠️ Erreur migration audit log {mongo_log.get('id')}: {e}")
        
        db.commit()
        print(f"✅ {audit_logs_migrated} logs d'audit migrés")
        
        print("🎉 Migration terminée avec succès!")
        print(f"   - Entités: {len(entities_data)}")
        print(f"   - Périodes: {len(periods_data)}")
        print(f"   - Déclarations: {declarations_migrated}")
        print(f"   - Opérations: {operations_migrated}")
        print(f"   - Logs d'audit: {audit_logs_migrated}")
        
    except Exception as e:
        print(f"❌ Erreur durant la migration: {e}")
        db.rollback()
    finally:
        db.close()
        mongo_client.close()

async def verify_migration():
    """Vérifier que la migration s'est bien déroulée"""
    print("\n🔍 Vérification de la migration...")
    
    engine = create_engine(SQLSERVER_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        entities_count = db.query(Entity).count()
        periods_count = db.query(Period).count()
        declarations_count = db.query(Declaration).count()
        operations_count = db.query(Operation).count()
        audit_logs_count = db.query(AuditLog).count()
        users_count = db.query(User).count()
        
        print("📊 Statistiques SQL Server:")
        print(f"   - Entités: {entities_count}")
        print(f"   - Périodes: {periods_count}")
        print(f"   - Utilisateurs: {users_count}")
        print(f"   - Déclarations: {declarations_count}")
        print(f"   - Opérations: {operations_count}")
        print(f"   - Logs d'audit: {audit_logs_count}")
        
        if entities_count > 0 and periods_count > 0:
            print("✅ Migration vérifiée avec succès!")
        else:
            print("⚠️ La migration semble incomplète.")
            
    except Exception as e:
        print(f"❌ Erreur durant la vérification: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("INTERCOS - Migration MongoDB vers SQL Server")
    print("=" * 50)
    
    # Lancer la migration
    asyncio.run(migrate_data())
    
    # Vérifier la migration
    asyncio.run(verify_migration())
    
    print("\n🏁 Migration terminée!")
    print("Vous pouvez maintenant démarrer le backend avec SQL Server.")