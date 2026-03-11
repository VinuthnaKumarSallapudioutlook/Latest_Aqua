from sqlalchemy.orm import Session
from sqlalchemy import func
from src.models import User, Device, Alert, AlertSeverity, DeviceStatus, SensorReading
from src.controllers.device_controller import DeviceController
from src.controllers.alert_controller import AlertController
from src.controllers.user_controller import UserController

class AnalyticsController:
    
    @staticmethod
    def get_dashboard_stats(db: Session):
        total_devices = db.query(func.count(Device.id)).scalar() or 0
        online = DeviceController.get_online_devices_count(db) or 0
        offline = DeviceController.get_offline_devices_count(db) or 0
        warning = DeviceController.get_warning_devices_count(db) or 0
        
        total_users = db.query(func.count(User.id)).scalar() or 0
        active_users = UserController.get_active_users_count(db) or 0
        
        total_alerts = AlertController.get_total_alerts_count(db) or 0
        critical_alerts = AlertController.get_critical_count(db) or 0
        warning_alerts = AlertController.get_warning_count(db) or 0
        unacknowledged = AlertController.get_unacknowledged_count(db) or 0
        
        return {
            "total_devices": total_devices,
            "online_devices": online,
            "offline_devices": offline,
            "warning_devices": warning,
            "total_users": total_users,
            "active_users": active_users,
            "total_alerts": total_alerts,
            "critical_alerts": critical_alerts,
            "warning_alerts": warning_alerts,
            "acknowledged_alerts": total_alerts - unacknowledged,
            "unacknowledged_alerts": unacknowledged
        }
    
    @staticmethod
    def get_device_analytics(device_id: int, db: Session):
        from src.controllers.sensor_controller import SensorController
        
        device = DeviceController.get_device(device_id, db)
        readings_count = db.query(func.count(SensorReading.id)).filter(SensorReading.device_id == device_id).scalar() or 0
        alerts_count = db.query(func.count(Alert.id)).filter(Alert.device_id == device_id).scalar() or 0
        critical = db.query(func.count(Alert.id)).filter(
            (Alert.device_id == device_id) & (Alert.severity == AlertSeverity.CRITICAL)
        ).scalar() or 0
        warning = db.query(func.count(Alert.id)).filter(
            (Alert.device_id == device_id) & (Alert.severity == AlertSeverity.WARNING)
        ).scalar() or 0
        
        latest_reading = SensorController.get_latest_reading(device_id, db)
        uptime_percentage = 100.0 if device.status == DeviceStatus.ONLINE else 0.0 if device.status == DeviceStatus.OFFLINE else 50.0
        
        return {
            "device_id": device_id,
            "device_name": device.name,
            "total_readings": readings_count,
            "total_alerts": alerts_count,
            "critical_alerts": critical,
            "warning_alerts": warning,
            "uptime_percentage": uptime_percentage,
            "latest_reading": latest_reading,
            "statistics": SensorController.get_all_sensors_statistics(device_id, db)
        }
    
    @staticmethod
    def get_user_analytics(user_id: int, db: Session):
        devices = db.query(func.count(Device.id)).filter(Device.user_id == user_id).scalar() or 0
        online = db.query(func.count(Device.id)).filter(
            (Device.user_id == user_id) & (Device.status == DeviceStatus.ONLINE)
        ).scalar() or 0
        offline = db.query(func.count(Device.id)).filter(
            (Device.user_id == user_id) & (Device.status == DeviceStatus.OFFLINE)
        ).scalar() or 0
        warning = db.query(func.count(Device.id)).filter(
            (Device.user_id == user_id) & (Device.status == DeviceStatus.WARNING)
        ).scalar() or 0
        alerts = db.query(func.count(Alert.id)).filter(Alert.device_id.in_(
            db.query(Device.id).filter(Device.user_id == user_id)
        )).scalar() or 0
        
        return {
            "user_id": user_id,
            "total_devices": devices,
            "online": online,
            "offline": offline,
            "warning": warning,
            "total_alerts": alerts
        }
    
    @staticmethod
    def get_system_health(db: Session):
        total_devices = db.query(func.count(Device.id)).scalar() or 0
        online = DeviceController.get_online_devices_count(db) or 0
        
        uptime = (online / total_devices * 100) if total_devices > 0 else 0
        
        total_alerts = AlertController.get_total_alerts_count(db) or 0
        critical = AlertController.get_critical_count(db) or 0
        
        return {
            "system_uptime": uptime,
            "total_devices": total_devices,
            "online_devices": online,
            "total_alerts": total_alerts,
            "critical_alerts": critical,
            "health_status": "healthy" if uptime > 95 else "warning" if uptime > 80 else "critical"
        }
    
    @staticmethod
    def get_alerts_trend(db: Session, days: int = 7):
        from datetime import timedelta, datetime
        
        trend = []
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days-i-1)
            start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            
            count = db.query(func.count(Alert.id)).filter(
                (Alert.created_at >= start) & (Alert.created_at < end)
            ).scalar() or 0
            
            trend.append({
                "date": date.strftime("%Y-%m-%d"),
                "count": count
            })
        
        return trend
