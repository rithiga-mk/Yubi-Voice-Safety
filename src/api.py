import logging
import sqlite3
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.main import audit_call
from src.database import (
    DuplicateCallIDError,
    get_audit_record,
    initialize_database,
    list_audit_records,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Yubi Voice Safety Audit",
    description=(
        "Rule-based auditing of financial conversation transcripts. "
        "Findings are indicators for human review, not legal or regulatory advice."
    ),
    version="1.1.0",
    lifespan=lifespan,
)


class AuditRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "call_id": "CALL-001",
                    "transcript": (
                        "Agent: I guarantee you will earn 20% returns.\n"
                        "Customer: Is there any risk?"
                    ),
                }
            ]
        }
    )

    call_id: str = Field(min_length=1, max_length=128)
    transcript: str = Field(min_length=1, max_length=50000)

    @field_validator("call_id")
    @classmethod
    def validate_call_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Call ID must not be blank.")
        return normalized

    @field_validator("transcript")
    @classmethod
    def validate_transcript(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Transcript must not be blank.")
        return value


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Voice Safety Audit API is running", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    try:
        initialize_database()
    except sqlite3.Error as error:
        logger.exception("Database health check failed")
        raise HTTPException(
            status_code=503,
            detail="Audit database is unavailable.",
        ) from error
    return {"status": "ok", "database": "ok"}


@app.post("/audit")
def audit(request: AuditRequest) -> dict:
    try:
        return audit_call(request.call_id, request.transcript)
    except DuplicateCallIDError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        logger.exception("Audit could not be stored")
        raise HTTPException(status_code=500, detail="Audit storage failed.") from error


@app.get("/audit/{call_id}")
def get_audit(call_id: str = Path(min_length=1, max_length=128)) -> dict:
    try:
        record = get_audit_record(call_id.strip())
    except sqlite3.Error as error:
        logger.exception("Audit record could not be retrieved")
        raise HTTPException(
            status_code=500,
            detail="Audit retrieval failed.",
        ) from error

    if record is None:
        raise HTTPException(status_code=404, detail="Call ID not found.")

    return record


@app.get("/audits")
def get_audits(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: Literal["SAFE", "VIOLATION"] | None = None,
) -> dict:
    try:
        return list_audit_records(limit=limit, offset=offset, status=status)
    except sqlite3.Error as error:
        logger.exception("Audit history could not be retrieved")
        raise HTTPException(
            status_code=500,
            detail="Audit history retrieval failed.",
        ) from error