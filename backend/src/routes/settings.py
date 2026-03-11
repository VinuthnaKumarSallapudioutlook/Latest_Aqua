from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from src.database import get_db
from src.models import User, Device, ThresholdConfig, NotificationPreference
from src.schemas import ThresholdConfigCreate, ThresholdConfigUpdate, ThresholdConfigResponse
from src.schemas import NotificationPreferenceCreate, NotificationPreferenceUpdate, NotificationPreferenceResponse
from src.utils.decorators import get_current_user, admin_only
from datetime import datetime

router = APIRouter(prefix="/api/v1/settings", tags=["Settings"])

# ===== THRESHOLD SETTINGS =====
@router.post("/thresholds", response_model=ThresholdConfigResponse)
def create_threshold(threshold_data: ThresholdConfigCreate, current_user: User = Depends(admin_only),
                     db: Session = Depends(get_db)):
    """Create threshold configuration"""
    device = db.query(Device).filter(Device.id == threshold_data.device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {threshold_data.device_id} not found")

    new_threshold = ThresholdConfig(
        device_id=threshold_data.device_id,
        sensor_name=threshold_data.sensor_name,
        min_value=threshold_data.min_value,
        max_value=threshold_data.max_value,
        warning_value=threshold_data.warning_value,
        critical_value=threshold_data.critical_value
    )
    db.add(new_threshold)
    db.commit()
    db.refresh(new_threshold)
    return new_threshold

@router.get("/thresholds/device/{device_id}")
def get_device_thresholds(device_id: int, current_user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    """Get thresholds for a device"""
    thresholds = db.query(ThresholdConfig).filter(ThresholdConfig.device_id == device_id).all()
    return thresholds

@router.patch("/thresholds/{threshold_id}", response_model=ThresholdConfigResponse)
def update_threshold(threshold_id: int, update_data: ThresholdConfigUpdate,
                     current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Update threshold configuration"""
    threshold = db.query(ThresholdConfig).filter(ThresholdConfig.id == threshold_id).first()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")
    
    for field, value in update_data.dict(exclude_unset=True).items():
        setattr(threshold, field, value)
    
    threshold.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(threshold)
    return threshold

@router.delete("/thresholds/{threshold_id}")
def delete_threshold(threshold_id: int, current_user: User = Depends(admin_only),
                     db: Session = Depends(get_db)):
    """Delete threshold configuration"""
    threshold = db.query(ThresholdConfig).filter(ThresholdConfig.id == threshold_id).first()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")
    
    db.delete(threshold)
    db.commit()
    return {"message": "Threshold deleted successfully"}

# ===== NOTIFICATION PREFERENCES =====
@router.post("/notifications/preferences", response_model=NotificationPreferenceResponse)
def create_notification_preferences(prefs_data: NotificationPreferenceCreate,
                                    current_user: User = Depends(get_current_user),
                                    db: Session = Depends(get_db)):
    """Create or update notification preferences"""
    existing = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == current_user.id
    ).first()

    if existing:
        existing.email_alerts = prefs_data.email_alerts
        existing.critical_alerts = prefs_data.critical_alerts
        existing.warning_alerts = prefs_data.warning_alerts
        existing.daily_summary = prefs_data.daily_summary
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing

    new_prefs = NotificationPreference(
        user_id=current_user.id,
        email_alerts=prefs_data.email_alerts,
        critical_alerts=prefs_data.critical_alerts,
        warning_alerts=prefs_data.warning_alerts,
        daily_summary=prefs_data.daily_summary
    )
    db.add(new_prefs)
    db.commit()
    db.refresh(new_prefs)
    return new_prefs

@router.get("/notifications/preferences", response_model=NotificationPreferenceResponse)
def get_notification_preferences(current_user: User = Depends(get_current_user),
                                 db: Session = Depends(get_db)):
    """Get notification preferences"""
    prefs = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == current_user.id
    ).first()
    
    if not prefs:
        # Create default preferences
        prefs = NotificationPreference(
            user_id=current_user.id,
            email_alerts=True,
            critical_alerts=True,
            warning_alerts=True,
            daily_summary=False
        )
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    
    return prefs

@router.patch("/notifications/preferences", response_model=NotificationPreferenceResponse)
def update_notification_preferences(update_data: NotificationPreferenceUpdate,
                                    current_user: User = Depends(get_current_user),
                                    db: Session = Depends(get_db)):
    """Update notification preferences"""
    prefs = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == current_user.id
    ).first()
    
    if not prefs:
        prefs = NotificationPreference(user_id=current_user.id)
        db.add(prefs)
    
    for field, value in update_data.dict(exclude_unset=True).items():
        setattr(prefs, field, value)
    
    prefs.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(prefs)
    return prefs

# ===== SYSTEM SETTINGS =====
@router.get("/system/info")
def get_system_info(current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Get system information"""
    return {
        "users": db.query(func.count(User.id)).scalar() or 0,
        "database": "PostgreSQL",
        "version": "1.0.0",
        "api_version": "v1"
    }
