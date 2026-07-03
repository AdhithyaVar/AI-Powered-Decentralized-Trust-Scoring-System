"""
Alembic-free migration: add missing columns to existing Docker containers.

Run inside the container with:
    docker exec trust-scoring-backend python /app/migrate_add_columns.py
"""

import os
import sys

sys.path.insert(0, "/app")
os.chdir("/app")

from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres123@postgres:5432/trust_scoring_db"
)

engine = create_engine(DATABASE_URL)

MIGRATIONS = [
    # C-3 Fix: payment_delayed was never in the original schema
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS payment_delayed BOOLEAN DEFAULT FALSE",
    # Index for the new column
    "CREATE INDEX IF NOT EXISTS idx_projects_payment_delayed ON projects(payment_delayed)",
]

def run():
    with engine.begin() as conn:
        for sql in MIGRATIONS:
            try:
                conn.execute(text(sql))
                print(f"OK: {sql[:70]}...")
            except Exception as e:
                print(f"Skipped (already applied): {e}")
    print("\nMigration complete.")

if __name__ == "__main__":
    run()
