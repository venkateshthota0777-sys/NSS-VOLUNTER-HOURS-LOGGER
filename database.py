"""
database.py - SQLite database operations for the NSS Volunteer Hours Logger.

Handles automatic database initialization, CRUD operations for volunteer
activities, and optional persistence of student profile details.
"""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterable, List, Optional

# Store the SQLite database in the project directory by default.
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "nss_volunteer.db"


@contextmanager
def get_connection(db_path: Path | str = DEFAULT_DB_PATH):
    """Open a SQLite connection and guarantee commit/rollback and closing."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Create the required database tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_name TEXT NOT NULL,
                activity_date TEXT NOT NULL,
                activity_type TEXT NOT NULL,
                hours REAL NOT NULL CHECK (hours > 0),
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS student_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                student_name TEXT NOT NULL DEFAULT '',
                college_name TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )


def _current_timestamp() -> str:
    """Return an ISO-formatted timestamp string for audit fields."""
    return datetime.now().isoformat(timespec="seconds")


def add_activity(
    activity_name: str,
    activity_date: str,
    activity_type: str,
    hours: float,
    description: str = "",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new volunteer activity record and return its generated ID."""
    now = _current_timestamp()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO activities (
                activity_name,
                activity_date,
                activity_type,
                hours,
                description,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                activity_name.strip(),
                activity_date,
                activity_type,
                float(hours),
                description.strip(),
                now,
                now,
            ),
        )
        return int(cursor.lastrowid)


def get_all_activities(db_path: Path | str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetch all recorded activities ordered from newest date to oldest."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, activity_name, activity_date, activity_type, hours,
                   description, created_at, updated_at
            FROM activities
            ORDER BY activity_date DESC, id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def get_activity_by_id(
    activity_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Fetch a single activity record by its primary key ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, activity_name, activity_date, activity_type, hours,
                   description, created_at, updated_at
            FROM activities
            WHERE id = ?
            """,
            (activity_id,),
        ).fetchone()
        return dict(row) if row else None


def update_activity(
    activity_id: int,
    activity_name: str,
    activity_date: str,
    activity_type: str,
    hours: float,
    description: str = "",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Update an existing activity record. Returns True if a row was updated."""
    now = _current_timestamp()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE activities
            SET activity_name = ?,
                activity_date = ?,
                activity_type = ?,
                hours = ?,
                description = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                activity_name.strip(),
                activity_date,
                activity_type,
                float(hours),
                description.strip(),
                now,
                activity_id,
            ),
        )
        return cursor.rowcount > 0


def delete_activity(
    activity_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete an activity record by ID. Returns True if a row was deleted."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM activities WHERE id = ?",
            (activity_id,),
        )
        return cursor.rowcount > 0


def insert_activities_bulk(
    records: Iterable[Dict[str, Any]],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert multiple activities in a single transaction (used for sample data)."""
    now = _current_timestamp()
    rows = [
        (
            str(item["activity_name"]).strip(),
            str(item["activity_date"]),
            str(item["activity_type"]),
            float(item["hours"]),
            str(item.get("description", "")).strip(),
            now,
            now,
        )
        for item in records
    ]
    if not rows:
        return 0

    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO activities (
                activity_name,
                activity_date,
                activity_type,
                hours,
                description,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        return len(rows)


def clear_all_activities(db_path: Path | str = DEFAULT_DB_PATH) -> int:
    """Remove all activity records from the database and return deleted count."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM activities")
        return cursor.rowcount


def get_student_profile(db_path: Path | str = DEFAULT_DB_PATH) -> Dict[str, str]:
    """Return saved student name and college name if available."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT student_name, college_name FROM student_profile WHERE id = 1"
        ).fetchone()
        if row:
            return {
                "student_name": row["student_name"],
                "college_name": row["college_name"],
            }
        return {"student_name": "", "college_name": ""}


def save_student_profile(
    student_name: str,
    college_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Save or update the student's profile details for certificate generation."""
    now = _current_timestamp()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO student_profile (id, student_name, college_name, updated_at)
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                student_name = excluded.student_name,
                college_name = excluded.college_name,
                updated_at = excluded.updated_at
            """,
            (student_name.strip(), college_name.strip(), now),
        )
