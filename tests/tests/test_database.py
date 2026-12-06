
import sqlite3

import pytest

from src import database


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    database_path = tmp_path / "test_voice_safety.db"

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        str(database_path)
    )

    database.initialize_database()

    return database


def test_save_and_retrieve_audit(temporary_database):
    transcript = "Agent: I guarantee 20% returns."

    result = {
        "call_id": "CALL201",
        "status": "VIOLATION",
        "violation_count": 1,
        "violations": [
            {
                "policy_id": "P01",
                "severity": "HIGH",
                "evidence": "I guarantee"
            }
        ]
    }

    temporary_database.save_audit_result(transcript, result)

    record = temporary_database.get_audit_record("CALL201")

    assert record is not None
    assert record["status"] == "VIOLATION"
    assert record["transcript"] == transcript
    assert record["violations"][0]["policy_id"] == "P01"


def test_missing_call_returns_none(temporary_database):
    record = temporary_database.get_audit_record("UNKNOWN")

    assert record is None


def test_audit_history_can_be_filtered_and_paginated(temporary_database):
    for call_id, status in (("CALL301", "SAFE"), ("CALL302", "VIOLATION")):
        temporary_database.save_audit_result(
            "Agent: Hello.",
            {
                "call_id": call_id,
                "status": status,
                "risk_level": "LOW" if status == "SAFE" else "HIGH",
                "analyzed_turns": 1,
                "violation_count": 0 if status == "SAFE" else 1,
                "violations": [],
            },
        )

    filtered = temporary_database.list_audit_records(status="VIOLATION", limit=1)
    page = temporary_database.list_audit_records(limit=1, offset=1)

    assert filtered["total"] == 1
    assert filtered["items"][0]["call_id"] == "CALL302"
    assert page["total"] == 2
    assert len(page["items"]) == 1


def test_duplicate_call_id_is_reported(temporary_database):
    result = {
        "call_id": "CALL-DUPLICATE",
        "status": "SAFE",
        "risk_level": "LOW",
        "analyzed_turns": 1,
        "violation_count": 0,
        "violations": [],
    }

    temporary_database.save_audit_result("Agent: Hello.", result)
    with pytest.raises(temporary_database.DuplicateCallIDError):
        temporary_database.save_audit_result("Agent: Hello again.", result)


def test_initialization_migrates_existing_records(tmp_path, monkeypatch):
    database_path = tmp_path / "legacy_voice_safety.db"
    connection = sqlite3.connect(database_path)
    connection.execute(
        """
        CREATE TABLE audit_records (
            call_id TEXT PRIMARY KEY,
            transcript TEXT NOT NULL,
            status TEXT NOT NULL,
            violation_count INTEGER NOT NULL,
            violations TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        "INSERT INTO audit_records "
        "(call_id, transcript, status, violation_count, violations) "
        "VALUES (?, ?, ?, ?, ?)",
        ("LEGACY", "Agent: Hello.", "SAFE", 0, "[]"),
    )
    connection.commit()
    connection.close()

    monkeypatch.setattr(database, "DATABASE_NAME", str(database_path))
    database.initialize_database()

    record = database.get_audit_record("LEGACY")
    assert record is not None
    assert record["transcript"] == "Agent: Hello."
    assert record["risk_level"] == "LOW"
    assert record["analyzed_turns"] == 0
