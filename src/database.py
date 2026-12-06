
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

DATABASE_NAME = os.getenv(
    "YUBI_VOICE_SAFETY_DB_PATH",
    str(Path(__file__).resolve().parent.parent / "voice_safety.db"),
)


class DuplicateCallIDError(ValueError):
    """Raised when an audit already exists for a call ID."""


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(str(DATABASE_NAME), timeout=5)


def initialize_database() -> None:
    with closing(get_connection()) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_records (
                call_id TEXT PRIMARY KEY,
                transcript TEXT NOT NULL,
                status TEXT NOT NULL,
                violation_count INTEGER NOT NULL,
                violations TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                risk_level TEXT NOT NULL DEFAULT 'LOW',
                analyzed_turns INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(audit_records)")
        }
        if "risk_level" not in columns:
            connection.execute(
                "ALTER TABLE audit_records "
                "ADD COLUMN risk_level TEXT NOT NULL DEFAULT 'LOW'"
            )
        if "analyzed_turns" not in columns:
            connection.execute(
                "ALTER TABLE audit_records "
                "ADD COLUMN analyzed_turns INTEGER NOT NULL DEFAULT 0"
            )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_records_created_at "
            "ON audit_records(created_at DESC)"
        )
        connection.commit()


def save_audit_result(transcript: str, result: dict[str, Any]) -> None:
    initialize_database()
    try:
        with closing(get_connection()) as connection:
            connection.execute(
                """
                INSERT INTO audit_records
                    (call_id, transcript, status, violation_count, violations,
                     risk_level, analyzed_turns)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["call_id"],
                    transcript,
                    result["status"],
                    result["violation_count"],
                    json.dumps(result["violations"], ensure_ascii=False),
                    result.get("risk_level", "LOW"),
                    result.get("analyzed_turns", 0),
                ),
            )
            connection.commit()
    except sqlite3.IntegrityError as error:
        if "UNIQUE constraint failed: audit_records.call_id" in str(error):
            raise DuplicateCallIDError(
                f"An audit already exists for call ID '{result['call_id']}'."
            ) from error
        raise


def _record_from_row(row: sqlite3.Row) -> dict[str, Any]:
    record = dict(row)
    try:
        record["violations"] = json.loads(record["violations"])
    except json.JSONDecodeError as error:
        raise sqlite3.DatabaseError(
            "Stored audit findings are not valid JSON."
        ) from error
    return record


def get_audit_record(call_id: str) -> dict[str, Any] | None:
    initialize_database()
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT * FROM audit_records WHERE call_id = ?",
            (call_id,),
        ).fetchone()
        return _record_from_row(row) if row is not None else None


def list_audit_records(
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
) -> dict[str, Any]:
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")
    if offset < 0:
        raise ValueError("Offset cannot be negative.")
    if status is not None and status not in {"SAFE", "VIOLATION"}:
        raise ValueError("Status must be SAFE or VIOLATION.")

    initialize_database()
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row
        if status is None:
            total = connection.execute(
                "SELECT COUNT(*) FROM audit_records"
            ).fetchone()[0]
            rows = connection.execute(
                """
                SELECT * FROM audit_records
                ORDER BY created_at DESC, call_id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        else:
            total = connection.execute(
                "SELECT COUNT(*) FROM audit_records WHERE status = ?",
                (status,),
            ).fetchone()[0]
            rows = connection.execute(
                """
                SELECT * FROM audit_records
                WHERE status = ?
                ORDER BY created_at DESC, call_id DESC
                LIMIT ? OFFSET ?
                """,
                (status, limit, offset),
            ).fetchall()

        return {
            "items": [_record_from_row(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }