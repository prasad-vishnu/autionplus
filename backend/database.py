"""
DuckDB database connection and schema initialization.
All queries use parameterized statements to prevent SQL injection.
"""
import os
import duckdb
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", str(Path(__file__).parent.parent / "data" / "auctionplus.duckdb"))


def get_connection() -> duckdb.DuckDBPyConnection:
    """Return a new DuckDB connection for the request lifecycle."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(DB_PATH)


def init_db() -> None:
    """Create tables and seed default data on first run."""
    con = get_connection()
    try:
        # Users table
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY,
                username    VARCHAR NOT NULL,
                email       VARCHAR UNIQUE NOT NULL,
                password_hash VARCHAR NOT NULL,
                role        VARCHAR NOT NULL DEFAULT 'engineer',
                designation VARCHAR,
                phone_number VARCHAR,
                location    VARCHAR,
                profile_photo_blob BLOB,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Backfill optional profile columns for existing databases.
        user_cols = {
            row[1]
            for row in con.execute("PRAGMA table_info('users')").fetchall()
        }
        if "designation" not in user_cols:
            con.execute("ALTER TABLE users ADD COLUMN designation VARCHAR")
        if "phone_number" not in user_cols:
            con.execute("ALTER TABLE users ADD COLUMN phone_number VARCHAR")
        if "location" not in user_cols:
            con.execute("ALTER TABLE users ADD COLUMN location VARCHAR")
        if "profile_photo_blob" not in user_cols:
            con.execute("ALTER TABLE users ADD COLUMN profile_photo_blob BLOB")

        # Settings table  (single-row configuration)
        con.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id            INTEGER PRIMARY KEY,
                allow_signup  BOOLEAN NOT NULL DEFAULT TRUE,
                updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by    INTEGER
            )
        """)

        # Seed settings row if absent
        existing = con.execute("SELECT COUNT(*) FROM settings").fetchone()[0]
        if existing == 0:
            con.execute("INSERT INTO settings (id, allow_signup) VALUES (1, TRUE)")

        # Seed a default admin account if no users exist
        from backend.auth import hash_password  # local import to avoid circular

        user_count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            default_hash = hash_password("Admin@1234")
            con.execute(
                """
                INSERT INTO users (id, username, email, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                [1, "admin", "admin@auctionplus.com", default_hash, "admin"],
            )

        con.commit()
    finally:
        con.close()
