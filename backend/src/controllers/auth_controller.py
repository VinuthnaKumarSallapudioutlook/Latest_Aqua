from sqlalchemy.orm import Session
from src.models import User
from src.schemas import LoginRequest, TokenResponse, UserResponse
from src.utils.auth import hash_password, verify_password, create_access_token, create_refresh_token, verify_token
from src.utils.exceptions import UnauthorizedException
from src.controllers.user_controller import UserController
from datetime import timedelta

class AuthController:
    
    @staticmethod
    def login(credentials: LoginRequest, db: Session) -> TokenResponse:
        user = UserController.get_user_by_email(credentials.email, db)
        
        if not user or not verify_password(credentials.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")
        
        if user.status.value == "suspended":
            raise UnauthorizedException("Account has been suspended")
        
        # Update last login
        UserController.update_last_login(user.id, db)
        
        # Create tokens
        access_token = create_access_token({"sub": user.id, "email": user.email, "role": user.role.value})
        refresh_token = create_refresh_token({"sub": user.id, "email": user.email})
        
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            status=user.status,
            avatar=user.avatar,
            phone=user.phone,
            company=user.company,
            location=user.location,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login=user.last_login,
            is_verified=user.is_verified
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=user_response
        )
    
    @staticmethod
    def refresh_token_action(refresh_token: str, db: Session):
        payload = verify_token(refresh_token)
        
        if not payload:
            raise UnauthorizedException("Invalid or expired refresh token")
        
        user_id = payload.get("sub")
        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise UnauthorizedException("Invalid token payload")
        user = UserController.get_user_by_id(user_id, db)
        
        if not user or user.status.value == "suspended":
            raise UnauthorizedException("User not found or account suspended")
        
        # Create new access token
        access_token = create_access_token({"sub": user.id, "email": user.email, "role": user.role.value})
        
        return {
            "access_token": access_token,
            "token_type": "bearer"
        }
    
    @staticmethod
    def get_current_user(token: str, db: Session) -> User:
        payload = verify_token(token)
        
        if not payload:
            raise UnauthorizedException("Invalid or expired token")
        
        user_id = payload.get("sub")
        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise UnauthorizedException("Invalid token payload")
        user = UserController.get_user_by_id(user_id, db)
        
        if not user or user.status.value == "suspended":
            raise UnauthorizedException("User not found or account suspended")
        
        return user
    
    @staticmethod
    def logout(user_id: int, db: Session):
        # In a real app, you might want to blacklist the token or invalidate sessions
        # For now, we just return success
        return {"message": "Logged out successfully"}
    
    @staticmethod
    def verify_email(user_id: int, db: Session):
        user = UserController.get_user_by_id(user_id, db)
        user.is_verified = True
        db.commit()
        return {"message": "Email verified successfully"}
