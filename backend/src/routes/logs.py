from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User, LogLevel
from src.controllers.log_controller import LogController
from src.utils.decorators import get_current_user, admin_only
from datetime import datetime

router = APIRouter(prefix="/api/v1/logs", tags=["Logs"])

# ===== ACTIVITY LOGS =====
@router.get("/activity", response_model=dict)
def list_activity_logs(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                       current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List all activity logs"""
    return LogController.list_activity_logs(db, skip, limit)

@router.get("/activity/user/{user_id}", response_model=dict)
def list_user_activity_logs(user_id: int, skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                            current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List activity logs for a specific user"""
    if current_user.id != user_id and current_user.role.value != "admin":
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized")
    return LogController.list_user_activity_logs(user_id, db, skip, limit)

@router.get("/activity/action/{action}", response_model=dict)
def list_logs_by_action(action: str, skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                        current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List activity logs by action type"""
    return LogController.list_logs_by_action(action, db, skip, limit)

@router.get("/activity/level/{level}", response_model=dict)
def list_logs_by_level(level: str, skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                       current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List activity logs by level"""
    try:
        log_level = LogLevel(level)
        return LogController.list_logs_by_level(log_level, db, skip, limit)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=f"Invalid log level: {level}")

@router.get("/activity/errors", response_model=dict)
def list_error_logs(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                    current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List error logs"""
    return LogController.list_error_logs(db, skip, limit)

@router.get("/activity/warnings", response_model=dict)
def list_warning_logs(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                      current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List warning logs"""
    return LogController.list_warning_logs(db, skip, limit)

# ===== AUDIT LOGS =====
@router.get("/audit", response_model=dict)
def list_audit_logs(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                    current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List all audit logs"""
    return LogController.list_audit_logs(db, skip, limit)

@router.get("/audit/entity/{entity_type}/{entity_id}")
def get_entity_audit_logs(entity_type: str, entity_id: int,
                          current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Get audit logs for a specific entity"""
    return LogController.list_entity_audit_logs(entity_type, entity_id, db)

# ===== CLEANUP =====
@router.delete("/activity/cleanup")
def cleanup_old_activity_logs(days: int = Query(90, ge=30),
                              current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Delete old activity logs"""
    return LogController.delete_old_logs(days, db)

@router.delete("/audit/cleanup")
def cleanup_old_audit_logs(days: int = Query(365, ge=30),
                           current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Delete old audit logs"""
    return LogController.delete_old_audit_logs(days, db)

@router.get("/export/activity")
def export_activity_logs(current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Export all activity logs"""
    return LogController.export_logs(db)
