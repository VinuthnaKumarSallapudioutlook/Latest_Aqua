from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, UserRole as ModelUserRole
from src.schemas import UserCreate, UserUpdate, UserChangePassword, UserResetPassword, UserResponse, UserRole as SchemaUserRole, AdminCreate
from src.controllers.user_controller import UserController
from src.utils.decorators import get_current_user, admin_only, admin_or_manager, manager_only
from typing import Optional

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


def _assert_admin_scope(current_user: User, target_user: User):
    if current_user.role.value != "admin":
        return

    if target_user.role == ModelUserRole.ADMIN and target_user.id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this admin")

    if target_user.role == ModelUserRole.USER and target_user.managed_by_admin_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this user")

# ===== ADMIN ENDPOINTS =====
@router.post("/", response_model=UserResponse)
def create_user(user_data: UserCreate, current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Create a user/admin (admin or manager with role restrictions)"""
    resolved_species = (
        user_data.aquaculture_species
        or getattr(user_data, "aquaculture_spices", None)
        or getattr(user_data, "aqyaculture_spices", None)
    )
    if current_user.role.value == "admin":
        if user_data.role != SchemaUserRole.USER:
            raise HTTPException(status_code=403, detail="Admins can only create users")
        if not user_data.aquaculture_type:
            raise HTTPException(status_code=400, detail="Aquaculture type is required for user registration")
        if not resolved_species:
            raise HTTPException(status_code=400, detail="Aquaculture species is required for user registration")
        return UserController.create_user(user_data, db, current_user.id)
    if current_user.role.value == "manager":
        if user_data.role != SchemaUserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Managers can only create admins")
        return UserController.create_user(user_data, db, current_user.id)
    raise HTTPException(status_code=403, detail="Not authorized")

@router.post("/manager/create-admin", response_model=UserResponse)
def manager_create_admin(user_data: AdminCreate, current_user: User = Depends(manager_only), db: Session = Depends(get_db)):
    """Create a new admin (manager only)"""
    if user_data.role != SchemaUserRole.ADMIN:
        raise HTTPException(status_code=400, detail="Manager endpoint only creates admin users")
    # Convert AdminCreate to UserCreate for the controller
    user_create = UserCreate(
        email=user_data.email,
        name=user_data.name,
        phone=user_data.phone,
        location=user_data.location,
        farm_name=user_data.farm_name,
        acres=user_data.acres,
        password=user_data.password,
        role=user_data.role,
        company=user_data.company,
        aquaculture_type=user_data.aquaculture_type,
        aquaculture_species=user_data.aquaculture_species,
        aquaculture_spices=user_data.aquaculture_spices,
        aqyaculture_spices=user_data.aqyaculture_spices,
    )
    return UserController.create_user(user_create, db, current_user.id)

@router.get("/", response_model=dict)
def list_users(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100), 
               current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List all users with pagination (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    include_managers = current_user.role.value != "manager"
    return UserController.list_users(db, skip, limit, admin_scope_id, include_managers)

@router.get("/search", response_model=list)
def search_users(q: str = Query(...), current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Search users by name or email (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    include_managers = current_user.role.value != "manager"
    return UserController.search_users(db, q, admin_scope_id, include_managers)

@router.get("/admin-only", response_model=list)
def get_admin_users(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get all admin users (admin/manager)"""
    return UserController.get_admin_users(db)

@router.get("/stats/active-count")
def get_active_users_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get count of active users (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return {"count": UserController.get_active_users_count(db, admin_scope_id)}

@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user by ID (admin can view any, user can view self)"""
    if current_user.id != user_id and current_user.role.value not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Not authorized")
    user = UserController.get_user_by_id(user_id, db)
    _assert_admin_scope(current_user, user)
    return user

@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, update_data: UserUpdate, current_user: User = Depends(get_current_user), 
                db: Session = Depends(get_db)):
    """Update user (admin can update any, user can update self)"""
    if current_user.role.value == "manager":
        target_user = UserController.get_user_by_id(user_id, db)
        if target_user.role == ModelUserRole.MANAGER:
            raise HTTPException(status_code=403, detail="Managers cannot update manager accounts")
        if target_user.role != ModelUserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Managers can only update admin accounts")
        return UserController.update_user(user_id, update_data, db)
    if current_user.id != user_id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    target_user = UserController.get_user_by_id(user_id, db)
    _assert_admin_scope(current_user, target_user)
    return UserController.update_user(user_id, update_data, db)

@router.post("/{user_id}/change-password")
def change_password(user_id: int, change_data: UserChangePassword, 
                    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Change user password (user can change own, admin can change any)"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view users")
    if current_user.id != user_id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    target_user = UserController.get_user_by_id(user_id, db)
    _assert_admin_scope(current_user, target_user)
    return UserController.change_password(user_id, change_data, db)

@router.post("/{user_id}/reset-password")
def reset_password(user_id: int, reset_data: UserResetPassword,
                   current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Reset user password (admin/manager)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if current_user.role.value == "manager" and target_user.role == ModelUserRole.MANAGER:
        raise HTTPException(status_code=403, detail="Managers cannot reset manager passwords")
    if current_user.role.value == "manager" and target_user.role != ModelUserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Managers can only reset admin passwords")
    _assert_admin_scope(current_user, target_user)
    return UserController.reset_password(user_id, reset_data, db, current_user.id)

@router.delete("/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Delete user (admin/manager)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if current_user.role.value == "manager" and target_user.role == ModelUserRole.MANAGER:
        raise HTTPException(status_code=403, detail="Managers cannot delete manager accounts")
    if current_user.role.value == "manager" and target_user.role != ModelUserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Managers can only delete admin accounts")
    _assert_admin_scope(current_user, target_user)
    cascade_managed_users = current_user.role.value == "manager" and target_user.role == ModelUserRole.ADMIN
    return UserController.delete_user_with_options(user_id, db, deleted_by_id=current_user.id, cascade_managed_users=cascade_managed_users)

@router.post("/{user_id}/activate")
def activate_user(user_id: int, current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Activate user (admin/manager)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if current_user.role.value == "manager" and target_user.role == ModelUserRole.MANAGER:
        raise HTTPException(status_code=403, detail="Managers cannot change manager status")
    if current_user.role.value == "manager" and target_user.role != ModelUserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Managers can only change admin status")
    _assert_admin_scope(current_user, target_user)
    return UserController.activate_user(user_id, db)

@router.post("/{user_id}/deactivate")
def deactivate_user(user_id: int, current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Deactivate user (admin/manager)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if current_user.role.value == "manager" and target_user.role == ModelUserRole.MANAGER:
        raise HTTPException(status_code=403, detail="Managers cannot change manager status")
    if current_user.role.value == "manager" and target_user.role != ModelUserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Managers can only change admin status")
    _assert_admin_scope(current_user, target_user)
    return UserController.deactivate_user(user_id, db)

@router.post("/{user_id}/suspend")
def suspend_user(user_id: int, current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Suspend user account (admin/manager)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if current_user.role.value == "manager" and target_user.role == ModelUserRole.MANAGER:
        raise HTTPException(status_code=403, detail="Managers cannot change manager status")
    if current_user.role.value == "manager" and target_user.role != ModelUserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Managers can only change admin status")
    _assert_admin_scope(current_user, target_user)
    return UserController.suspend_user(user_id, db)

# ===== USER ENDPOINTS =====
@router.get("/profile/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Get current logged-in user profile"""
    return current_user
