from sqlalchemy.orm import Session
from sqlalchemy import func
from src.models import User, UserStatus, Device, Alert
from src.utils.exceptions import NotFoundException
from datetime import datetime, timedelta

class AdminController:
    
    @staticmethod
    def get_system_overview(db: Session):
        from src.controllers.analytics_controller import AnalyticsController
        return AnalyticsController.get_dashboard_stats(db)
    
    @staticmethod
    def get_database_stats(db: Session):
        users_count = db.query(func.count(User.id)).scalar() or 0
        devices_count = db.query(func.count(Device.id)).scalar() or 0
        alerts_count = db.query(func.count(Alert.id)).scalar() or 0
        
        return {
            "users": users_count,
            "devices": devices_count,
            "alerts": alerts_count
        }
    
    @staticmethod
    def get_user_management_stats(db: Session):
        total = db.query(func.count(User.id)).scalar() or 0
        active = db.query(func.count(User.id)).filter(
            User.status == UserStatus.ACTIVE
        ).scalar() or 0
        inactive = db.query(func.count(User.id)).filter(
            User.status == UserStatus.INACTIVE
        ).scalar() or 0
        suspended = db.query(func.count(User.id)).filter(
            User.status == UserStatus.SUSPENDED
        ).scalar() or 0
        
        return {
            "total": total,
            "active": active,
            "inactive": inactive,
            "suspended": suspended
        }
    
    @staticmethod
    def cleanup_database(db: Session, days_back: int = 30):
        time_threshold = datetime.utcnow() - timedelta(days=days_back)
        
        from src.controllers.log_controller import LogController
        deleted_logs = LogController.delete_old_logs(days_back, db)
        
        return {
            "message": f"Cleaned up data older than {days_back} days",
            "deleted_logs": deleted_logs.get("deleted", 0)
        }
    
    @staticmethod
    def get_active_sessions(db: Session):
        from src.models import User
        users = db.query(User).filter(User.last_login.isnot(None)).all()
        return users
    
    @staticmethod
    def generate_report(db: Session, report_type: str):
        from src.controllers.analytics_controller import AnalyticsController
        
        if report_type == "dashboard":
            return AnalyticsController.get_dashboard_stats(db)
        elif report_type == "system_health":
            return AnalyticsController.get_system_health(db)
        elif report_type == "alerts_trend":
            return AnalyticsController.get_alerts_trend(db)
        else:
            raise NotFoundException(f"Report type {report_type} not found")

# Models init file
from src.models import *
