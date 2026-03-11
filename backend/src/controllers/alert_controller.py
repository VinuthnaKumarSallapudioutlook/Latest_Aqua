from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from src.models import (
    User, Device, SensorReading, Alert, AlertSeverity, UserRole,
    ActivityLog, LogLevel, AuditLog
)
from src.schemas import AlertCreate, AlertUpdate
from src.utils.exceptions import NotFoundException, BadRequestException
from src.utils.aquaculture_profiles import get_profile
from src.utils.notifications import NotificationService
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class AlertController:
    MONITORED_SENSORS = [
        "temperature",
        "ph",
        "dissolved_oxygen",
        "turbidity",
        "water_level",
        "ammonia",
        "salinity",
        "nitrate",
        "orp",
    ]

    @staticmethod
    def _sync_threshold_alerts_for_devices(db: Session, device_ids: list[int]) -> None:
        if not device_ids:
            return

        devices = db.query(Device).filter(Device.id.in_(device_ids)).all()
        if not devices:
            return

        owners = {
            user.id: user
            for user in db.query(User).filter(User.id.in_([d.user_id for d in devices])).all()
        }
        device_by_id = {d.id: d for d in devices}
        device_readings = db.query(SensorReading).filter(
            SensorReading.device_id.in_(device_ids),
            SensorReading.created_at >= (datetime.utcnow() - timedelta(days=3)),
        ).order_by(desc(SensorReading.created_at)).all()

        alerts_to_create: list[Alert] = []

        for reading in device_readings:
            device = device_by_id.get(reading.device_id)
            if not device:
                continue
            owner = owners.get(device.user_id)
            if not owner:
                continue

            species = owner.aquaculture_species
            if not species:
                species = db.execute(
                    text("SELECT aquaculture_spices FROM users WHERE id = :user_id"),
                    {"user_id": owner.id},
                ).scalar()

            profile = get_profile(owner.aquaculture_type, species)
            if not profile:
                continue

            for sensor_name in AlertController.MONITORED_SENSORS:
                limits = profile.get(sensor_name)
                if not isinstance(limits, dict):
                    continue

                value = getattr(reading, sensor_name, None)
                if value is None:
                    continue

                min_limit = limits.get("min")
                max_limit = limits.get("max")

                def _exists(threshold_value: float) -> bool:
                    return db.query(Alert.id).filter(
                        Alert.device_id == reading.device_id,
                        Alert.sensor == sensor_name,
                        Alert.value == float(value),
                        Alert.threshold == float(threshold_value),
                        Alert.created_at >= reading.created_at - timedelta(seconds=1),
                        Alert.created_at <= reading.created_at + timedelta(seconds=1),
                    ).first() is not None

                if min_limit is not None and value < min_limit and not _exists(float(min_limit)):
                    alerts_to_create.append(
                        Alert(
                            device_id=reading.device_id,
                            sensor=sensor_name,
                            value=float(value),
                            threshold=float(min_limit),
                            severity=AlertSeverity.WARNING,
                            message=f"{sensor_name} low for {species or owner.aquaculture_type}: {value} < {min_limit}",
                            created_at=reading.created_at,
                        )
                    )

                if max_limit is not None and value > max_limit and not _exists(float(max_limit)):
                    alerts_to_create.append(
                        Alert(
                            device_id=reading.device_id,
                            sensor=sensor_name,
                            value=float(value),
                            threshold=float(max_limit),
                            severity=AlertSeverity.WARNING,
                            message=f"{sensor_name} high for {species or owner.aquaculture_type}: {value} > {max_limit}",
                            created_at=reading.created_at,
                        )
                    )

        if not alerts_to_create:
            return

        db.add_all(alerts_to_create)
        logger.info(f"📊 [ALERTS CREATED] {len(alerts_to_create)} new alert(s) generated from sensor readings")
        
        try:
            db.commit()
            logger.info(f"✅ [ALERTS SAVED] {len(alerts_to_create)} alert(s) successfully saved to database")
            
            # Send BATCH notifications after alerts are committed:
            # One SMS + one email per device/reading timestamp instead of one-per-alert.
            batches: dict[tuple[int, datetime], list[Alert]] = {}
            for alert in alerts_to_create:
                batches.setdefault((alert.device_id, alert.created_at), []).append(alert)

            for (device_id, created_at), batch_alerts in batches.items():
                try:
                    device = device_by_id.get(device_id)
                    if not device:
                        continue

                    owner = owners.get(device.user_id)
                    if not owner:
                        continue

                    admin = (
                        db.query(User).filter(User.id == owner.managed_by_admin_id).first()
                        if owner.managed_by_admin_id
                        else None
                    )

                    alerts_data = [
                        {
                            "sensor": a.sensor,
                            "value": a.value,
                            "threshold": a.threshold,
                            "severity": a.severity.value,
                            "message": a.message,
                        }
                        for a in batch_alerts
                    ]

                    logger.debug(
                        f"📤 [BATCH NOTIFICATION INIT] Device={device.name} Alerts={len(alerts_data)} CreatedAt={created_at}"
                    )

                    results = NotificationService.send_batch_alert_notifications(
                        alerts_data=alerts_data,
                        user_phone=owner.phone,
                        user_name=owner.name or "Farm Owner",
                        admin_email=admin.email if admin else None,
                        admin_name=admin.name if admin else "Admin",
                        device_name=device.name,
                        aquaculture_type=owner.aquaculture_type or "Unknown",
                        aquaculture_species=owner.aquaculture_species or "Unknown",
                    )

                    for alert in batch_alerts:
                        alert.sms_sent = results["sms_sent"]
                        alert.email_sent = results["email_sent"]
                        alert.sms_error = results.get("sms_error")
                        alert.email_error = results.get("email_error")
                        alert.notification_sent_at = datetime.utcnow()

                    notification_status = (
                        f"SMS: {'✅ SENT' if results['sms_sent'] else '❌ FAILED'} | "
                        f"Email: {'✅ SENT' if results['email_sent'] else '❌ FAILED'}"
                    )
                    logger.info(
                        f"📨 [BATCH NOTIFICATION STATUS] Device={device.name} Alerts={len(batch_alerts)} - {notification_status}"
                    )

                    if results.get("sms_error"):
                        logger.warning(f"   ⚠️ SMS Error: {results['sms_error']}")
                    if results.get("email_error"):
                        logger.warning(f"   ⚠️ Email Error: {results['email_error']}")

                except Exception as notify_exc:
                    logger.error(
                        f"❌ [BATCH NOTIFICATION ERROR] Failed to send notifications for device_id={device_id}: {str(notify_exc)}"
                    )
            
            # Commit notification results
            try:
                db.commit()
                logger.info(f"✅ [DB UPDATE] Notification statuses updated for all {len(alerts_to_create)} alert(s)")
            except Exception as commit_exc:
                logger.error(f"❌ [DB COMMIT ERROR] Failed to commit notification results: {str(commit_exc)}")
                    
        except IntegrityError:
            db.rollback()
            logger.error(f"❌ [DB INTEGRITY ERROR] Failed to create alerts due to database constraint violation")

    @staticmethod
    def _scoped_device_ids(db: Session, admin_id: int | None = None) -> list[int]:
        if admin_id is None:
            return [d[0] for d in db.query(Device.id).all()]

        managed_user_ids = db.query(User.id).filter(
            (User.id == admin_id) |
            ((User.role == UserRole.USER) & (User.managed_by_admin_id == admin_id))
        )
        return [d[0] for d in db.query(Device.id).filter(Device.user_id.in_(managed_user_ids)).all()]

    @staticmethod
    def _scoped_alert_query(db: Session, admin_id: int | None = None):
        query = db.query(Alert)
        if admin_id is None:
            return query

        managed_user_ids = db.query(User.id).filter(
            (User.id == admin_id) |
            ((User.role == UserRole.USER) & (User.managed_by_admin_id == admin_id))
        )
        managed_device_ids = db.query(Device.id).filter(Device.user_id.in_(managed_user_ids))
        return query.filter(Alert.device_id.in_(managed_device_ids))

    @staticmethod
    def _alert_to_dict(alert: Alert, db: Session):
        device = db.query(Device).filter(Device.id == alert.device_id).first()
        owner = db.query(User).filter(User.id == device.user_id).first() if device else None
        admin = db.query(User).filter(User.id == owner.managed_by_admin_id).first() if owner and owner.managed_by_admin_id else None

        notification_status = None
        if alert.sms_sent or alert.email_sent or alert.sms_error or alert.email_error:
            notification_status = {
                "sms_sent": alert.sms_sent,
                "email_sent": alert.email_sent,
                "sms_error": alert.sms_error,
                "email_error": alert.email_error,
                "sent_at": alert.notification_sent_at,
            }

        return {
            "id": alert.id,
            "device_id": alert.device_id,
            "sensor": alert.sensor,
            "value": alert.value,
            "threshold": alert.threshold,
            "severity": alert.severity.value if alert.severity else None,
            "message": alert.message,
            "is_acknowledged": alert.is_acknowledged,
            "created_at": alert.created_at,
            "resolved_at": alert.resolved_at,
            "notification_status": notification_status,
            "recipient_context": {
                "device_owner_user_id": owner.id if owner else None,
                "device_owner_name": owner.name if owner else None,
                "user_sms_phone": owner.phone if owner else None,
                "user_sms_status": "sent" if alert.sms_sent else ("failed" if alert.sms_error else "pending"),
                "registered_admin_id": admin.id if admin else None,
                "registered_admin_name": admin.name if admin else None,
                "admin_email": admin.email if admin else None,
                "admin_email_status": "sent" if alert.email_sent else ("failed" if alert.email_error else "pending"),
            },
        }
    
    @staticmethod
    def create_alert(alert_data: AlertCreate, db: Session) -> Alert:
        device = db.query(Device).filter(Device.id == alert_data.device_id).first()
        if not device:
            raise NotFoundException(f"Device {alert_data.device_id} not found")

        # Map schema enum to model enum by enum member name for DB enum compatibility.
        severity = AlertSeverity[alert_data.severity.name]
        new_alert = Alert(
            device_id=alert_data.device_id,
            sensor=alert_data.sensor,
            value=alert_data.value,
            threshold=alert_data.threshold,
            severity=severity,
            message=alert_data.message
        )
        logger.info(f"🔧 [MANUAL ALERT] Creating alert: {alert_data.sensor} on {device.name} (Value: {alert_data.value}, Threshold: {alert_data.threshold})")
        
        db.add(new_alert)
        try:
            db.commit()
            db.refresh(new_alert)
            logger.info(f"✅ [MANUAL ALERT SAVED] Alert #{new_alert.id} successfully created")
            
            # Send notifications after alert is created
            try:
                owner = db.query(User).filter(User.id == device.user_id).first()
                if owner:
                    admin = db.query(User).filter(User.id == owner.managed_by_admin_id).first() if owner.managed_by_admin_id else None
                    
                    logger.debug(f"📤 [MANUAL ALERT NOTIFICATION] Alert #{new_alert.id}: {new_alert.sensor} on {device.name}")
                    
                    results = NotificationService.send_alert_notifications(
                        device_name=device.name,
                        sensor_name=new_alert.sensor,
                        current_value=new_alert.value,
                        threshold_value=new_alert.threshold,
                        severity=new_alert.severity.value,
                        user_phone=owner.phone,
                        user_name=owner.name or "Farm Owner",
                        admin_email=admin.email if admin else None,
                        admin_name=admin.name if admin else "Admin",
                        aquaculture_type=owner.aquaculture_type or "Unknown",
                        aquaculture_species=owner.aquaculture_species or "Unknown",
                    )
                    
                    # Store notification results
                    new_alert.sms_sent = results["sms_sent"]
                    new_alert.email_sent = results["email_sent"]
                    new_alert.sms_error = results.get("sms_error")
                    new_alert.email_error = results.get("email_error")
                    new_alert.notification_sent_at = datetime.utcnow()
                    db.commit()
                    db.refresh(new_alert)
                    
                    # Log final notification status
                    notification_status = f"SMS: {'✅ SENT' if results['sms_sent'] else '❌ FAILED'} | Email: {'✅ SENT' if results['email_sent'] else '❌ FAILED'}"
                    logger.info(f"✅ [MANUAL ALERT NOTIFICATIONS] Alert #{new_alert.id} - {notification_status}")
            except Exception as notify_exc:
                logger.error(f"❌ [MANUAL ALERT NOTIFICATION ERROR] Failed to send notifications for alert {new_alert.id}: {str(notify_exc)}")
            
            return new_alert
            
        except IntegrityError:
            db.rollback()
            logger.error(f"❌ [ALERT CREATION ERROR] Invalid alert data - database constraint violation")
            raise BadRequestException("Invalid alert data.")
        except SQLAlchemyError as exc:
            db.rollback()
            detail = str(getattr(exc, "orig", exc))
            logger.error(f"❌ [ALERT CREATION ERROR] Database error: {detail}")
            raise BadRequestException(f"Database error while creating alert: {detail}")
    
    @staticmethod
    def get_alert(alert_id: int, db: Session) -> Alert:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            raise NotFoundException(f"Alert {alert_id} not found")
        return alert
    
    @staticmethod
    def list_alerts(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None):
        AlertController._sync_threshold_alerts_for_devices(db, AlertController._scoped_device_ids(db, admin_id))

        query = AlertController._scoped_alert_query(db, admin_id)
        alerts = query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Alert.id)).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }
    
    @staticmethod
    def list_device_alerts(device_id: int, db: Session, skip: int = 0, limit: int = 10):
        AlertController._sync_threshold_alerts_for_devices(db, [device_id])

        alerts = db.query(Alert).filter(
            Alert.device_id == device_id
        ).order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(Alert.id)).filter(Alert.device_id == device_id).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }
    
    @staticmethod
    def list_unacknowledged_alerts(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None):
        AlertController._sync_threshold_alerts_for_devices(db, AlertController._scoped_device_ids(db, admin_id))

        query = AlertController._scoped_alert_query(db, admin_id)
        alerts = query.filter(
            Alert.is_acknowledged == False
        ).order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Alert.id)).filter(Alert.is_acknowledged == False).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }
    
    @staticmethod
    def list_critical_alerts(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None):
        AlertController._sync_threshold_alerts_for_devices(db, AlertController._scoped_device_ids(db, admin_id))

        query = AlertController._scoped_alert_query(db, admin_id)
        alerts = query.filter(
            Alert.severity == AlertSeverity.CRITICAL
        ).order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Alert.id)).filter(Alert.severity == AlertSeverity.CRITICAL).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }
    
    @staticmethod
    def list_warning_alerts(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None):
        AlertController._sync_threshold_alerts_for_devices(db, AlertController._scoped_device_ids(db, admin_id))

        query = AlertController._scoped_alert_query(db, admin_id)
        alerts = query.filter(
            Alert.severity == AlertSeverity.WARNING
        ).order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Alert.id)).filter(Alert.severity == AlertSeverity.WARNING).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }

    @staticmethod
    def list_unacknowledged_alerts_for_user(user_id: int, db: Session, skip: int = 0, limit: int = 10):
        user_device_ids = db.query(Device.id).filter(Device.user_id == user_id)
        AlertController._sync_threshold_alerts_for_devices(db, [d[0] for d in user_device_ids.all()])
        user_device_ids = db.query(Device.id).filter(Device.user_id == user_id)
        query = db.query(Alert).filter(Alert.device_id.in_(user_device_ids), Alert.is_acknowledged == False)
        alerts = query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Alert.id)).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [AlertController._alert_to_dict(a, db) for a in alerts],
        }
    
    @staticmethod
    def acknowledge_alert(alert_id: int, user_id: int, db: Session) -> Alert:
        alert = AlertController.get_alert(alert_id, db)
        alert.is_acknowledged = True
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.utcnow()
        db.commit()
        db.refresh(alert)
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="acknowledged",
            resource="alert",
            resource_id=alert_id,
            level=LogLevel.INFO,
            details=f"Acknowledged alert {alert_id}"
        )
        db.add(activity)
        db.commit()
        
        return alert
    
    @staticmethod
    def acknowledge_multiple_alerts(alert_ids: list, user_id: int, db: Session):
        alerts = db.query(Alert).filter(Alert.id.in_(alert_ids)).all()
        for alert in alerts:
            alert.is_acknowledged = True
            alert.acknowledged_by = user_id
            alert.acknowledged_at = datetime.utcnow()
        
        db.commit()
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="acknowledged_multiple",
            resource="alert",
            level=LogLevel.INFO,
            details=f"Acknowledged {len(alerts)} alerts"
        )
        db.add(activity)
        db.commit()
        
        return {"message": f"Acknowledged {len(alerts)} alerts"}
    
    @staticmethod
    def resolve_alert(alert_id: int, user_id: int, db: Session) -> Alert:
        alert = AlertController.get_alert(alert_id, db)
        alert.resolved_at = datetime.utcnow()
        db.commit()
        db.refresh(alert)
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="resolved",
            resource="alert",
            resource_id=alert_id,
            level=LogLevel.INFO,
            details=f"Resolved alert {alert_id}"
        )
        db.add(activity)
        db.commit()
        
        return alert
    
    @staticmethod
    def delete_alert(alert_id: int, user_id: int, db: Session):
        alert = AlertController.get_alert(alert_id, db)
        db.delete(alert)
        db.commit()
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="deleted",
            resource="alert",
            resource_id=alert_id,
            level=LogLevel.WARNING,
            details=f"Deleted alert {alert_id}"
        )
        db.add(activity)
        db.commit()
        
        return {"message": "Alert deleted successfully"}
    
    @staticmethod
    def get_unacknowledged_count(db: Session, admin_id: int | None = None):
        query = AlertController._scoped_alert_query(db, admin_id)
        count = query.with_entities(func.count(Alert.id)).filter(Alert.is_acknowledged == False).scalar()
        return count
    
    @staticmethod
    def get_critical_count(db: Session, admin_id: int | None = None):
        query = AlertController._scoped_alert_query(db, admin_id)
        count = query.with_entities(func.count(Alert.id)).filter(Alert.severity == AlertSeverity.CRITICAL).scalar()
        return count
    
    @staticmethod
    def get_warning_count(db: Session, admin_id: int | None = None):
        query = AlertController._scoped_alert_query(db, admin_id)
        count = query.with_entities(func.count(Alert.id)).filter(Alert.severity == AlertSeverity.WARNING).scalar()
        return count
    
    @staticmethod
    def get_total_alerts_count(db: Session, admin_id: int | None = None):
        query = AlertController._scoped_alert_query(db, admin_id)
        count = query.with_entities(func.count(Alert.id)).scalar()
        return count
    
    @staticmethod
    def filter_alerts_by_date_range(db: Session, start_date: datetime, end_date: datetime):
        alerts = db.query(Alert).filter(
            and_(Alert.created_at >= start_date, Alert.created_at <= end_date)
        ).order_by(desc(Alert.created_at)).all()
        return alerts
    
    @staticmethod
    def filter_alerts_by_sensor(db: Session, sensor: str):
        alerts = db.query(Alert).filter(Alert.sensor == sensor).order_by(desc(Alert.created_at)).all()
        return alerts
