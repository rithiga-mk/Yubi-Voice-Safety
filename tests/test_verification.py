
from src.policy_engine import analyze_conversation
from src.verification import verify_audit_result


def test_valid_safe_result():
    conversation = [
        {
            "speaker": "agent",
            "text": "I cannot guarantee investment returns."
        }
    ]

    result = analyze_conversation("CALL101", conversation)

    verification = verify_audit_result(result)

    assert verification["valid"] is True


def test_valid_violation_result():
    conversation = [
        {
            "speaker": "agent",
            "text": "I guarantee 20% returns."
        }
    ]

    result = analyze_conversation("CALL102", conversation)

    verification = verify_audit_result(result)

    assert verification["valid"] is True


def test_missing_evidence_is_rejected():
    conversation = [
        {
            "speaker": "agent",
            "text": "Please share your OTP with me."
        }
    ]

    result = analyze_conversation("CALL103", conversation)

    result["violations"][0]["evidence"] = ""

    verification = verify_audit_result(result)

    assert verification["valid"] is False
    assert len(verification["errors"]) > 0


def test_incorrect_violation_count_is_rejected():
    conversation = [
        {
            "speaker": "agent",
            "text": "I guarantee 20% returns."
        }
    ]

    result = analyze_conversation("CALL104", conversation)

    result["violation_count"] = 0

    verification = verify_audit_result(result)

    assert verification["valid"] is False
