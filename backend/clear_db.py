import argparse
import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from sqlalchemy import text

from src.database import Base, engine

# Ensure models are imported so Base.metadata is populated
import src.models  # noqa: F401


def _describe_database_url(database_url: str) -> str:
    parsed = urlparse(database_url)
    db_name = (parsed.path or "").lstrip("/") or "<unknown>"
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    user = parsed.username or "<user>"
    scheme = parsed.scheme or "postgresql"
    return f"{scheme}://{user}@{host}:{port}/{db_name}"


def drop_and_recreate_schema() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def truncate_all_tables() -> None:
    with engine.begin() as conn:
        tables = [
            row[0]
            for row in conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).fetchall()
        ]
        if not tables:
            return
        quoted = ", ".join(f'"{name}"' for name in tables)
        conn.execute(text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE"))


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Dangerous: remove ALL data from the configured PostgreSQL database."
    )
    parser.add_argument(
        "--mode",
        choices=("drop", "truncate"),
        default="drop",
        help="drop: drop+recreate tables; truncate: keep tables, delete rows",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="required confirmation flag",
    )
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL is not set.")
        return 2

    if not args.yes:
        print("Refusing to run without --yes (this will delete ALL DB data).")
        print(f"Target DB: {_describe_database_url(database_url)}")
        return 2

    print(f"Wiping DB data ({args.mode})...")
    print(f"Target DB: {_describe_database_url(database_url)}")

    if args.mode == "truncate":
        truncate_all_tables()
    else:
        drop_and_recreate_schema()

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

