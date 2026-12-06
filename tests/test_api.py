import asyncio
import json
from urllib.parse import urlsplit

import pytest

from src import database
from src.api import app


async def _asgi_request(method, path, payload=None):
    parsed_url = urlsplit(path)
    body = json.dumps(payload).encode("utf-8") if payload is not None else b""
    incoming = [
        {
            "type": "http.request",
            "body": body,
            "more_body": False,
        }
    ]
    outgoing = []

    async def receive():
        if incoming:
            return incoming.pop(0)
        return {"type": "http.disconnect"}

    async def send(message):
        outgoing.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": parsed_url.path,
        "raw_path": parsed_url.path.encode("ascii"),
        "query_string": parsed_url.query.encode("ascii"),
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 12345),
        "server": ("127.0.0.1", 8000),
        "state": {},
    }

    await app(scope, receive, send)
    status = next(message["status"] for message in outgoing if message["type"] == "http.response.start")
    response_body = b"".join(
        message.get("body", b"")
        for message in outgoing
        if message["type"] == "http.response.body"
    )
    return status, json.loads(response_body) if response_body else None


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_NAME", str(tmp_path / "api_test.db"))
    database.initialize_database()


def _request(method, path, payload=None):
    return asyncio.run(_asgi_request(method, path, payload))


def test_health_and_root_endpoints():
    health_status, health = _request("GET", "/health")
    root_status, root = _request("GET", "/")

    assert health_status == 200
    assert health == {"status": "ok", "database": "ok"}
    assert root_status == 200
    assert root["docs"] == "/docs"


def test_audit_retrieval_history_and_filtering():
    payload = {
        "call_id": "API-CALL-1",
        "transcript": "Agent: Please share your OTP with me.",
    }
    submit_status, result = _request("POST", "/audit", payload)
    record_status, record = _request("GET", "/audit/API-CALL-1")
    history_status, history = _request("GET", "/audits?status=VIOLATION")

    assert submit_status == 200
    assert result["status"] == "VIOLATION"
    assert result["violations"][0]["policy_id"] == "P04"
    assert record_status == 200
    assert record["transcript"] == payload["transcript"]
    assert record["risk_level"] == "CRITICAL"
    assert history_status == 200
    assert history["total"] == 1
    assert history["items"][0]["call_id"] == "API-CALL-1"


def test_api_validation_missing_record_and_duplicate_id():
    empty_status, _ = _request(
        "POST",
        "/audit",
        {"call_id": "EMPTY", "transcript": "   "},
    )
    missing_status, _ = _request("GET", "/audit/UNKNOWN")
    payload = {"call_id": "DUPLICATE", "transcript": "Agent: Hello."}
    first_status, _ = _request("POST", "/audit", payload)
    duplicate_status, duplicate = _request("POST", "/audit", payload)
    bad_filter_status, _ = _request("GET", "/audits?status=UNKNOWN")

    assert empty_status == 422
    assert missing_status == 404
    assert first_status == 200
    assert duplicate_status == 409
    assert "already exists" in duplicate["detail"]
    assert bad_filter_status == 422


def test_api_rejects_missing_or_malformed_request_fields():
    missing_transcript_status, _ = _request(
        "POST",
        "/audit",
        {"call_id": "MISSING-TRANSCRIPT"},
    )
    wrong_transcript_type_status, _ = _request(
        "POST",
        "/audit",
        {"call_id": "WRONG-TRANSCRIPT-TYPE", "transcript": {"text": "Hello."}},
    )
    missing_call_id_status, _ = _request(
        "POST",
        "/audit",
        {"transcript": "Agent: Hello."},
    )

    assert missing_transcript_status == 422
    assert wrong_transcript_type_status == 422
    assert missing_call_id_status == 422


def test_database_persists_audit_after_new_connection():
    payload = {
        "call_id": "PERSISTED",
        "transcript": "Agent: I guarantee you will receive 20% returns.",
    }
    status, _ = _request("POST", "/audit", payload)

    assert status == 200
    record = database.get_audit_record("PERSISTED")
    assert record is not None
    assert record["transcript"] == payload["transcript"]
    assert record["violations"][0]["evidence"] in record["transcript"]
