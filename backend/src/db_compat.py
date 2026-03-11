from sqlalchemy import text
from sqlalchemy.engine import Engine


def ensure_legacy_schema(engine: Engine) -> None:
    """Patch known legacy schema drift so auth queries don't crash."""
    with engine.begin() as conn:
        users_table_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                """
            )
        ).scalar()

        if not users_table_exists:
            return

        role_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'role'
                """
            )
        ).scalar()

        if not role_column_exists:
            role_enum_exists = conn.execute(
                text(
                    """
                    SELECT 1
                    FROM pg_type
                    WHERE typname = 'userrole'
                    """
                )
            ).scalar()

            if not role_enum_exists:
                conn.execute(text("CREATE TYPE userrole AS ENUM ('ADMIN', 'MANAGER', 'USER')"))

        role_enum_labels = conn.execute(
            text(
                """
                SELECT enumlabel
                FROM pg_enum
                JOIN pg_type ON pg_type.oid = pg_enum.enumtypid
                WHERE pg_type.typname = 'userrole'
                """
            )
        ).scalars().all()

        if "MANAGER" not in role_enum_labels:
            conn.execute(text("ALTER TYPE userrole ADD VALUE 'MANAGER'"))

            conn.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD COLUMN role userrole NOT NULL DEFAULT 'USER'
                    """
                )
            )

        managed_by_admin_id_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'managed_by_admin_id'
                """
            )
        ).scalar()

        if not managed_by_admin_id_exists:
            conn.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD COLUMN managed_by_admin_id INTEGER NULL
                    """
                )
            )

        managed_fk_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'users_managed_by_admin_id_fkey'
                """
            )
        ).scalar()

        if not managed_fk_exists:
            conn.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD CONSTRAINT users_managed_by_admin_id_fkey
                    FOREIGN KEY (managed_by_admin_id)
                    REFERENCES users(id)
                    ON DELETE SET NULL
                    """
                )
            )

        conn.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS ix_users_managed_by_admin_id
                ON users (managed_by_admin_id)
                """
            )
        )

        phone_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'phone'
                """
            )
        ).scalar()
        if not phone_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR NULL"))

        location_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'location'
                """
            )
        ).scalar()
        if not location_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN location VARCHAR NULL"))

        farm_name_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'farm_name'
                """
            )
        ).scalar()
        if not farm_name_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN farm_name VARCHAR NULL"))

        acres_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'acres'
                """
            )
        ).scalar()
        if not acres_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN acres DOUBLE PRECISION NULL"))

        aquaculture_type_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'aquaculture_type'
                """
            )
        ).scalar()
        if not aquaculture_type_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN aquaculture_type VARCHAR NULL"))

        aquaculture_species_column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'aquaculture_species'
                """
            )
        ).scalar()
        if not aquaculture_species_column_exists:
            conn.execute(text("ALTER TABLE users ADD COLUMN aquaculture_species VARCHAR NULL"))

        conn.execute(
            text(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS uq_users_phone_not_null
                ON users (phone)
                WHERE phone IS NOT NULL
                """
            )
        )
