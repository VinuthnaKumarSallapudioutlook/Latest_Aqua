from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_
from src.models import ActivityLog, AuditLog, LogLevel
from src.schemas import ActivityLogCreate
from datetime import datetime, timedelta

class LogController:

    @staticmethod
    def _activity_to_dict(log: ActivityLog):
        return {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "resource": log.resource,
            "resource_id": log.resource_id,
            "level": log.level.value if log.level else None,
            "details": log.details,
            "ip_address": log.ip_address,
            "user_agent": log.user_agent,
            "created_at": log.created_at,
        }

    @staticmethod
    def _audit_to_dict(log: AuditLog):
        return {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "changes": log.changes,
            "timestamp": log.timestamp,
        }
    
    @staticmethod
    def log_activity(user_id: int, action: str, resource: str, resource_id: int = None, 
                    level: LogLevel = LogLevel.INFO, details: str = None, db: Session = None):
        if db is None:
            return
        
        log = ActivityLog(
            user_id=user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            level=level,
            details=details
        )
        db.add(log)
        db.commit()
        return log
    
    @staticmethod
    def create_audit_log(user_id: int, action: str, entity_type: str, entity_id: int, 
                        changes: str = None, db: Session = None):
        if db is None:
            return
        
        log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes
        )
        db.add(log)
        db.commit()
        return log
    
    @staticmethod
    def get_activity_log(log_id: int, db: Session):
        log = db.query(ActivityLog).filter(ActivityLog.id == log_id).first()
        return log
    
    @staticmethod
    def list_activity_logs(db: Session, skip: int = 0, limit: int = 100):
        logs = db.query(ActivityLog).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_user_activity_logs(user_id: int, db: Session, skip: int = 0, limit: int = 50):
        logs = db.query(ActivityLog).filter(
            ActivityLog.user_id == user_id
        ).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.user_id == user_id).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_audit_logs(db: Session, skip: int = 0, limit: int = 100):
        logs = db.query(AuditLog).order_by(desc(AuditLog.timestamp)).offset(skip).limit(limit).all()
        total = db.query(func.count(AuditLog.id)).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._audit_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_entity_audit_logs(entity_type: str, entity_id: int, db: Session):
        logs = db.query(AuditLog).filter(
            and_(AuditLog.entity_type == entity_type, AuditLog.entity_id == entity_id)
        ).order_by(desc(AuditLog.timestamp)).all()
        return [LogController._audit_to_dict(l) for l in logs]
    
    @staticmethod
    def list_logs_by_action(action: str, db: Session, skip: int = 0, limit: int = 50):
        logs = db.query(ActivityLog).filter(
            ActivityLog.action == action
        ).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.action == action).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_logs_by_level(level: LogLevel, db: Session, skip: int = 0, limit: int = 50):
        logs = db.query(ActivityLog).filter(
            ActivityLog.level == level
        ).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.level == level).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_logs_by_date_range(start_date: datetime, end_date: datetime, db: Session):
        logs = db.query(ActivityLog).filter(
            and_(ActivityLog.created_at >= start_date, ActivityLog.created_at <= end_date)
        ).order_by(desc(ActivityLog.created_at)).all()
        return logs
    
    @staticmethod
    def delete_old_logs(days: int, db: Session):
        time_threshold = datetime.utcnow() - timedelta(days=days)
        deleted = db.query(ActivityLog).filter(ActivityLog.created_at < time_threshold).delete()
        db.commit()
        return {"deleted": deleted}
    
    @staticmethod
    def delete_old_audit_logs(days: int, db: Session):
        time_threshold = datetime.utcnow() - timedelta(days=days)
        deleted = db.query(AuditLog).filter(AuditLog.timestamp < time_threshold).delete()
        db.commit()
        return {"deleted": deleted}
    
    @staticmethod
    def export_logs(db: Session):
        logs = db.query(ActivityLog).order_by(desc(ActivityLog.created_at)).all()
        return logs
    
    @staticmethod
    def list_error_logs(db: Session, skip: int = 0, limit: int = 50):
        logs = db.query(ActivityLog).filter(
            ActivityLog.level == LogLevel.ERROR
        ).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.level == LogLevel.ERROR).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
    
    @staticmethod
    def list_warning_logs(db: Session, skip: int = 0, limit: int = 50):
        logs = db.query(ActivityLog).filter(
            ActivityLog.level == LogLevel.WARNING
        ).order_by(desc(ActivityLog.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.level == LogLevel.WARNING).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [LogController._activity_to_dict(l) for l in logs],
        }
