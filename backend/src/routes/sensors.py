from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, Device, UserRole
from src.schemas import SensorReadingCreate, SensorReadingResponse
from src.controllers.sensor_controller import SensorController
from src.controllers.user_controller import UserController
from src.utils.decorators import get_current_user, admin_only
from typing import Optional

router = APIRouter(prefix="/api/v1/sensors", tags=["Sensors"])


def _assert_device_scope(device_id: int, current_user: User, db: Session):
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")

    if current_user.role.value == "user":
        if device.user_id != current_user.id:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Not authorized")
        return
    if current_user.role.value == "manager":
        return

    owner = UserController.get_user_by_id(device.user_id, db)
    if owner.id == current_user.id:
        return
    if owner.role != UserRole.USER or owner.managed_by_admin_id != current_user.id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized")

@router.post("/readings", response_model=SensorReadingResponse)
def create_reading(reading_data: SensorReadingCreate, current_user: User = Depends(admin_only),
                   db: Session = Depends(get_db)):
    """Create new sensor reading"""
    return SensorController.create_reading(reading_data, db)

@router.get("/aquaculture-profiles")
def get_aquaculture_profiles(current_user: User = Depends(get_current_user)):
    """Get all supported aquaculture threshold profiles"""
    return SensorController.get_aquaculture_profiles()

@router.get("/aquaculture-profiles/{aquaculture_type}/{species}")
def get_aquaculture_profile(aquaculture_type: str, species: str, current_user: User = Depends(get_current_user)):
    """Get thresholds for one aquaculture type/species"""
    profile = SensorController.get_aquaculture_profile(aquaculture_type, species)
    if not profile:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Threshold profile not found")
    return profile

@router.get("/aquaculture-types/{aquaculture_type}/species")
def list_species_for_type(aquaculture_type: str, current_user: User = Depends(get_current_user)):
    """Get all available species for a specific aquaculture type"""
    result = SensorController.get_species_for_type(aquaculture_type)
    if result["species_count"] == 0:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"No species found for type: {aquaculture_type}")
    return result

@router.post("/validate-config")
def validate_config(
    aquaculture_type: str = Query(...),
    species: str = Query(...),
    current_user: User = Depends(get_current_user)
):
    """Validate if an aquaculture type/species configuration is supported"""
    result = SensorController.validate_aquaculture_config(aquaculture_type, species)
    return result

@router.get("/readings/{reading_id}", response_model=SensorReadingResponse)
def get_reading(reading_id: int, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    """Get sensor reading by ID"""
    return SensorController.get_reading(reading_id, db)

@router.get("/device/{device_id}/readings", response_model=dict)
def list_device_readings(device_id: int, skip: int = Query(0, ge=0), 
                         limit: int = Query(100, ge=1, le=500),
                         current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get sensor readings for a device"""
    _assert_device_scope(device_id, current_user, db)
    return SensorController.list_device_readings(device_id, db, skip, limit)

@router.get("/device/{device_id}/latest")
def get_device_latest_reading(device_id: int, current_user: User = Depends(get_current_user),
                              db: Session = Depends(get_db)):
    """Get latest reading for device"""
    _assert_device_scope(device_id, current_user, db)
    reading = SensorController.get_latest_reading(device_id, db)
    return reading if reading else {"message": "No readings yet"}

@router.get("/device/{device_id}/last-hours/{hours}")
def get_readings_last_hours(device_id: int, hours: int,
                            current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get readings from last N hours"""
    _assert_device_scope(device_id, current_user, db)
    return SensorController.get_readings_last_hours(device_id, hours, db)

@router.get("/device/{device_id}/last-days/{days}")
def get_readings_last_days(device_id: int, days: int,
                           current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get readings from last N days"""
    _assert_device_scope(device_id, current_user, db)
    return SensorController.get_readings_last_days(device_id, days, db)

@router.get("/device/{device_id}/stats/{sensor_name}")
def get_sensor_stats(device_id: int, sensor_name: str, days: int = Query(7, ge=1),
                     current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get statistics for specific sensor"""
    _assert_device_scope(device_id, current_user, db)
    return SensorController.get_sensor_statistics(device_id, sensor_name, db, days)

@router.get("/device/{device_id}/all-stats")
def get_all_stats(device_id: int, days: int = Query(7, ge=1),
                  current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get statistics for all sensors"""
    _assert_device_scope(device_id, current_user, db)
    return SensorController.get_all_sensors_statistics(device_id, db, days)

@router.delete("/cleanup")
def cleanup_old_readings(days: int = Query(365, ge=30), current_user: User = Depends(admin_only),
                         db: Session = Depends(get_db)):
    """Delete old sensor readings"""
    return SensorController.delete_old_readings(days, db)
