import os

from dotenv import load_dotenv

from src.database import Base, SessionLocal, engine
from src.models import User, UserRole, UserStatus
from src.utils.auth import hash_password

load_dotenv()


def init_db():
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def seed_admin_user():
    """Create or update a single admin user from env when enabled."""
    if not _as_bool(os.getenv("SEED_ADMIN_USER"), default=False):
        print("Skipping admin seed (SEED_ADMIN_USER=false)")
        return

    admin_email = os.getenv("ADMIN_EMAIL")
    admin_name = os.getenv("ADMIN_NAME", "Administrator")
    admin_password = os.getenv("ADMIN_PASSWORD")

    if not admin_email or not admin_password:
        raise RuntimeError("ADMIN_EMAIL and ADMIN_PASSWORD are required when SEED_ADMIN_USER=true")

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == admin_email).first()
        password_hash = hash_password(admin_password)

        if not existing:
            db.add(
                User(
                    email=admin_email,
                    name=admin_name,
                    password_hash=password_hash,
                    role=UserRole.ADMIN,
                    status=UserStatus.ACTIVE,
                    is_verified=True,
                )
            )
            print(f"Created admin user: {admin_email}")
        else:
            existing.name = admin_name
            existing.password_hash = password_hash
            existing.role = UserRole.ADMIN
            existing.status = UserStatus.ACTIVE
            existing.is_verified = True
            print(f"Updated admin user: {admin_email}")

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed_admin_user()
