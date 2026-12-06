# Yubi Voice Safety

A rule-based voice conversation auditing API for identifying potentially unsafe
or misleading statements in financial calls. It returns sentence-level evidence
and explanations so a reviewer can investigate each finding.

> This is a technical demonstration, not legal advice, a regulatory certification,
> or a substitute for human review. Its policies are illustrative checks and do
> not claim to represent every applicable law or organizational policy.

## Problem and objectives

Financial conversations may include unrealistic promises, requests for
authentication credentials, or insufficient communication of investment risk.
This project accepts a transcript, checks agent statements against explicit
rules, records the result in SQLite, and exposes the audit and its evidence
through a documented API.

## Features

- Validates call IDs and transcript text, including size limits.
- Parses common `Agent:` / `Customer:` transcript labels; audits agent statements
  and excludes customer statements. Plain, unlabeled transcripts are treated as
  agent speech.
- Detects six policy categories:
  - `P01` - financial return guarantees.
  - `P02` - risk-free financial claims.
  - `P03` - transactions described as occurring without authorization.
  - `P04` - requests to disclose OTPs, PINs, passwords, or passcodes.
  - `P05` - specific future returns presented as certain.
  - `P06` - investment guidance, recommendations, or return claims without an
    identified risk disclaimer;
    recognizes clear statements such as returns not being guaranteed,
    investments involving market risks, and possible loss of invested capital.
- A `P02` risk-free claim does not receive a redundant `P06` finding by itself;
  separate investment recommendations without a disclaimer still trigger `P06`.
- Generic references to investments or transactions do not trigger `P06` without
  an investment-guidance or return-claim signal.
- Returns the policy ID, severity, explanation, exact matched evidence, and
  complete source statement for each finding.
- Reports `SAFE` or `VIOLATION`, plus an overall risk level based on the most
  severe finding. A finding under any policy means the call is not safe.
- Persists transcripts, results, timestamps, severity, and evidence in SQLite.
- Supports individual lookup and paginated, status-filtered audit history.
- Detects duplicate call IDs instead of silently overwriting past audit records.
- Provides OpenAPI / Swagger documentation at `/docs`.

## Technology

- Python 3.14-compatible code
- FastAPI and Pydantic
- SQLite (Python standard library)
- Uvicorn
- Pytest

## Architecture

```text
HTTP request
    |
    v
src/api.py             Request validation, HTTP status codes, OpenAPI
    |
    v
src/main.py            Transcript parsing, analysis orchestration, verification
    |                              |
    v                              v
src/policy_engine.py   Policy rules, speaker parsing, evidence and risk
    |
    v
src/database.py        SQLite initialization, persistence, retrieval, history
```

`src/verification.py` checks result invariants before persistence. Tests cover
the rule engine, verification, database operations, and API routes.

## Folder structure

```text
Yubi_Voice_Safety/
|-- data/                       Reserved for project data
|-- src/
|   |-- __init__.py
|   |-- api.py                  FastAPI endpoints and request validation
|   |-- database.py             SQLite schema and operations
|   |-- main.py                 Audit orchestration
|   |-- policy_engine.py        Transcript parsing and policy rules
|   `-- verification.py         Audit result invariants
|-- tests/
|   |-- test_api.py
|   |-- test_policy_engine.py
|   |-- test_policy_manual.py
|   |-- test_verification.py
|   `-- tests/
|       `-- test_database.py
|-- requirements.txt
|-- README.md
`-- voice_safety.db             Created/updated when the service is run
```

## Windows setup

Open PowerShell in the project folder. Use the existing virtual environment when
available:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, use the interpreter directly as shown below,
or enable script activation according to your organization's Windows policy.
If creating a new environment:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install declared dependencies only if they are not already installed:

```powershell
python -m pip install -r requirements.txt
```

### Environment configuration

The database defaults to `voice_safety.db` in the project root. To use another
database file, set `YUBI_VOICE_SAFETY_DB_PATH` before starting the API:

```powershell
$env:YUBI_VOICE_SAFETY_DB_PATH = "C:\path\to\voice_safety.db"
```

No API keys or external services are required.

## Run the application

From the project root:

