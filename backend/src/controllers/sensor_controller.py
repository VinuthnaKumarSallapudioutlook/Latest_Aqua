from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, text
from sqlalchemy.exc import IntegrityError
from src.models import SensorReading, Device, Alert, AlertSeverity, User
from src.schemas import SensorReadingCreate
from src.utils.exceptions import NotFoundException, BadRequestException
from src.utils.aquaculture_profiles import get_all_profiles, get_profile
from src.utils.notifications import NotificationService
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class SensorController:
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
    
    # Severity thresholds - how far value exceeds limit determines severity
    SEVERITY_CRITICAL_FACTOR = 1.5  # 50% beyond limit = CRITICAL
    SEVERITY_WARNING_FACTOR = 1.0   # At or beyond limit = WARNING

    @staticmethod
    def _reading_to_dict(reading: SensorReading):
        return {
            "id": reading.id,
            "device_id": reading.device_id,
            "temperature": reading.temperature,
            "ph": reading.ph,
            "dissolved_oxygen": reading.dissolved_oxygen,
            "turbidity": reading.turbidity,
            "water_level": reading.water_level,
            "ammonia": reading.ammonia,
            "salinity": reading.salinity,
            "nitrate": reading.nitrate,
            "orp": reading.orp,
            "created_at": reading.created_at,
        }
    
    @staticmethod
    def create_reading(reading_data: SensorReadingCreate, db: Session) -> SensorReading:
        """
        Create a new sensor reading and automatically generate alerts based on thresholds.
        
        Flow:
        1. Validate device exists
        2. Create sensor reading record
        3. Get device owner's aquaculture profile
        4. Compare values against thresholds
        5. Generate alerts if needed
        """
        device = db.query(Device).filter(Device.id == reading_data.device_id).first()
        if not device:
            raise NotFoundException(f"Device {reading_data.device_id} not found")

        # Create the sensor reading
        new_reading = SensorReading(
            device_id=reading_data.device_id,
            temperature=reading_data.temperature,
            ph=reading_data.ph,
            dissolved_oxygen=reading_data.dissolved_oxygen,
            turbidity=reading_data.turbidity,
            water_level=reading_data.water_level,
            ammonia=reading_data.ammonia,
            salinity=reading_data.salinity,
            nitrate=reading_data.nitrate,
            orp=reading_data.orp
        )
        
        db.add(new_reading)
        try:
            db.commit()
            db.refresh(new_reading)
        except IntegrityError:
            db.rollback()
            raise BadRequestException("Invalid sensor reading data.")
        
        # Generate alerts for this reading
        try:
            SensorController._create_threshold_alerts_for_reading(new_reading, device, db)
        except Exception as e:
            logger.error(f"Error generating alerts for reading {new_reading.id}: {str(e)}")
            # Don't fail the reading creation if alert generation fails
        
        return new_reading

    @staticmethod
    def _create_threshold_alerts_for_reading(reading: SensorReading, device: Device, db: Session) -> None:
        """
        Create threshold-based alerts for a sensor reading.
        
        Alert Severity Logic:
        - CRITICAL: Value exceeds threshold by 50%+ (severity_critical_factor)
        - WARNING: Value exceeds threshold (severity_warning_factor)
        - INFO: Near threshold but not yet critical
        """
        # Step 1: Get device owner
        owner = db.query(User).filter(User.id == device.user_id).first()
        if not owner:
            logger.warning(f"Device {device.id} has no owner")
            return

        # Step 2: Get aquaculture profile
        species = owner.aquaculture_species
        if not species:
            # Backward compatibility for legacy misspelled DB column
            species = db.execute(
                text("SELECT aquaculture_spices FROM users WHERE id = :user_id"),
                {"user_id": owner.id},
            ).scalar()

        if not species:
            logger.warning(f"User {owner.id} has no aquaculture species configured")
            return

        profile = get_profile(owner.aquaculture_type, species)
        if not profile:
            logger.warning(
                f"No profile found for type={owner.aquaculture_type}, species={species}"
            )
            return

        logger.info(
            f"Processing reading {reading.id} for device {device.id} (user={owner.id}) - "
            f"Type: {owner.aquaculture_type}, Species: {species}"
        )

        # Step 3: Check each sensor against thresholds
        alerts_to_create: list[Alert] = []
        
        for sensor_name in SensorController.MONITORED_SENSORS:
            sensor_limits = profile.get(sensor_name)
            if not isinstance(sensor_limits, dict):
                continue

            value = getattr(reading, sensor_name, None)
            if value is None:
                continue

            min_limit = sensor_limits.get("min")
            max_limit = sensor_limits.get("max")

            logger.debug(
                f"  {sensor_name}: value={value}, min={min_limit}, max={max_limit}"
            )

            # LOW VALUE ALERT
            if min_limit is not None and value < min_limit:
                diff_percentage = ((min_limit - value) / min_limit) * 100 if min_limit != 0 else 0
                
                # Determine severity based on how far below minimum
                if diff_percentage >= (SensorController.SEVERITY_CRITICAL_FACTOR - 1) * 100:
                    severity = AlertSeverity.CRITICAL
                else:
                    severity = AlertSeverity.WARNING

                alert = Alert(
                    device_id=reading.device_id,
                    sensor=sensor_name,
                    value=float(value),
                    threshold=float(min_limit),
                    severity=severity,
                    message=f"{sensor_name} is LOW for {species}: {value} < {min_limit} "
                           f"(diff: {diff_percentage:.1f}%)",
                )
                alerts_to_create.append(alert)
                logger.info(f"    Alert created: {sensor_name} LOW - {alert.message}")

            # HIGH VALUE ALERT
            if max_limit is not None and value > max_limit:
                diff_percentage = ((value - max_limit) / max_limit) * 100 if max_limit != 0 else 0
                
                # Determine severity based on how far above maximum
                if diff_percentage >= (SensorController.SEVERITY_CRITICAL_FACTOR - 1) * 100:
                    severity = AlertSeverity.CRITICAL
                else:
                    severity = AlertSeverity.WARNING

                alert = Alert(
                    device_id=reading.device_id,
                    sensor=sensor_name,
                    value=float(value),
                    threshold=float(max_limit),
                    severity=severity,
                    message=f"{sensor_name} is HIGH for {species}: {value} > {max_limit} "
                           f"(diff: {diff_percentage:.1f}%)",
                )
                alerts_to_create.append(alert)
                logger.info(f"    Alert created: {sensor_name} HIGH - {alert.message}")

        # Step 4: Save alerts to database
        if not alerts_to_create:
            logger.info(f"No alerts needed for reading {reading.id}")
            return

        logger.info(f"📊 [SENSOR ALERTS] Creating {len(alerts_to_create)} alerts for reading {reading.id}")
        db.add_all(alerts_to_create)
        try:
            db.commit()
            logger.info(f"✅ [SENSOR ALERTS SAVED] {len(alerts_to_create)} alerts successfully saved to database")
            
            # Send BATCH notifications for all alerts at once
            admin = db.query(User).filter(User.id == owner.managed_by_admin_id).first() if owner.managed_by_admin_id else None
            
            try:
                logger.debug(f"📤 [BATCH NOTIFICATION] Preparing to send {len(alerts_to_create)} alerts as batch")
                
                # Prepare alert data for batch notification
                alerts_data = [
                    {
                        "sensor": alert.sensor,
                        "value": alert.value,
                        "threshold": alert.threshold,
                        "severity": alert.severity.value,
                        "message": alert.message
                    }
                    for alert in alerts_to_create
                ]
                
                # Send batch notification (ONE SMS + ONE EMAIL for all alerts)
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
                
                # Update ALL alerts with same notification status (they were sent together)
                for alert in alerts_to_create:
                    alert.sms_sent = results["sms_sent"]
                    alert.email_sent = results["email_sent"]
                    alert.sms_error = results.get("sms_error")
                    alert.email_error = results.get("email_error")
                    alert.notification_sent_at = datetime.utcnow()
                
                # Log batch result
                notification_status = f"SMS: {'✅ SENT' if results['sms_sent'] else '❌ FAILED'} | Email: {'✅ SENT' if results['email_sent'] else '❌ FAILED'}"
                logger.info(f"📨 [SENSOR BATCH NOTIFICATION] {len(alerts_to_create)} alert(s) - {notification_status}")
                
                if results.get("sms_error"):
                    logger.warning(f"   ⚠️ SMS Error: {results['sms_error']}")
                if results.get("email_error"):
                    logger.warning(f"   ⚠️ Email Error: {results['email_error']}")
                        
            except Exception as notify_exc:
                logger.error(f"❌ [SENSOR BATCH NOTIFICATION ERROR] Failed to send batch notifications: {str(notify_exc)}")
            
            # Commit notification status
            try:
                db.commit()
                logger.info(f"✅ [SENSOR BATCH COMMITTED] Batch notification status updated for all {len(alerts_to_create)} alert(s)")
            except Exception as commit_exc:
                logger.error(f"❌ [SENSOR BATCH COMMIT ERROR] Failed to commit batch notification results: {str(commit_exc)}")
                
        except IntegrityError as e:
            db.rollback()
            logger.error(f"❌ [SENSOR ALERTS DB ERROR] Database error while creating alerts: {str(e)}")

    
    @staticmethod
    def get_reading(reading_id: int, db: Session) -> SensorReading:
        reading = db.query(SensorReading).filter(SensorReading.id == reading_id).first()
        if not reading:
            raise NotFoundException(f"Reading {reading_id} not found")
        return reading
    
    @staticmethod
    def get_latest_reading(device_id: int, db: Session):
        reading = db.query(SensorReading).filter(
            SensorReading.device_id == device_id
        ).order_by(desc(SensorReading.created_at)).first()
        return SensorController._reading_to_dict(reading) if reading else None
    
    @staticmethod
    def list_device_readings(device_id: int, db: Session, skip: int = 0, limit: int = 100):
        readings = db.query(SensorReading).filter(
            SensorReading.device_id == device_id
        ).order_by(desc(SensorReading.created_at)).offset(skip).limit(limit).all()
        total = db.query(func.count(SensorReading.id)).filter(SensorReading.device_id == device_id).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [SensorController._reading_to_dict(r) for r in readings],
        }
    
    @staticmethod
    def get_readings_last_hours(device_id: int, hours: int, db: Session):
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        readings = db.query(SensorReading).filter(
            and_(
                SensorReading.device_id == device_id,
                SensorReading.created_at >= time_threshold
            )
        ).order_by(desc(SensorReading.created_at)).all()
        return [SensorController._reading_to_dict(r) for r in readings]
    
    @staticmethod
    def get_readings_last_days(device_id: int, days: int, db: Session):
        time_threshold = datetime.utcnow() - timedelta(days=days)
        readings = db.query(SensorReading).filter(
            and_(
                SensorReading.device_id == device_id,
                SensorReading.created_at >= time_threshold
            )
        ).order_by(desc(SensorReading.created_at)).all()
        return [SensorController._reading_to_dict(r) for r in readings]
    
    @staticmethod
    def get_sensor_statistics(device_id: int, sensor_name: str, db: Session, days: int = 7):
        time_threshold = datetime.utcnow() - timedelta(days=days)
        readings = db.query(SensorReading).filter(
            and_(
                SensorReading.device_id == device_id,
                SensorReading.created_at >= time_threshold
            )
        ).all()
        
        values = [getattr(r, sensor_name) for r in readings if getattr(r, sensor_name) is not None]
        
        if not values:
            return None
        
        return {
            "sensor": sensor_name,
            "avg": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
            "latest": values[0] if values else None,
            "count": len(values)
        }
    
    @staticmethod
    def get_all_sensors_statistics(device_id: int, db: Session, days: int = 7):
        sensors = SensorController.MONITORED_SENSORS
        stats = []
        
        for sensor in sensors:
            stat = SensorController.get_sensor_statistics(device_id, sensor, db, days)
            if stat:
                stats.append(stat)
        
        return stats
    
    @staticmethod
    def delete_old_readings(days: int, db: Session):
        time_threshold = datetime.utcnow() - timedelta(days=days)
        deleted = db.query(SensorReading).filter(SensorReading.created_at < time_threshold).delete()
        db.commit()
        return {"deleted": deleted}

    @staticmethod
    def get_aquaculture_profiles():
        """Get all available aquaculture type and species combinations"""
        return get_all_profiles()

    @staticmethod
    def get_aquaculture_profile(aquaculture_type: str, species: str):
        """Get thresholds for a specific aquaculture type and species"""
        return get_profile(aquaculture_type, species)
    
    @staticmethod
    def get_species_for_type(aquaculture_type: str):
        """Get all species available for a given aquaculture type"""
        profiles = get_all_profiles()
        from src.utils.aquaculture_profiles import _normalize
        normalized_type = _normalize(aquaculture_type)
        
        if normalized_type not in profiles:
            # Try singular/plural variations
            if normalized_type.endswith("s"):
                normalized_type = normalized_type[:-1]
            else:
                normalized_type = f"{normalized_type}s"
        
        species_dict = profiles.get(normalized_type, {})
        return {
            "type": aquaculture_type,
            "species_count": len(species_dict),
            "species": sorted(species_dict.keys())
        }
    
    @staticmethod
    def validate_aquaculture_config(aquaculture_type: str, species: str) -> dict:
        """Validate if an aquaculture type/species combination is valid"""
        profile = get_profile(aquaculture_type, species)
        
        return {
            "is_valid": profile is not None,
            "type": aquaculture_type,
            "species": species,
            "profile_found": profile is not None,
            "thresholds": profile if profile else None,
            "monitored_sensors": list(profile.keys()) if profile else []
        }
