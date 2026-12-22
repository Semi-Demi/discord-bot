import os
import mysql.connector
from pathlib import Path

MIGRATION_DIR = Path(__file__).parent / "migrations"


def get_pending(applied):
    pending = []
    for migration_file in sorted(MIGRATION_DIR.glob("*.sql")):
        if migration_file.name not in applied:
            pending.append(migration_file)
    return pending


def connect():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_BOT_USER"),
        password=os.getenv("DB_BOT_PASSWORD"),
        database=os.getenv("DB_NAME"),
    )


def ensure_tracking_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            filename   VARCHAR(255) NOT NULL PRIMARY KEY,
            applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.close()


def get_applied(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT filename FROM schema_migrations")
    rows = cursor.fetchall()
    cursor.close()
    return {row[0] for row in rows}


def run_migration(conn, path):
    cursor = conn.cursor()
    cursor.execute(path.read_text())
    # Step through every statement so an error in a later one isn't missed
    while cursor.nextset():
        pass
    cursor.close()


def record_migration(conn, filename):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO schema_migrations (filename) VALUES (%s)", (filename,)
    )
    cursor.close()
    conn.commit()


if __name__ == "__main__":
    conn = connect()
    ensure_tracking_table(conn)
    applied = get_applied(conn)

    for path in get_pending(applied):
        print(f"Applying {path.name}")
        run_migration(conn, path)
        record_migration(conn, path.name)
        print(f"Applied {path.name}")

    conn.close()