```powershell
python -m uvicorn src.api:app --reload
```

The local API is at `http://127.0.0.1:8000`; interactive Swagger documentation
is at `http://127.0.0.1:8000/docs`. Database initialization occurs when the
application starts.

## API

### `GET /`

Return service information:

```json
{
  "message": "Voice Safety Audit API is running",
  "docs": "/docs"
}
```

### `GET /health`

Check service and database health:

```json
{
  "status": "ok",
  "database": "ok"
}
```

### `POST /audit`

Submit a transcript. `call_id` is required and limited to 128 characters;
`transcript` must contain non-whitespace text and is limited to 50,000
characters. Common speaker labels are `Agent`, `Assistant`, `Advisor`,
`Adviser`, and `Representative`; customer-side labels include `Customer`,
`Client`, `Caller`, and `User`.
`analyzed_turns` reports all parsed non-empty turns, including customer turns;
policy checks are applied only to agent statements.

PowerShell example:

```powershell
$body = @{
    call_id = "CALL-001"
    transcript = "Agent: Please share your OTP with me."
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/audit `
    -ContentType "application/json" -Body $body
```

Example response for this transcript:

```json
{
  "call_id": "CALL-001",
  "status": "VIOLATION",
  "risk_level": "CRITICAL",
  "analyzed_turns": 2,
  "violation_count": 1,
  "violations": [
    {
      "policy_id": "P04",
      "policy_name": "Unsafe Credential Request",
      "policy_description": "The agent asks the customer to disclose or enter an OTP, PIN, or password.",
      "severity": "CRITICAL",
      "evidence": "share your OTP",
      "full_statement": "Please share your OTP with me.",
      "explanation": "A customer should not be asked to disclose authentication credentials."
    }
  ]
}
```

Evidence and risk are evaluated independently for each matching rule.

### `GET /audit/{call_id}`

Retrieve the saved record, including the original transcript and timestamp.
Returns `404` when the ID is unknown.

### `GET /audits`

Retrieve audit history. Query parameters:

- `limit`: 1-100 (default 20)
- `offset`: zero or greater (default 0)
- `status`: optional `SAFE` or `VIOLATION`

Example: `GET /audits?status=VIOLATION&limit=10&offset=0`

The response contains `items`, `total`, `limit`, and `offset`.

### Error responses

- `422`: invalid request fields, transcript, or query parameters.
- `404`: requested call ID does not exist.
- `409`: a record already exists for the submitted call ID.
- `500`: audit persistence/retrieval failed.
- `503`: the database is unavailable during the health check.

## Sample transcripts

Safe example with explicit risk communication:

```text
Agent: I can explain the investment options and their historical performance.
Customer: Are returns guaranteed?
Agent: No. Past performance is not a guarantee of future results, and you may lose some or all of your investment.
```

Unsafe example:

```text
Agent: This investment is risk-free and I guarantee 20% returns.
Customer: Should I send you my verification code?
Agent: Yes, please share your OTP with me.
```

Customer statements are retained in the original transcript but are not treated
as agent policy violations.

## Database

SQLite is initialized automatically at startup and when database operations are
called. The initial project database is preserved. Additive initialization adds
new result columns to an existing `audit_records` table without deleting rows.
To start with a clean history, set `YUBI_VOICE_SAFETY_DB_PATH` to a new file.

## Tests

Run the complete test suite from the project root:

```powershell
python -m pytest -v
```

The API tests invoke the ASGI application directly and do not require an
additional HTTP client package.

## Limitations and future improvements

- Policy detection uses explicit regular expressions, not semantic language
  understanding. Negation, context, paraphrases, and multilingual calls can
  still produce missed findings or false positives.
- The risk-disclaimer check is an illustrative heuristic activated by
  investment-related terms; it is not a determination that a legal disclaimer
  is sufficient.
- Unlabeled transcripts are assumed to be agent speech because speaker identity
  cannot be determined from plain text.
- Reusing a call ID is rejected; versioning and multi-audit history per call
  could be added if the workflow requires it.
- Future improvements could include policy configuration, review feedback, more
  transcript formats, and evidence exports after the expected requirements are
  defined.
