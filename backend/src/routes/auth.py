from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from src.database import get_db
from src.schemas import LoginRequest, TokenResponse, RefreshTokenRequest
from src.controllers.auth_controller import AuthController
from src.utils.exceptions import UnauthorizedException

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """User login endpoint"""
    return AuthController.login(credentials, db)

@router.post("/refresh-token")
def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Refresh access token using refresh token"""
    return AuthController.refresh_token_action(request.refresh_token, db)

@router.post("/logout")
def logout(user_id: int, db: Session = Depends(get_db)):
    """Logout endpoint"""
    return AuthController.logout(user_id, db)

@router.post("/verify-email/{user_id}")
def verify_email(user_id: int, db: Session = Depends(get_db)):
    """Verify user email"""
    return AuthController.verify_email(user_id, db)
