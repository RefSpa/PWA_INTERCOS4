from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

from ..models.user import UserRole

class UserLogin(BaseModel):
    """User login request"""
    username: str
    password: str

class UserCreate(BaseModel):
    """User creation request"""
    username: str
    email: EmailStr
    password: str
    full_name: str
    role: UserRole
    entity_code: Optional[str] = None

class UserResponse(BaseModel):
    """User response model"""
    id: str
    username: str
    email: str
    full_name: str
    role: UserRole
    entity_code: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

class TokenData(BaseModel):
    """Token payload data"""
    username: Optional[str] = None