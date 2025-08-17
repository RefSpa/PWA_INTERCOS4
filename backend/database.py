import os
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
import urllib.parse

# Classe de base moderne pour SQLAlchemy 2.0+
class Base(DeclarativeBase):
    pass

# Configuration de la base de données
def get_database_url() -> str:
    """Construire l'URL de la base de données de manière plus lisible"""
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    
    # Configuration par défaut pour SQL Server
    server = "localhost"
    port = "1433"
    database = "IntercosBD"
    username = "sa"
    password = "sadmin@2025"
    driver = "ODBC+Driver+17+for+SQL+Server"
    
    # Encoder le mot de passe pour l'URL
    encoded_password = urllib.parse.quote_plus(password)
    
    return f"mssql+pyodbc://{username}:{encoded_password}@{server}:{port}/{database}?driver={driver}"

# URL de la base de données
DATABASE_URL = get_database_url()

# Configuration du moteur SQLAlchemy
try:
    engine = create_engine(
        DATABASE_URL,
        echo=True,  # Pour voir les requêtes SQL (désactiver en production)
        pool_pre_ping=True,  # Vérifier les connexions
        pool_recycle=3600,   # Recycler les connexions après 1h
        # Paramètres SQLAlchemy 2.0+
        future=True
    )
    
    # Session factory
    SessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        # SQLAlchemy 2.0+ style
        expire_on_commit=False
    )
    
    print(f"✅ Database configured: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'Local'}")
    
except Exception as e:
    print(f"❌ Database configuration error: {e}")
    raise

# Dependency pour FastAPI
def get_db() -> Generator[Session, None, None]:
    """Dependency pour obtenir une session de base de données"""
    with SessionLocal() as db:
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

# Version alternative pour usage direct
def get_db_session() -> Session:
    """Obtenir une session de base de données pour usage direct"""
    return SessionLocal()

# Fonction pour créer les tables
def create_tables() -> None:
    """Créer toutes les tables définies dans les modèles"""
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created successfully")
    except SQLAlchemyError as e:
        print(f"❌ Error creating tables: {e}")
        raise

# Fonction pour supprimer toutes les tables (utile pour les tests)
def drop_tables() -> None:
    """Supprimer toutes les tables (ATTENTION: perte de données)"""
    try:
        Base.metadata.drop_all(bind=engine)
        print("✅ Tables dropped successfully")
    except SQLAlchemyError as e:
        print(f"❌ Error dropping tables: {e}")
        raise

# Test de connexion avec SQLAlchemy 2.0+ syntax
def test_connection() -> bool:
    """Tester la connexion à la base de données"""
    try:
        with engine.connect() as connection:
            # SQLAlchemy 2.0+ syntax avec text()
            result = connection.execute(text("SELECT 1 AS test_connection"))
            row = result.fetchone()
            if row and row[0] == 1:
                print("✅ Database connection test successful")
                return True
            else:
                print("❌ Database connection test failed: unexpected result")
                return False
    except Exception as e:
        print(f"❌ Database connection test failed: {e}")
        return False

# Fonction utilitaire pour les requêtes raw SQL
def execute_raw_sql(query: str, params: dict = None) -> any:
    """Exécuter une requête SQL brute"""
    try:
        with engine.connect() as connection:
            result = connection.execute(text(query), params or {})
            return result.fetchall()
    except Exception as e:
        print(f"❌ Raw SQL execution failed: {e}")
        raise

# Context manager pour les transactions
class DatabaseTransaction:
    """Context manager pour gérer les transactions"""
    
    def __init__(self):
        self.session = None
    
    def __enter__(self) -> Session:
        self.session = SessionLocal()
        return self.session
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.session.rollback()
        else:
            self.session.commit()
        self.session.close()

# Exécuter le test au chargement du module
if __name__ == "__main__":
    print("🔍 Testing database connection...")
    test_connection()
    
    # Test de la session
    try:
        with DatabaseTransaction() as db:
            result = db.execute(text("SELECT GETDATE() AS current_datetime"))
            row = result.fetchone()
            print(f"✅ Database time: {row[0]}")
    except Exception as e:
        print(f"❌ Session test failed: {e}")