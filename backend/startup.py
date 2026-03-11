#!/usr/bin/env python
"""
Startup script that initializes the complete application.
This handles database creation and table initialization automatically.
"""

import os
import sys
from pathlib import Path
from urllib.parse import urlparse, unquote

# Add backend root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv

load_dotenv()


def verify_environment():
    """Verify all required environment variables are set."""
    required = ["DATABASE_URL", "JWT_SECRET_KEY"]
    missing = []
    
    for var in required:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        print(f"✗ Missing environment variables: {', '.join(missing)}")
        print("\nPlease create a .env file with required variables.")
        print("You can copy .env.example as a starting point.")
        return False
    
    return True


def verify_postgresql():
    """Verify PostgreSQL connectivity."""
    try:
        import psycopg2
        
        database_url = os.getenv("DATABASE_URL")
        parsed = urlparse(database_url)
        
        print(f"\nVerifying PostgreSQL connection...")
        print(f"  Host: {parsed.hostname}")
        print(f"  Port: {parsed.port or 5432}")
        print(f"  User: {parsed.username}")
        
        conn = psycopg2.connect(
            host=parsed.hostname or "localhost",
            port=parsed.port or 5432,
            user=unquote(parsed.username or "postgres"),
            password=unquote(parsed.password or ""),
            database="postgres"
        )
        conn.close()
        print("✓ PostgreSQL connection successful")
        return True
        
    except Exception as e:
        print(f"✗ PostgreSQL connection failed: {e}")
        print("\nPlease ensure PostgreSQL is running and accessible.")
        return False


def setup_database():
    """Setup database and tables."""
    try:
        print("\nInitializing database...")
        from setup_db import create_database
        from init_db import init_db
        
        # Create database if it doesn't exist
        if not create_database():
            return False
        
        # Create tables
        print("\nCreating database tables...")
        init_db()
        
        print("✓ Database initialization complete")
        return True
        
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main startup sequence."""
    print("=" * 60)
    print("Fish Guard API - Startup Initialization")
    print("=" * 60)
    
    # Step 1: Verify environment
    if not verify_environment():
        print("\n✗ Environment setup incomplete")
        sys.exit(1)
    print("✓ Environment variables verified")
    
    # Step 2: Verify PostgreSQL
    if not verify_postgresql():
        print("\n✗ PostgreSQL verification failed")
        sys.exit(1)
    
    # Step 3: Setup database
    if not setup_database():
        print("\n✗ Database setup failed")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✓ All initialization steps completed successfully!")
    print("=" * 60)
    print("\nYou can now run the application:")
    print("  python run.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
