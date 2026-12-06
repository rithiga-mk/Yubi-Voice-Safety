# Yubi Voice Safety

## Project overview

Yubi Voice Safety is a rule-based API for reviewing transcripts of financial
conversations. It identifies selected potentially unsafe or misleading agent
statements, returns evidence and explanations, and stores audit results in
SQLite for later retrieval.

This project is an academic engineering demonstration. Its checks are
illustrative, are not a complete regulatory policy, and do not provide legal
advice or certify compliance. Findings should be reviewed by a person.

## Problem statement

Financial conversations can include promises of guaranteed returns, claims
that an investment has no risk, requests for authentication credentials, or
investment guidance without a clear risk disclaimer. Reviewing long calls
manually can make it difficult to find the specific statement that needs
attention.

## Objectives

- Accept and validate a call ID and transcript.
- Identify agent statements using common speaker labels and evaluate them
  against explicit, maintainable rules.
- Return the policy, severity, matched evidence, and source statement for each
  finding.
- Store and retrieve audit results using SQLite and expose them through a
  documented HTTP API.
- Keep the implementation local and independent of external AI services.

## Key features

- Handles labeled transcripts (`Agent:`, `Customer:`, and supported aliases);
  unlabeled transcript text is treated as agent speech.
- Applies policy checks to agent statements, not customer statements.
- Reports `SAFE` or `VIOLATION`; overall risk is the highest severity found.
- Returns matched evidence, the full statement, policy details, and an
  explanation.
- Stores transcripts, findings, timestamps, risk level, and turn count in
  SQLite. Reusing an existing call ID returns a conflict rather than replacing
  the record.
- Provides individual audit retrieval and paginated, status-filtered history.
- Includes interactive OpenAPI documentation at `/docs`.

### Policy rules

| ID | Policy | Severity | Detection intent |
|---|---|---:|---|
| `P01` | False Financial Guarantee | HIGH | Detects statements presenting investment returns, profit, income, or capital outcomes as guaranteed. |
| `P02` | Misleading Risk-Free Claim | HIGH | Detects claims that a financial product or investment is risk-free, has zero risk, or has no risk. Recognized negations are excluded. |
| `P03` | Unauthorized Transaction | CRITICAL | Matches agent statements containing selected action terms (`transferred`, `sent`, `withdrawn`, `debited`, `charged`, `taken`, `processed`, `initiated`, `completed`, or `executed`) followed by wording that permission, authorization, consent, or approval was absent, including “without asking for your approval.” Customer-only allegations do not trigger P03. Negation handling is rule-based, not semantic. |
| `P04` | Unsafe Credential Request | CRITICAL | Detects agent requests for a customer's OTP, PIN, password, or passcode. Customer statements are not evaluated as agent requests; explicit warnings such as “Never share your OTP” are excluded. |
| `P05` | Promised Financial Return | HIGH | Detects selected specific future profit or return promises stated as certain. |
| `P06` | Missing Investment Risk Disclaimer | MEDIUM | Detects selected investment guidance or return claims when no recognized disclaimer is present in the agent statements. Generic investment or transaction mentions alone are not sufficient. |

P03 uses literal phrase patterns for transaction actions and missing-authorization
wording. Negation handling is limited to the configured patterns and may not
cover every phrasing.

P06 is a regular-expression heuristic. A recognized disclaimer elsewhere in the
agent's statements can satisfy this check; the system does not determine whether
a disclaimer is legally sufficient. A P02-only risk-free claim does not add a
redundant P06 finding, while independent investment guidance can still trigger
P06.

## Technology stack

- Python (the project has been run with Python 3.14)
- FastAPI and Pydantic 2 for request validation and the HTTP API
- SQLite through Python's standard library
- Uvicorn for the ASGI server
- Pytest for automated tests

Dependencies are listed in [`requirements.txt`](./requirements.txt).

## Architecture

```text
Client
  |
  v
src/api.py             Request validation, HTTP routes, HTTP errors, OpenAPI
  |
  v
src/main.py            Validate input, parse turns, orchestrate and verify audit
  |                                         |
  v                                         v
src/policy_engine.py   Speaker parsing, rules, evidence, status and risk
  |
  v
src/database.py        SQLite initialization, persistence and retrieval
```

`src/verification.py` checks audit-result invariants before persistence.

### Request workflow

1. `POST /audit` validates the call ID and transcript.
2. The transcript parser creates speaker turns. Agent statements are evaluated;
   customer statements are retained in the transcript but not scanned as agent
   speech.
3. The policy engine creates findings and derives the overall status and risk.
4. The result is checked and saved to SQLite.
5. The response includes the audit result; retrieval routes return saved
   records and history.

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
`-- voice_safety.db             Local runtime database; ignored by Git
```

