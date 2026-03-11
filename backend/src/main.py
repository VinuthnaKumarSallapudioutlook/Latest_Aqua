from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import os
import sys
from pathlib import Path

from src.config import ALLOWED_ORIGINS
from src.database import Base, engine
from src.db_compat import ensure_legacy_schema

# Auto-initialize database on startup
def initialize_database():
    """Initialize database and tables automatically on startup."""
    try:
        # Step 1: Ensure database exists (create if doesn't exist)
        db_setup_path = Path(__file__).parent.parent / "setup_db.py"
        if db_setup_path.exists():
            try:
                from setup_db import create_database
                create_database()
                print("✓ Database verified/created successfully")
            except Exception as e:
                print(f"⚠ Could not create database: {e}")
                print("  Make sure PostgreSQL is running and DATABASE_URL is correct")
        
        # Step 2: Apply legacy schema patches if needed
        try:
            ensure_legacy_schema(engine)
            print("✓ Legacy schema patched")
        except Exception as e:
            print(f"⚠ Legacy schema patch warning: {e}")
        
        # Step 3: Create all tables from models
        try:
            Base.metadata.create_all(bind=engine)
            print("✓ Database tables created/verified")
        except Exception as e:
            print(f"✗ Error creating tables: {e}")
            raise
            
    except Exception as e:
        print(f"\n✗ DATABASE INITIALIZATION FAILED")
        print(f"Error: {e}")
        print("\nPlease ensure:")
        print("  1. PostgreSQL is running on the configured host")
        print("  2. DATABASE_URL is set correctly in .env")
        print("  3. Database credentials are valid")
        print("\nYou can manually run: python setup_db.py && python init_db.py")
        raise

# Initialize database on startup
initialize_database()

from src.routes import auth, users, devices, sensors, alerts, logs, analytics, admin, settings

# Initialize FastAPI app
app = FastAPI(
    title="Fish Guard API",
    description="Aquaculture IoT Monitoring Dashboard API",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid or conflicting database data"}
    )

@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    return JSONResponse(status_code=500, content={"detail": "Database error"})

# Health check endpoint
@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

# Root endpoint
@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "Fish Guard API",
        "version": "1.0.0",
        "docs": "/api/docs",
        "status": "running"
    }

# Include routes
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(devices.router)
app.include_router(sensors.router)
app.include_router(alerts.router)
app.include_router(logs.router)
app.include_router(analytics.router)
app.include_router(admin.router)
app.include_router(settings.router)
