from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, DeviceStatus, UserRole
from src.schemas import DeviceCreate, DeviceUpdate, DeviceResponse
from src.controllers.device_controller import DeviceController
from src.controllers.user_controller import UserController
from src.utils.decorators import get_current_user, admin_only, admin_or_manager
from typing import Optional

router = APIRouter(prefix="/api/v1/devices", tags=["Devices"])


def _assert_admin_can_access_device_owner(current_user: User, owner_user_id: int, db: Session):
    if current_user.role.value != "admin":
        return
    owner = UserController.get_user_by_id(owner_user_id, db)
    if owner.id == current_user.id:
        return
    if owner.role != UserRole.USER or owner.managed_by_admin_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this device")

# ===== ADMIN ENDPOINTS =====
@router.get("/admin/all", response_model=dict)
def list_all_devices(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                      current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """List all devices (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return DeviceController.list_devices(db, skip, limit, admin_scope_id)

@router.get("/admin/online-count")
def get_online_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get count of online devices (admin/manager)"""
    return {"count": DeviceController.get_online_devices_count(db)}

@router.get("/admin/offline-count")
def get_offline_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get count of offline devices (admin/manager)"""
    return {"count": DeviceController.get_offline_devices_count(db)}

@router.get("/admin/warning-count")
def get_warning_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get count of warning devices (admin/manager)"""
    return {"count": DeviceController.get_warning_devices_count(db)}

@router.get("/admin/total-count")
def get_total_count(current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Get total count of devices (admin/manager)"""
    return {"count": DeviceController.get_total_devices_count(db)}

@router.post("/admin/create", response_model=DeviceResponse)
def create_device_admin(device_data: DeviceCreate, user_id: int,
                        current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Create device for a user (admin only)"""
    target_user = UserController.get_user_by_id(user_id, db)
    if target_user.role != UserRole.USER:
        raise HTTPException(status_code=400, detail="Devices can only be assigned to users")
    if target_user.managed_by_admin_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to assign device to this user")
    return DeviceController.create_device(device_data, user_id, db)

@router.get("/admin/search")
def search_devices(q: str = Query(...), current_user: User = Depends(admin_or_manager), db: Session = Depends(get_db)):
    """Search devices (admin/manager)"""
    admin_scope_id = current_user.id if current_user.role.value == "admin" else None
    return DeviceController.search_devices(db, q, admin_scope_id)

# ===== USER ENDPOINTS =====
@router.post("/", response_model=DeviceResponse)
def create_device(device_data: DeviceCreate, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Create a new device"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    return DeviceController.create_device(device_data, current_user.id, db)

@router.get("/", response_model=dict)
def list_user_devices(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
                      current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List user's devices"""
    return DeviceController.list_user_devices(current_user.id, db, skip, limit)

@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(device_id: int, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """Get device details"""
    device = DeviceController.get_device(device_id, db)
    
    # Verify ownership
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this device")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    return device

@router.patch("/{device_id}", response_model=DeviceResponse)
def update_device(device_id: int, update_data: DeviceUpdate,
                  current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update device"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this device")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    return DeviceController.update_device(device_id, update_data, db)

@router.delete("/{device_id}")
def delete_device(device_id: int, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Delete device"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this device")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    return DeviceController.delete_device(device_id, current_user.id, db)

@router.post("/{device_id}/activate")
def activate_device(device_id: int, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Activate device"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    return DeviceController.activate_device(device_id, db)

@router.post("/{device_id}/deactivate")
def deactivate_device(device_id: int, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    """Deactivate device"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    return DeviceController.deactivate_device(device_id, db)

@router.post("/{device_id}/status/{status}")
def update_device_status(device_id: int, status: str,
                         current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update device status"""
    if current_user.role.value == "manager":
        raise HTTPException(status_code=403, detail="Managers can only view devices")
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    try:
        device_status = DeviceStatus(status)
        return DeviceController.update_device_status(device_id, device_status, db)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

@router.get("/{device_id}/latest-reading")
def get_latest_reading(device_id: int, current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    """Get device's latest sensor reading"""
    device = DeviceController.get_device(device_id, db)
    
    if current_user.role.value == "user" and device.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    _assert_admin_can_access_device_owner(current_user, device.user_id, db)
    
    reading = DeviceController.get_latest_reading(device_id, db)
    return reading if reading else {"message": "No readings yet"}