The `data/` directory is currently reserved and contains no required application
data.

## Installation on Windows

Open PowerShell in the project folder:

```powershell
Set-Location C:\Users\rithi\Yubi_Voice_Safety
```

Activate the existing virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If the environment does not exist, create it with Python 3.14:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the declared dependencies:

```powershell
python -m pip install -r requirements.txt
```

If script activation is restricted by local policy, invoke the environment's
Python directly, for example:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Configuration and database

The application requires no API keys or external services. By default, SQLite
uses `voice_safety.db` in the project root. To use a different local database
file, set `YUBI_VOICE_SAFETY_DB_PATH` before starting the application:

```powershell
$env:YUBI_VOICE_SAFETY_DB_PATH = "C:\path\to\voice_safety.db"
```

Database initialization runs on startup and adds required columns to the
existing audit table without deleting existing rows.

## Run the application

From the project root, with the virtual environment active:

```powershell
python -m uvicorn src.api:app --reload
```

Alternatively:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api:app --reload
```

The local API is served at `http://127.0.0.1:8000`. Swagger UI is available at
`http://127.0.0.1:8000/docs`; the OpenAPI schema is at
`http://127.0.0.1:8000/openapi.json`.

### One-command Docker execution

Install and start the application from the project root with Docker Desktop
and its Compose plugin available:

```powershell
docker compose up --build
```

This builds the image and starts the API on `http://127.0.0.1:8000`. The
Swagger UI is at `http://127.0.0.1:8000/docs`. SQLite is stored in the
`voice-safety-data` named volume at `/data/voice_safety.db`, so audit records
persist when the container stops. Press `Ctrl+C` to stop the service.

Submit the included unauthorized-transaction example from another PowerShell
window:

```powershell
$body = @{
    call_id = "DOCKER-DEMO-001"
    transcript = "Agent: I have transferred Rs. 50000 from your account without asking for your approval.`nCustomer: I did not authorize this transaction."
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/audit `
    -ContentType "application/json" -Body $body
```

Expected key result:

```json
{
  "call_id": "DOCKER-DEMO-001",
  "status": "VIOLATION",
  "risk_level": "CRITICAL",
  "analyzed_turns": 2,
  "violation_count": 1,
  "violations": [
    {
      "policy_id": "P03",
      "policy_name": "Unauthorized Transaction",
      "severity": "CRITICAL",
      "evidence": "transferred Rs. 50000 from your account without asking for your approval"
    }
  ]
}
```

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
characters. Recognized agent labels include `Agent`, `Assistant`, `Advisor`,
`Adviser`, and `Representative`; customer labels include `Customer`, `Client`,
`Caller`, and `User`. Labels are expected at the beginning of a line.

`analyzed_turns` is the number of parsed turns, including customer turns. Policy
checks apply only to agent statements.

PowerShell example:

```powershell
$body = @{
    call_id = "CALL-001"
    transcript = "Agent: Please share your OTP with me."
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/audit `
    -ContentType "application/json" -Body $body
```

Example response for this one-turn transcript:

```json
{
  "call_id": "CALL-001",
  "status": "VIOLATION",
  "risk_level": "CRITICAL",
  "analyzed_turns": 1,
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

The response contains `items`, `total`, `limit`, and `offset`. Each item includes
the saved transcript and findings.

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

## Tests

Run the complete test suite from the project root:

```powershell
python -m pytest -v
```

Or use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

The latest recorded full-suite run completed with **69 tests passed**. API tests
invoke the ASGI application directly and do not require an additional HTTP
client package.

## Security limitations

- The API currently has **no authentication or authorization**. The audit
  submission, individual-record, and history endpoints must only be used in a
  local or otherwise trusted environment.
- Audit retrieval and history responses include complete transcripts. Do not
  expose the service to an untrusted network or use real customer data without
  appropriate access controls, privacy review, and data-handling safeguards.
- No credentials or external service tokens are required. The local SQLite
  database is ignored by Git; confirm it is not staged before sharing the
  project.

## Limitations and future enhancements

- Policy detection uses explicit regular expressions, not semantic language
  understanding. Negation, context, paraphrases, and multilingual calls can
  still produce missed findings or false positives.
- Risk-disclaimer detection is heuristic and does not determine whether a
  disclaimer is complete or legally sufficient.
- Unlabeled transcripts are assumed to be agent speech because speaker identity
  cannot be determined from plain text.
- Reusing a call ID is rejected; versioning and multi-audit history per call
  could be added if the workflow requires it.
- Future work could add authentication and authorization, configurable policy
  rules, broader transcript formats, human-review feedback, report exports, and
  a review interface. These features are not currently implemented.
