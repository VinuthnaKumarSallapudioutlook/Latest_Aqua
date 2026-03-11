from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, Device, UserRole
from src.schemas import AlertCreate, AlertUpdate, AlertResponse
from src.controllers.alert_controller import AlertController
from src.controllers.user_controller import UserController
from src.utils.decorators import get_current_user, admin_only, admin_or_manager
from typing import Optional, List

router = APIRouter(prefix="/api/v1/alerts", tags=["Alerts"])


def _assert_device_alert_scope(device_id: int, current_user: User, db: Session):
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")

    if current_user.role.value == "user":
        if device.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")
        return

    owner = UserController.get_user_by_id(device.user_id, db)
    if owner.id == current_user.id:
        return
    if owner.role != UserRole.USER or owner.managed_by_admin_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

# ===== ADMIN ENDPOINTS =====
@router.get("/admin/all", response_model=dict)
def list_all_alerts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                    current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List all alerts (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return AlertController.list_alerts(db, skip, limit, admin_scope_id)

@router.get("/admin/critical", response_model=dict)
def list_critical_alerts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                         current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List critical alerts (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return AlertController.list_critical_alerts(db, skip, limit, admin_scope_id)

@router.get("/admin/warning", response_model=dict)
def list_warning_alerts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                        current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List warning alerts (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return AlertController.list_warning_alerts(db, skip, limit, admin_scope_id)

@router.get("/admin/unacknowledged", response_model=dict)
def list_unacknowledged_alerts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                               current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List unacknowledged alerts (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return AlertController.list_unacknowledged_alerts(db, skip, limit, admin_scope_id)

@router.get("/admin/stats/total")
def get_total_alerts(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get total alerts count"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return {"count": AlertController.get_total_alerts_count(db, admin_scope_id)}

@router.get("/admin/stats/critical")
def get_critical_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get critical alerts count"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return {"count": AlertController.get_critical_count(db, admin_scope_id)}

@router.get("/admin/stats/warning")
def get_warning_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get warning alerts count"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return {"count": AlertController.get_warning_count(db, admin_scope_id)}

@router.get("/admin/stats/unacknowledged")
def get_unacknowledged_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get unacknowledged alerts count"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return {"count": AlertController.get_unacknowledged_count(db, admin_scope_id)}

@router.post("/admin/create")
def create_alert(alert_data: AlertCreate, current_user: User = Depends(admin_only),
                 db: Session = Depends(get_db)):
    """Create alert (admin only)"""
    return AlertController.create_alert(alert_data, db)

@router.post("/admin/acknowledge-multiple")
def acknowledge_multiple(alert_ids: List[int], current_user: User = Depends(admin_only),
                         db: Session = Depends(get_db)):
    """Acknowledge multiple alerts (admin only)"""
    return AlertController.acknowledge_multiple_alerts(alert_ids, current_user.id, db)

# ===== USER ENDPOINTS =====
@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    """Get alert by ID"""
    return AlertController.get_alert(alert_id, db)

@router.get("/device/{device_id}/alerts", response_model=dict)
def get_device_alerts(device_id: int, skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                      current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get alerts for a device"""
    _assert_device_alert_scope(device_id, current_user, db)
    return AlertController.list_device_alerts(device_id, db, skip, limit)

@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    """Acknowledge an alert"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view alerts")
    return AlertController.acknowledge_alert(alert_id, current_user.id, db)

@router.post("/{alert_id}/resolve")
def resolve_alert(alert_id: int, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Resolve an alert"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view alerts")
    return AlertController.resolve_alert(alert_id, current_user.id, db)

@router.delete("/{alert_id}")
def delete_alert(alert_id: int, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """Delete an alert"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view alerts")
    return AlertController.delete_alert(alert_id, current_user.id, db)

@router.get("/my/unacknowledged", response_model=dict)
def my_unacknowledged_alerts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                             current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's unacknowledged alerts"""
    return AlertController.list_unacknowledged_alerts_for_user(current_user.id, db, skip, limit)
