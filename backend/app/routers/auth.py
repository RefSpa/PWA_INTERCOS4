from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from datetime import timedelta

from ..core.database import get_db
from ..core.config import settings
from ..schemas.auth import UserLogin, Token, UserResponse
from ..services.auth_service import AuthService

router = APIRouter()
security = HTTPBearer()

@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """Login endpoint - returns JWT token"""
    
    auth_service = AuthService(db)
    
    # Extract client IP
    client_ip = request.client.host if request.client else None
    
    try:
        user, token = auth_service.login(credentials, client_ip)
        
        return Token(
            access_token=token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.from_orm(user)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.post("/logout")
async def logout(
    db: Session = Depends(get_db),
    current_user = Depends(lambda: None)  # We'll implement this properly later
):
    """Logout endpoint"""
    # In a real implementation, you'd invalidate the token
    # For now, just return success
    return {"message": "Successfully logged out"}

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    db: Session = Depends(get_db),
    current_user = Depends(lambda: None)  # We'll implement this properly later
):
    """Get current user information"""
    # This would return the current authenticated user
    # For now, return a placeholder
    return {"message": "User info endpoint - to be implemented"}