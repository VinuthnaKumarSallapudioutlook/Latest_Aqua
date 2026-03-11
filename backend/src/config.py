import os
from dotenv import load_dotenv

load_dotenv()

def _env(name: str, default: str | None = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value or ""


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


# Database
DATABASE_URL = _env("DATABASE_URL", required=True)

# JWT
JWT_SECRET_KEY = _env("JWT_SECRET_KEY", required=True)
JWT_ALGORITHM = _env("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(_env("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(_env("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# URLs
BACKEND_URL = _env("BACKEND_URL", "http://localhost:8000")
FRONTEND_URL = _env("FRONTEND_URL", "http://localhost:5173")

# Auth mode
AUTH_BYPASS = _env_bool("AUTH_BYPASS", default=False)

# Server runtime
SERVER_HOST = _env("SERVER_HOST", "127.0.0.1")
SERVER_PORT = int(_env("SERVER_PORT", "8000"))
SERVER_RELOAD = _env_bool("SERVER_RELOAD", default=True)

# CORS
cors_origins_raw = _env("ALLOWED_ORIGINS", "")
if cors_origins_raw:
    ALLOWED_ORIGINS = [origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()]
else:
    ALLOWED_ORIGINS = [FRONTEND_URL]

# Twilio SMS Configuration
TWILIO_ACCOUNT_SID = _env("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = _env("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = _env("TWILIO_PHONE_NUMBER", "")

# Email Configuration for Alerts
SMTP_SERVER = _env("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(_env("SMTP_PORT", "587"))
SENDER_EMAIL = _env("SENDER_EMAIL", "")
SENDER_PASSWORD = _env("SENDER_PASSWORD", "")
