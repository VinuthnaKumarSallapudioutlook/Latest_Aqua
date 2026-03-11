import os
from urllib.parse import urlparse, unquote

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

load_dotenv()


def _parse_database_url():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required in environment.")

    parsed = urlparse(database_url)
    if parsed.scheme not in {"postgresql", "postgres"}:
        raise RuntimeError("DATABASE_URL must be a PostgreSQL URL.")

    db_name = parsed.path.lstrip("/")
    if not db_name:
        raise RuntimeError("DATABASE_URL must include a database name.")

    return {
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
        "user": unquote(parsed.username or "postgres"),
        "password": unquote(parsed.password or ""),
        "database": db_name,
    }


def create_database():
    """Create PostgreSQL database from DATABASE_URL if it doesn't exist."""
    try:
        cfg = _parse_database_url()
        admin_db = os.getenv("POSTGRES_ADMIN_DB", "postgres")

        conn = psycopg2.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            database=admin_db,
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg["database"],))
        exists = cursor.fetchone()

        if not exists:
            cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cfg["database"])))
            print(f"Database '{cfg['database']}' created successfully")
        else:
            print(f"Database '{cfg['database']}' already exists")

        cursor.close()
        conn.close()

    except psycopg2.Error as exc:
        print(f"Error creating database: {exc}")
        return False
    except RuntimeError as exc:
        print(f"Configuration error: {exc}")
        return False

    return True


if __name__ == "__main__":
    print("Creating PostgreSQL database...")
    if create_database():
        print("\nDatabase setup complete!")
        print("Now run: python init_db.py")
    else:
        print("Failed to create database")
