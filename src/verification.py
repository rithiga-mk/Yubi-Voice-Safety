
from src.policy_engine import POLICIES


VALID_POLICY_IDS = {policy.policy_id for policy in POLICIES} | {"P06"}
VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
SEVERITY_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


def verify_audit_result(result):
    """
    Verify that an audit result follows the required system invariants.
    Returns whether the result is valid and any errors found.
    """

    errors = []

    if not isinstance(result, dict):
        return {
            "valid": False,
            "errors": ["Audit result must be a dictionary."]
        }

    call_id = result.get("call_id")
    if not isinstance(call_id, str) or not call_id.strip():
        errors.append("Missing or invalid call ID.")

    status = result.get("status")
    if status not in {"SAFE", "VIOLATION"}:
        errors.append("Invalid audit status.")

    analyzed_turns = result.get("analyzed_turns")
    if (
        not isinstance(analyzed_turns, int)
        or isinstance(analyzed_turns, bool)
        or analyzed_turns < 0
    ):
        errors.append("Invalid analyzed turn count.")

    violations = result.get("violations")
    if not isinstance(violations, list):
        errors.append("Violations must be a list.")
        violations = []

    violation_count = result.get("violation_count")
    if (
        not isinstance(violation_count, int)
        or isinstance(violation_count, bool)
        or violation_count != len(violations)
    ):
        errors.append("Violation count does not match violation records.")

    if status in {"SAFE", "VIOLATION"}:
        expected_status = "VIOLATION" if violations else "SAFE"
        if status != expected_status:
            errors.append("Audit status does not match violation records.")

    risk_level = result.get("risk_level")
    if risk_level not in VALID_SEVERITIES:
        errors.append("Invalid risk level.")
    elif violations:
        severities = [
            item.get("severity")
            for item in violations
            if isinstance(item, dict) and item.get("severity") in SEVERITY_RANK
        ]
        if severities and risk_level != max(severities, key=SEVERITY_RANK.get):
            errors.append("Risk level does not match the highest violation severity.")
    elif risk_level != "LOW":
        errors.append("A result without violations must have LOW risk.")

    for index, violation in enumerate(violations):
        if not isinstance(violation, dict):
            errors.append(f"Violation {index}: Invalid record.")
            continue

        policy_id = violation.get("policy_id")
        severity = violation.get("severity")
        evidence = violation.get("evidence")
        statement = violation.get("full_statement")
        explanation = violation.get("explanation")

        if policy_id not in VALID_POLICY_IDS:
            errors.append(f"Violation {index}: Unknown policy ID.")

        if severity not in VALID_SEVERITIES:
            errors.append(f"Violation {index}: Invalid severity.")

        if not isinstance(evidence, str) or not evidence.strip():
            errors.append(f"Violation {index}: Missing evidence.")

        if not isinstance(statement, str) or not statement.strip():
            errors.append(f"Violation {index}: Missing original statement.")
        elif isinstance(evidence, str) and evidence not in statement:
            errors.append(f"Violation {index}: Evidence not found in statement.")
        if not isinstance(explanation, str) or not explanation.strip():
            errors.append(f"Violation {index}: Missing explanation.")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }
