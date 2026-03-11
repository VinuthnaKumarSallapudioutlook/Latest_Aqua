from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, UserRole
from src.controllers.analytics_controller import AnalyticsController
from src.controllers.device_controller import DeviceController
from src.controllers.user_controller import UserController
from src.utils.decorators import get_current_user, admin_or_manager

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])

@router.get("/dashboard")
def get_dashboard_stats(current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    """Get dashboard statistics"""
    if current_user.role.value in ("admin", "manager"):
        return AnalyticsController.get_dashboard_stats(db)
    else:
        return AnalyticsController.get_user_analytics(current_user.id, db)

@router.get("/system-health")
def get_system_health(current_user: User = Depends(admin_or_manager),
                      db: Session = Depends(get_db)):
    """Get system health status"""
    return AnalyticsController.get_system_health(db)

@router.get("/alerts-trend")
def get_alerts_trend(days: int = Query(7, ge=1, le=30),
                     current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get alerts trend"""
    return AnalyticsController.get_alerts_trend(db, days)

@router.get("/device/{device_id}")
def get_device_analytics(device_id: int, current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    """Get device analytics"""
    device = DeviceController.get_device(device_id, db)
    if current_user.role.value == "user" and device.user_id != current_user.id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized")
    if current_user.role.value == "admin":
        owner = UserController.get_user_by_id(device.user_id, db)
        if owner.id == current_user.id:
            return AnalyticsController.get_device_analytics(device_id, db)
        if owner.role != UserRole.USER or owner.managed_by_admin_id != current_user.id:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Not authorized")
    if current_user.role.value == "manager":
        return AnalyticsController.get_device_analytics(device_id, db)
    return AnalyticsController.get_device_analytics(device_id, db)

@router.get("/user/{user_id}")
def get_user_analytics(user_id: int, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    """Get user analytics"""
    if current_user.id != user_id and current_user.role.value not in ("admin", "manager"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized")
    if current_user.role.value == "admin" and current_user.id != user_id:
        target = UserController.get_user_by_id(user_id, db)
        if target.role != UserRole.USER or target.managed_by_admin_id != current_user.id:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Not authorized")
    return AnalyticsController.get_user_analytics(user_id, db)

@router.get("/overview")
def get_overview(current_user: User = Depends(admin_or_manager),
                 db: Session = Depends(get_db)):
    """Get system overview"""
    return {
        "dashboard": AnalyticsController.get_dashboard_stats(db),
        "health": AnalyticsController.get_system_health(db)
    }
