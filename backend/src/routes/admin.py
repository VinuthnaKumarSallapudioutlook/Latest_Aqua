from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from src.database import get_db
from src.models import User
from src.controllers.admin_controller import AdminController
from src.utils.decorators import admin_only

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])

@router.get("/overview")
def get_system_overview(current_user: User = Depends(admin_only),
                        db: Session = Depends(get_db)):
    """Get system overview"""
    return AdminController.get_system_overview(db)

@router.get("/database-stats")
def get_database_stats(current_user: User = Depends(admin_only),
                       db: Session = Depends(get_db)):
    """Get database statistics"""
    return AdminController.get_database_stats(db)

@router.get("/user-management-stats")
def get_user_management_stats(current_user: User = Depends(admin_only),
                              db: Session = Depends(get_db)):
    """Get user management statistics"""
    return AdminController.get_user_management_stats(db)

@router.get("/active-sessions")
def get_active_sessions(current_user: User = Depends(admin_only),
                        db: Session = Depends(get_db)):
    """Get active user sessions"""
    return AdminController.get_active_sessions(db)

@router.post("/cleanup")
def cleanup_database(days_back: int = Query(30, ge=7),
                     current_user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Cleanup old data from database"""
    return AdminController.cleanup_database(db, days_back)

@router.get("/report/{report_type}")
def generate_report(report_type: str, current_user: User = Depends(admin_only),
                    db: Session = Depends(get_db)):
    """Generate system report"""
    return AdminController.generate_report(db, report_type)
