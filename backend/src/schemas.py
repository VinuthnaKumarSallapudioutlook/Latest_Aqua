from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

# ============== AUTH SCHEMAS ==============
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserResponse"

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# ============== USER SCHEMAS ==============
class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"

class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"

class UserBase(BaseModel):
    email: EmailStr
    name: str
    phone: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    farm_name: Optional[str] = None
    acres: Optional[float] = Field(default=None, ge=0)
    aquaculture_type: Optional[str] = None
    aquaculture_species: Optional[str] = None
    aquaculture_spices: Optional[str] = None
    aqyaculture_spices: Optional[str] = None

class UserCreate(UserBase):
    phone: str
    location: str
    farm_name: str
    acres: float = Field(..., ge=0)
    aquaculture_type: Optional[str] = None
    aquaculture_species: Optional[str] = None
    password: str
    role: UserRole = UserRole.USER

class AdminCreate(UserBase):
    """Schema for creating admin users (by manager) - aquaculture fields are optional"""
    phone: str
    location: str
    farm_name: str
    acres: float = Field(..., ge=0)
    password: str
    role: UserRole = UserRole.ADMIN

class UserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    farm_name: Optional[str] = None
    acres: Optional[float] = Field(default=None, ge=0)
    aquaculture_type: Optional[str] = None
    aquaculture_species: Optional[str] = None
    aquaculture_spices: Optional[str] = None
    aqyaculture_spices: Optional[str] = None
    avatar: Optional[str] = None

class UserChangePassword(BaseModel):
    old_password: str
    new_password: str

class UserResetPassword(BaseModel):
    new_password: str

class UserResponse(UserBase):
    id: int
    role: UserRole
    status: UserStatus
    managed_by_admin_id: Optional[int] = None
    avatar: Optional[str]
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime]
    is_verified: bool

    class Config:
        from_attributes = True

class UserListResponse(BaseModel):
    id: int
    email: str
    name: str
    role: UserRole
    status: UserStatus
    created_at: datetime
    devices_count: int

    class Config:
        from_attributes = True

# ============== DEVICE SCHEMAS ==============
class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    WARNING = "warning"

class SensorReadingData(BaseModel):
    temperature: Optional[float] = None
    ph: Optional[float] = None
    dissolved_oxygen: Optional[float] = None
    turbidity: Optional[float] = None
    water_level: Optional[float] = None
    ammonia: Optional[float] = None
    salinity: Optional[float] = None
    nitrate: Optional[float] = None
    orp: Optional[float] = None

class DeviceBase(BaseModel):
    name: str
    location: str
    description: Optional[str] = None

class DeviceCreate(DeviceBase):
    device_code: str
    serial_number: Optional[str] = None

class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    status: Optional[DeviceStatus] = None

class DeviceResponse(DeviceBase):
    id: int
    device_code: str
    status: DeviceStatus
    user_id: int
    last_active: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    is_active: bool
    serial_number: Optional[str]
    firmware_version: Optional[str]

    class Config:
        from_attributes = True

class DeviceDetailResponse(DeviceResponse):
    latest_reading: Optional[SensorReadingData] = None
    sensors: Optional[SensorReadingData] = None

# ============== SENSOR READING SCHEMAS ==============
class SensorReadingCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    device_id: int = Field(validation_alias=AliasChoices("device_id", "deviceId"))
    temperature: Optional[float] = None
    ph: Optional[float] = None
    dissolved_oxygen: Optional[float] = Field(
        default=None,
        validation_alias=AliasChoices("dissolved_oxygen", "dissolvedOxygen")
    )
    turbidity: Optional[float] = None
    water_level: Optional[float] = Field(
        default=None,
        validation_alias=AliasChoices("water_level", "waterLevel")
    )
    ammonia: Optional[float] = None
    salinity: Optional[float] = None
    nitrate: Optional[float] = None
    orp: Optional[float] = None

class SensorReadingResponse(SensorReadingData):
    id: int
    device_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ============== ALERT SCHEMAS ==============
class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class AlertCreate(BaseModel):
    device_id: int
    sensor: str
    value: float
    threshold: float
    severity: AlertSeverity
    message: str

class AlertUpdate(BaseModel):
    is_acknowledged: Optional[bool] = None
    message: Optional[str] = None

class NotificationStatus(BaseModel):
    sms_sent: bool
    email_sent: bool
    sms_error: Optional[str] = None
    email_error: Optional[str] = None
    sent_at: Optional[datetime] = None

class AlertResponse(BaseModel):
    id: int
    device_id: int
    sensor: str
    value: float
    threshold: float
    severity: AlertSeverity
    message: str
    is_acknowledged: bool
    created_at: datetime
    resolved_at: Optional[datetime]
    notification_status: Optional[NotificationStatus] = None

    class Config:
        from_attributes = True

# ============== LOG SCHEMAS ==============
class LogLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    DEBUG = "debug"

class ActivityLogCreate(BaseModel):
    action: str
    resource: str
    resource_id: Optional[int] = None
    level: LogLevel = LogLevel.INFO
    details: Optional[str] = None

class ActivityLogResponse(BaseModel):
    id: int
    user_id: int
    action: str
    resource: str
    resource_id: Optional[int]
    level: LogLevel
    details: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    entity_type: str
    entity_id: int
    changes: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True

# ============== THRESHOLD SCHEMAS ==============
class ThresholdConfigCreate(BaseModel):
    device_id: int
    sensor_name: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    warning_value: Optional[float] = None
    critical_value: Optional[float] = None

class ThresholdConfigUpdate(BaseModel):
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    warning_value: Optional[float] = None
    critical_value: Optional[float] = None

class ThresholdConfigResponse(BaseModel):
    id: int
    device_id: int
    sensor_name: str
    min_value: Optional[float]
    max_value: Optional[float]
    warning_value: Optional[float]
    critical_value: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ============== NOTIFICATION SCHEMAS ==============
class NotificationPreferenceCreate(BaseModel):
    email_alerts: bool = True
    critical_alerts: bool = True
    warning_alerts: bool = True
    daily_summary: bool = False

class NotificationPreferenceUpdate(BaseModel):
    email_alerts: Optional[bool] = None
    critical_alerts: Optional[bool] = None
    warning_alerts: Optional[bool] = None
    daily_summary: Optional[bool] = None

class NotificationPreferenceResponse(BaseModel):
    id: int
    user_id: int
    email_alerts: bool
    critical_alerts: bool
    warning_alerts: bool
    daily_summary: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ============== ANALYTICS SCHEMAS ==============
class SensorStatistics(BaseModel):
    sensor: str
    avg: float
    min: float
    max: float
    latest: float
    unit: str

class DeviceAnalyticsResponse(BaseModel):
    device_id: int
    device_name: str
    total_readings: int
    today_readings: int
    alerts_count: int
    critical_alerts: int
    warning_alerts: int
    uptime_percentage: float
    statistics: List[SensorStatistics]

class DashboardStatsResponse(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    warning_devices: int
    total_users: int
    active_users: int
    total_alerts: int
    critical_alerts: int
    warning_alerts: int
    acknowledged_alerts: int

# ============== PAGINATION ==============
class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(10, ge=1, le=100)

class PaginatedResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List

# ============== ERROR RESPONSE ==============
class ErrorResponse(BaseModel):
    detail: str
    status_code: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
