from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from sqlalchemy.exc import IntegrityError
from src.models import Device, DeviceStatus, SensorReading, ActivityLog, LogLevel, User, UserRole
from src.schemas import DeviceCreate, DeviceUpdate
from src.utils.exceptions import NotFoundException, ConflictException, BadRequestException
from datetime import datetime

class DeviceController:

    @staticmethod
    def _device_to_dict(device: Device):
        return {
            "id": device.id,
            "device_code": device.device_code,
            "name": device.name,
            "location": device.location,
            "status": device.status.value if device.status else None,
            "user_id": device.user_id,
            "last_active": device.last_active,
            "created_at": device.created_at,
            "updated_at": device.updated_at,
            "is_active": device.is_active,
            "description": device.description,
            "serial_number": device.serial_number,
            "firmware_version": device.firmware_version,
        }
    
    @staticmethod
    def create_device(device_data: DeviceCreate, user_id: int, db: Session) -> Device:
        owner = db.query(User).filter(User.id == user_id).first()
        if not owner:
            raise NotFoundException(f"User {user_id} not found")

        # Check if device code already exists
        existing = db.query(Device).filter(Device.device_code == device_data.device_code).first()
        if existing:
            raise ConflictException(f"Device code {device_data.device_code} already exists")
        
        new_device = Device(
            device_code=device_data.device_code,
            name=device_data.name,
            location=device_data.location,
            user_id=user_id,
            serial_number=device_data.serial_number,
            description=device_data.description,
            status=DeviceStatus.OFFLINE
        )
        db.add(new_device)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise BadRequestException("Invalid device data. Check user_id and serial_number uniqueness.")
        db.refresh(new_device)
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="created",
            resource="device",
            resource_id=new_device.id,
            level=LogLevel.INFO,
            details=f"Created device: {device_data.name}"
        )
        db.add(activity)
        db.commit()
        
        return new_device
    
    @staticmethod
    def get_device(device_id: int, db: Session) -> Device:
        device = db.query(Device).filter(Device.id == device_id).first()
        if not device:
            raise NotFoundException(f"Device {device_id} not found")
        return device
    
    @staticmethod
    def get_device_by_code(device_code: str, db: Session) -> Device:
        device = db.query(Device).filter(Device.device_code == device_code).first()
        return device
    
    @staticmethod
    def list_devices(db: Session, skip: int = 0, limit: int = 10, admin_id: int | None = None):
        query = db.query(Device)
        if admin_id is not None:
            query = query.join(User, User.id == Device.user_id).filter(
                User.role == UserRole.USER,
                User.managed_by_admin_id == admin_id,
            )

        devices = query.offset(skip).limit(limit).all()
        total = query.with_entities(func.count(Device.id)).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [DeviceController._device_to_dict(d) for d in devices],
        }
    
    @staticmethod
    def list_user_devices(user_id: int, db: Session, skip: int = 0, limit: int = 10):
        devices = db.query(Device).filter(Device.user_id == user_id).offset(skip).limit(limit).all()
        total = db.query(func.count(Device.id)).filter(Device.user_id == user_id).scalar()
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": [DeviceController._device_to_dict(d) for d in devices],
        }
    
    @staticmethod
    def update_device(device_id: int, update_data: DeviceUpdate, db: Session) -> Device:
        device = DeviceController.get_device(device_id, db)
        
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            if field == "status":
                setattr(device, field, DeviceStatus(value))
            else:
                setattr(device, field, value)
        
        device.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(device)
        return device
    
    @staticmethod
    def delete_device(device_id: int, user_id: int, db: Session):
        device = DeviceController.get_device(device_id, db)
        db.delete(device)
        db.commit()
        
        # Log activity
        activity = ActivityLog(
            user_id=user_id,
            action="deleted",
            resource="device",
            resource_id=device_id,
            level=LogLevel.WARNING,
            details=f"Deleted device: {device.name}"
        )
        db.add(activity)
        db.commit()
        
        return {"message": "Device deleted successfully"}
    
    @staticmethod
    def update_device_status(device_id: int, status: DeviceStatus, db: Session) -> Device:
        device = DeviceController.get_device(device_id, db)
        device.status = status
        device.last_active = datetime.utcnow()
        db.commit()
        db.refresh(device)
        return device
    
    @staticmethod
    def activate_device(device_id: int, db: Session) -> Device:
        device = DeviceController.get_device(device_id, db)
        device.is_active = True
        device.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(device)
        return device
    
    @staticmethod
    def deactivate_device(device_id: int, db: Session) -> Device:
        device = DeviceController.get_device(device_id, db)
        device.is_active = False
        device.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(device)
        return device
    
    @staticmethod
    def get_online_devices_count(db: Session):
        count = db.query(func.count(Device.id)).filter(Device.status == DeviceStatus.ONLINE).scalar()
        return count
    
    @staticmethod
    def get_offline_devices_count(db: Session):
        count = db.query(func.count(Device.id)).filter(Device.status == DeviceStatus.OFFLINE).scalar()
        return count
    
    @staticmethod
    def get_warning_devices_count(db: Session):
        count = db.query(func.count(Device.id)).filter(Device.status == DeviceStatus.WARNING).scalar()
        return count
    
    @staticmethod
    def get_total_devices_count(db: Session):
        count = db.query(func.count(Device.id)).scalar()
        return count
    
    @staticmethod
    def get_latest_reading(device_id: int, db: Session):
        reading = db.query(SensorReading).filter(
            SensorReading.device_id == device_id
        ).order_by(desc(SensorReading.created_at)).first()
        return reading
    
    @staticmethod
    def search_devices(db: Session, query: str, admin_id: int | None = None):
        devices_query = db.query(Device).filter(
            (Device.name.ilike(f"%{query}%")) |
            (Device.device_code.ilike(f"%{query}%")) |
            (Device.location.ilike(f"%{query}%"))
        )
        if admin_id is not None:
            devices_query = devices_query.join(User, User.id == Device.user_id).filter(
                User.role == UserRole.USER,
                User.managed_by_admin_id == admin_id,
            )
        return devices_query.all()

from sqlalchemy import desc
