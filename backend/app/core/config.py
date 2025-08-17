from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "INTERCOS API"
    VERSION: str = "1.1.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./intercos.db")
    
    # DATABASE_URL: str = os.getenv("DATABASE_URL", "mssql+pyodbc://sa:sadmin@2025@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server")
    # config.py
    # DATABASE_URL: str = os.getenv(
    #     "DATABASE_URL", 
    #     "mssql+pyodbc://sa:sadmin@2025@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server"
    # )
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "intercos-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # File upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: List[str] = [".xlsx", ".xls", ".csv"]
    
    # Business rules
    RECONCILIATION_TOLERANCE: float = 0.01  # 1 centime
    DEFAULT_CURRENCY: str = "MAD"
    
    class Config:
        env_file = ".env"

settings = Settings()