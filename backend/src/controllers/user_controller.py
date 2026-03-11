from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, text
from src.models import User, UserRole, UserStatus, ActivityLog, LogLevel, Device, AuditLog, Alert, NotificationPreference
from src.schemas import UserCreate, UserUpdate, UserListResponse, UserChangePassword, UserResetPassword, UserResponse
from src.utils.auth import hash_password, verify_password
from src.utils.exceptions import NotFoundException, ConflictException, BadRequestException
from datetime import datetime

class UserController:
    @staticmethod
    def _resolve_species(user_data: UserCreate | UserUpdate) -> str | None:
        """Resolve aquaculture species from multiple possible field names."""
        species = (
            getattr(user_data, "aquaculture_species", None)
            or getattr(user_data, "aquaculture_spices", None)
            or getattr(user_data, "aqyaculture_spices", None)
        )
        return species if species else None
    
    @staticmethod
    def create_user(user_data: UserCreate, db: Session, created_by_id: int = None) -> User:
        # Check if user already exists
        existing = db.query(User).filter(User.email == user_data.email).first()
        if existing:
            raise ConflictException(f"User with email {user_data.email} already exists")
        existing_phone = db.query(User).filter(User.phone == user_data.phone).first()
        if existing_phone:
            raise ConflictException(f"User with phone {user_data.phone} already exists")
        
        # Create new user
        hashed_password = hash_password(user_data.password)
        resolved_species = UserController._resolve_species(user_data)
        
        new_user = User(
            email=user_data.email,
            name=user_data.name,
            password_hash=hashed_password,
            role=user_data.role,
            managed_by_admin_id=created_by_id if user_data.role == UserRole.USER and created_by_id else None,
            phone=user_data.phone,
            company=user_data.company,
            location=user_data.location,
            farm_name=user_data.farm_name,
            acres=user_data.acres,
            aquaculture_type=user_data.aquaculture_type,
            aquaculture_species=resolved_species,
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Log the activity
        activity = ActivityLog(
            user_id=created_by_id,
            action="created",
            resource="user",
            resource_id=new_user.id,
            level=LogLevel.INFO,
            details=f"Created user: {user_data.name} ({user_data.email})"
        )
        db.add(activity)
        db.commit()
        
        return new_user
    
    @staticmethod
    def get_user_by_id(user_id: int, db: Session) -> User:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise NotFoundException(f"User {user_id} not found")
        return user
    
    @staticmethod
    def get_user_by_email(email: str, db: Session) -> User:
        user = db.query(User).filter(User.email == email).first()
        return user
    
    @staticmethod
    def list_users(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None, include_managers: bool = True):
        query = db.query(User)
        if admin_id is not None:
            query = query.filter(
                User.role == UserRole.USER,
                User.managed_by_admin_id == admin_id,
            )
        elif not include_managers:
            query = query.filter(User.role != UserRole.MANAGER)

        users = query.offset(skip).limit(limit).all()
        total = query.with_entities(func.count(User.id)).scalar()
        
        user_list = []
        for user in users:
            devices_count = len(user.devices) if user.devices else 0
            user_list.append({
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "role": user.role.value,
                "status": user.status.value,
                "aquaculture_type": user.aquaculture_type,
                "aquaculture_species": user.aquaculture_species,
                "created_at": user.created_at,
                "devices_count": devices_count,
                "managed_by_admin_id": user.managed_by_admin_id,
            })
        
        return {"total": total, "skip": skip, "limit": limit, "items": user_list}
    
    @staticmethod
    def update_user(user_id: int, update_data: UserUpdate, db: Session) -> User:
        """Update user record with aquaculture species support."""
        user = UserController.get_user_by_id(user_id, db)
        
        # Get all fields that were provided in the update request
        update_dict = update_data.dict(exclude_unset=True)
        
        # Handle species field resolution (support multiple field name variations)
        resolved_species = UserController._resolve_species(update_data)
        
        # If any species field was provided, use the resolved value
        if resolved_species is not None:
            update_dict["aquaculture_species"] = resolved_species
        
        # Remove any incorrect field name variations from the update dict
        update_dict.pop("aquaculture_spices", None)
        update_dict.pop("aqyaculture_spices", None)
        
        # Validate phone uniqueness if phone is being updated
        if "phone" in update_dict and update_dict["phone"]:
            existing_phone = db.query(User).filter(
                User.phone == update_dict["phone"], 
                User.id != user_id
            ).first()
            if existing_phone:
                raise ConflictException(f"User with phone {update_dict['phone']} already exists")
        
        # Update each field that was provided
        for field, value in update_dict.items():
            if hasattr(user, field):
                setattr(user, field, value)
        
        # Update timestamp
        user.updated_at = datetime.utcnow()
        
        # Commit the changes
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def change_password(user_id: int, change_data: UserChangePassword, db: Session):
        user = UserController.get_user_by_id(user_id, db)
        
        if not verify_password(change_data.old_password, user.password_hash):
            raise BadRequestException("Current password is incorrect")
        
        user.password_hash = hash_password(change_data.new_password)
        user.updated_at = datetime.utcnow()
        db.commit()
        
        # Log password change
        activity = ActivityLog(
            user_id=user_id,
            action="changed_password",
            resource="user",
            resource_id=user_id,
            level=LogLevel.WARNING,
            details="User changed their password"
        )
        db.add(activity)
        db.commit()
        
        return {"message": "Password changed successfully"}

    @staticmethod
    def reset_password(user_id: int, reset_data: UserResetPassword, db: Session, changed_by_id: int | None = None):
        user = UserController.get_user_by_id(user_id, db)
        user.password_hash = hash_password(reset_data.new_password)
        user.updated_at = datetime.utcnow()
        db.commit()

        activity = ActivityLog(
            user_id=changed_by_id,
            action="reset_password",
            resource="user",
            resource_id=user_id,
            level=LogLevel.WARNING,
            details=f"Password reset for user: {user.email}"
        )
        db.add(activity)
        db.commit()

        return {"message": "Password reset successfully"}
    
    @staticmethod
    def delete_user(user_id: int, db: Session, deleted_by_id: int = None):
        return UserController.delete_user_with_options(user_id, db, deleted_by_id=deleted_by_id, cascade_managed_users=False)

    @staticmethod
    def _delete_user_in_session(user: User, db: Session, deleted_by_id: int | None = None):
        # Delete dependent rows that hold FK references to this user.
        db.query(Alert).filter(Alert.acknowledged_by == user.id).update(
            {Alert.acknowledged_by: None}, synchronize_session=False
        )
        db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).delete(
            synchronize_session=False
        )
        db.query(AuditLog).filter(AuditLog.user_id == user.id).delete(synchronize_session=False)
        db.query(ActivityLog).filter(ActivityLog.user_id == user.id).delete(synchronize_session=False)

        # Delete owned devices through ORM so related sensor/alert rows cascade.
        owned_devices = db.query(Device).filter(Device.user_id == user.id).all()
        for device in owned_devices:
            db.delete(device)

        deleted_user_id = user.id
        deleted_user_name = user.name
        deleted_user_email = user.email

        db.delete(user)

        # Log deletion (actor is deleted_by_id, not the deleted user).
        activity = ActivityLog(
            user_id=deleted_by_id,
            action="deleted",
            resource="user",
            resource_id=deleted_user_id,
            level=LogLevel.WARNING,
            details=f"Deleted user: {deleted_user_name} ({deleted_user_email})"
        )
        db.add(activity)

    @staticmethod
    def delete_user_with_options(user_id: int, db: Session, deleted_by_id: int | None = None, cascade_managed_users: bool = False):
        user = UserController.get_user_by_id(user_id, db)

        if user.role == UserRole.ADMIN:
            if cascade_managed_users:
                # When deleting an admin as a manager, remove all managed user accounts too.
                managed_users = (
                    db.query(User)
                    .filter(User.role == UserRole.USER, User.managed_by_admin_id == user.id)
                    .all()
                )
                for managed_user in managed_users:
                    UserController._delete_user_in_session(managed_user, db, deleted_by_id=deleted_by_id)
            else:
                # Default behavior: unlink managed users first when deleting an admin.
                managed_users = db.query(User).filter(User.managed_by_admin_id == user.id).all()
                for managed_user in managed_users:
                    managed_user.managed_by_admin_id = None

        UserController._delete_user_in_session(user, db, deleted_by_id=deleted_by_id)
        db.commit()

        return {"message": "User deleted successfully"}
    
    @staticmethod
    def activate_user(user_id: int, db: Session) -> User:
        user = UserController.get_user_by_id(user_id, db)
        user.status = UserStatus.ACTIVE
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def deactivate_user(user_id: int, db: Session) -> User:
        user = UserController.get_user_by_id(user_id, db)
        user.status = UserStatus.INACTIVE
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def suspend_user(user_id: int, db: Session) -> User:
        user = UserController.get_user_by_id(user_id, db)
        user.status = UserStatus.SUSPENDED
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def update_last_login(user_id: int, db: Session):
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.last_login = datetime.utcnow()
            db.commit()
    
    @staticmethod
    def get_admin_users(db: Session):
        admins = db.query(User).filter(User.role == UserRole.ADMIN).all()
        return admins
    
    @staticmethod
    def get_active_users_count(db: Session, admin_id: int | None = None):
        query = db.query(func.count(User.id)).filter(User.status == UserStatus.ACTIVE)
        if admin_id is not None:
            query = query.filter(
                User.role == UserRole.USER,
                User.managed_by_admin_id == admin_id,
            )
        count = query.scalar()
        return count
    
    @staticmethod
    def search_users(db: Session, query: str, admin_id: int | None = None, include_managers: bool = True):
        users_query = db.query(User).filter(
            (User.email.ilike(f"%{query}%")) |
            (User.name.ilike(f"%{query}%"))
        )
        if admin_id is not None:
            users_query = users_query.filter(
                User.role == UserRole.USER,
                User.managed_by_admin_id == admin_id,
            )
        elif not include_managers:
            users_query = users_query.filter(User.role != UserRole.MANAGER)
        return users_query.all()
