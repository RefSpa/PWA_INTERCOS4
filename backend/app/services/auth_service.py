from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from ..models.user import User, UserRole
from ..schemas.auth import UserCreate, UserLogin
from ..core.security import verify_password, get_password_hash, create_access_token
from .audit_service import AuditService
from ..models.audit import AuditAction

class AuthService:
    """Authentication service"""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user by username and password"""
        user = self.db.query(User).filter(User.username == username).first()
        
        if not user or not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled"
            )
        
        return user
    
    def create_access_token_for_user(self, user: User) -> str:
        """Create access token for authenticated user"""
        token_data = {
            "sub": user.username,
            "role": user.role.value,
            "entity_code": user.entity_code
        }
        return create_access_token(data=token_data)
    
    def login(self, credentials: UserLogin, ip_address: str = None) -> tuple[User, str]:
        """Login user and return user + token"""
        user = self.authenticate_user(credentials.username, credentials.password)
        
        if not user:
            # Log failed login attempt
            self.audit_service.log_action(
                user_id=credentials.username,
                action=AuditAction.LOGIN,
                description=f"Failed login attempt for {credentials.username}",
                ip_address=ip_address,
                metadata={"success": False}
            )
            
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password"
            )
        
        # Update last login
        from datetime import datetime
        user.last_login = datetime.utcnow()
        self.db.commit()
        
        # Generate token
        token = self.create_access_token_for_user(user)
        
        # Log successful login
        self.audit_service.log_action(
            user_id=user.username,
            action=AuditAction.LOGIN,
            entity_code=user.entity_code,
            description=f"Successful login for {user.username} ({user.role})",
            ip_address=ip_address,
            metadata={"success": True, "role": user.role.value}
        )
        
        return user, token
    
    def create_user(self, user_create: UserCreate, created_by: str) -> User:
        """Create new user"""
        # Check if username already exists
        existing_user = self.db.query(User).filter(User.username == user_create.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
        
        # Check if email already exists
        existing_email = self.db.query(User).filter(User.email == user_create.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create user
        hashed_password = get_password_hash(user_create.password)
        user = User(
            username=user_create.username,
            email=user_create.email,
            hashed_password=hashed_password,
            full_name=user_create.full_name,
            role=user_create.role,
            entity_code=user_create.entity_code
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        # Log user creation
        self.audit_service.log_action(
            user_id=created_by,
            action=AuditAction.CREATE_USER,
            resource_type="user",
            resource_id=str(user.id),
            description=f"Created user {user.username} with role {user.role}",
            new_values={"username": user.username, "role": user.role.value}
        )
        
        return user
    
    def get_users_by_role(self, role: UserRole) -> list[User]:
        """Get all users by role"""
        return self.db.query(User).filter(User.role == role, User.is_active == True).all()
    
    def check_entity_access(self, user: User, entity_code: str) -> bool:
        """Check if user has access to entity"""
        if user.is_direction or user.is_siege:
            return True  # Full access
        
        if user.is_filiale:
            return user.entity_code == entity_code
        
        return False