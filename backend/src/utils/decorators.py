from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from src.utils.auth import decode_token
from src.database import get_db
from src.models import User
from src.config import AUTH_BYPASS

security = HTTPBearer(auto_error=False)


def _fallback_user(db: Session) -> User:
    """Return a default user when auth bypass is explicitly enabled."""
    users = db.query(User).order_by(User.id).all()
    for user in users:
        if _user_role_value(user) == "admin":
            return user

    first_user = users[0] if users else None
    if first_user:
        return first_user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No users available in database"
    )


def _resolve_user_from_token(credentials: Optional[HTTPAuthorizationCredentials], db: Session) -> Optional[User]:
    if not credentials:
        return None

    token = credentials.credentials
    payload = decode_token(token)
    if not payload:
        return None

    user_id = payload.get("sub")
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return None

    user = db.query(User).filter(User.id == user_id).first()
    return user


def _require_user(user: Optional[User], db: Session) -> User:
    if user:
        return user
    if AUTH_BYPASS:
        return _fallback_user(db)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated"
    )


def _user_role_value(user: User) -> str:
    role = getattr(user, "role", "")
    if hasattr(role, "value"):
        return str(role.value).lower()
    return str(role).lower()


class RoleChecker:
    def __init__(self, allowed_roles: list):
        self.allowed_roles = [str(role).lower() for role in allowed_roles]

    def __call__(self, credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), db: Session = Depends(get_db)):
        user = _require_user(_resolve_user_from_token(credentials, db), db)
        if self.allowed_roles and _user_role_value(user) not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return user

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), db: Session = Depends(get_db)) -> User:
    return _require_user(_resolve_user_from_token(credentials, db), db)

admin_only = RoleChecker(["admin"])
manager_only = RoleChecker(["manager"])
admin_or_manager = RoleChecker(["admin", "manager"])
user_or_admin = RoleChecker(["user", "admin"])
user_admin_or_manager = RoleChecker(["user", "admin", "manager"])
