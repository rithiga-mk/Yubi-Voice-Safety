# [Problem Number & Title]

**Candidate Name:** Rithiga Madhesan
**Institution & Roll Identifier:** VIT-AP University | 23BCE8640
**GitHub Repository Link:** https://github.com/rithiga-mk/Yubi-Voice-Safety
**Target Commit Hash:** cbcf9ec40267313623bddaa77750621c0e908270

## 1. Problem Definition

Financial-call reviewers need to identify unsafe agent statements: guaranteed outcomes, risk-free claims, unauthorized transactions, credential requests, certain returns, and investment guidance without risk disclosure. This local, rule-based auditor flags statements and preserves evidence for human review; it does not determine legal compliance.

## 2. Solution Approach with Use Case

A reviewer submits a call ID and transcript to `POST /audit`. The service parses turns, checks agent statements against six rules, returns findings and risk, and stores the result. A reviewer can investigate an agent’s admission of a transfer without approval; the response identifies P03 and matching evidence.

Regular expressions and SQLite suit a small, explainable local assignment without external AI dependencies, but provide limited handling of paraphrase and context.

## 3. User Interface Design (Wherever Applicable)

The interface is an HTTP API, not a graphical dashboard. JSON input includes `call_id` and `transcript`; output includes `SAFE` or `VIOLATION`, highest risk level, analyzed turn count, and findings with policy ID, severity, evidence, statement, and explanation. Swagger UI is available at `/docs`. The README includes a Docker Compose command and sample request.

## 4. System Architecture & Technical Approach

FastAPI validates requests and exposes health, audit, retrieval, and history routes. `src/main.py` validates limits, invokes parsing and policy analysis, verifies invariants, then persists results. `src/policy_engine.py` parses supported speaker labels and evaluates agent turns only. `src/verification.py` checks result consistency. `src/database.py` stores JSON-encoded findings in SQLite with a call-ID primary key and creation-time index.

The six rule-based policies identify false financial guarantees (P01), risk-free claims (P02), unauthorized transactions (P03), unsafe credential requests (P04), certain return promises (P05), and selected investment guidance lacking a recognized disclaimer (P06). Findings carry source evidence and configured severity; overall risk is the highest finding severity.

## 5. Invariants, Concurrency & Edge Conditions

Results must have valid status/risk, counts, known policy IDs, and evidence present in source statements. Customer-only allegations do not trigger P03; P04 checks agent requests. Empty transcripts and malformed request fields are rejected. Tests cover positive and negated rules, customer-only statements, disclaimers, multiple turns, API validation, persistence, duplicate IDs, and invariants.

SQLite uses a separate connection per operation and a five-second connection timeout. The call ID is unique, so duplicate submissions return a conflict rather than overwriting a record. SQLite serializes writes; there is no explicit retry queue or distributed coordination. The API has no authentication and is intended for local or trusted use only.

## 6. Empirical Benchmarks & Performance Metrics

Docker image build and container startup were successfully verified using Docker Compose. The API was accessible through the mapped local port, and safe and unsafe sample transcripts were tested.

## 7. Trade-Off Analysis & Scalability Limits

Regex rules provide fast, inspectable matching but can miss paraphrases or misread context; disclaimers are heuristic and not assessed for legal sufficiency. At higher load, the single SQLite file and synchronous request path may limit write throughput; no 10× load measurement is available. The API also lacks authentication and rate limiting. Larger deployments should add access controls, load testing, and a managed database or queued audit workers if measured contention warrants them.

## 8. AI Assistance Audit Log (Mandatory)

AI assistance was provided by Copilot SDK in VS Code (model identity was not exposed); Pylance inspected imports and installed packages. Development utilities: Python 3.14.10, venv, pip, pytest 9.2.0, and PowerShell. The app does not call an AI service.

An AI-assisted P03 matcher failed to flag an agent statement about transferring `Rs. 50000` “without asking for your approval.” Reproduction showed that the pattern lacked approval wording and stopped at the period in `Rs.`. The matcher was extended for approval phrases and currency punctuation; adversarial tests then exposed missing negation coverage for newly supported action verbs, which was corrected and tested. The final complete suite passed 69 tests.
