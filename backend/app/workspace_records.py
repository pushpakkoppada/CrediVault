"""Persistent feedback and staff profiles for the local workspace."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3


@contextmanager
def workspace_records(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY, sample INTEGER NOT NULL, name TEXT NOT NULL,
                    email TEXT NOT NULL, rating INTEGER NOT NULL, message TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS feedback_ratings (
                    feedback_id INTEGER NOT NULL REFERENCES feedback(id) ON DELETE CASCADE,
                    category TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                    PRIMARY KEY (feedback_id, category)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY, sample INTEGER NOT NULL, name TEXT NOT NULL,
                    email TEXT NOT NULL, mobile TEXT NOT NULL, role TEXT NOT NULL,
                    state TEXT, district TEXT, subdistrict TEXT,
                    UNIQUE (sample, email)
                )
            """)
            yield db
    finally:
        db.close()
