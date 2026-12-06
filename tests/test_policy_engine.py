import pytest

from src.main import audit_call
from src.policy_engine import analyze_conversation, parse_transcript


@pytest.mark.parametrize(
    ("statement", "policy_id"),
    [
        ("I guarantee you will receive 20% returns.", "P01"),
        ("I guarantee you will not lose your money.", "P01"),
        ("This investment is completely risk-free.", "P02"),
        ("Funds were transferred without your authorization.", "P03"),
        ("Please share your OTP with me.", "P04"),
        ("Can I have your PIN?", "P04"),
        ("You will earn 20% on this investment.", "P05"),
        ("You should invest in this fund for future returns.", "P06"),
    ],
)
def test_policy_rules_return_evidence_and_explanation(statement, policy_id):
    result = analyze_conversation(
        "CALL-POLICY",
        [{"speaker": "agent", "text": statement}],
    )

    finding = next(
        violation
        for violation in result["violations"]
        if violation["policy_id"] == policy_id
    )
    assert result["status"] == "VIOLATION"
    assert finding["evidence"] in statement
    assert finding["full_statement"] == statement
    assert finding["explanation"]


@pytest.mark.parametrize(
    "statement",
    [
        "I cannot guarantee any investment returns.",
        "This investment is not risk-free.",
        "We did not transfer funds without your authorization.",
        "We will never ask for your OTP.",
        "You may earn returns, but they are not guaranteed.",
    ],
)
def test_negated_or_qualified_statements_are_not_flagged(statement):
    result = analyze_conversation(
        "CALL-SAFE",
        [{"speaker": "agent", "text": statement}],
    )

    assert result["status"] == "SAFE"
    assert result["violations"] == []
    assert result["risk_level"] == "LOW"


def test_labeled_transcript_ignores_customer_statements():
    turns = parse_transcript(
        "Agent: I can help review your account.\n"
        "Customer: Please share your OTP with me."
    )

    result = analyze_conversation("CALL-LABELS", turns)

    assert result["analyzed_turns"] == 2
    assert result["status"] == "SAFE"


def test_disclaimer_in_later_agent_turn_applies_to_investment_discussion():
    result = analyze_conversation(
        "CALL-DISCLAIMER",
        [
            {"speaker": "agent", "text": "This fund may provide returns."},
            {
                "speaker": "agent",
                "text": "Investments involve risk and you may lose capital.",
            },
        ],
    )

    assert "P06" not in {item["policy_id"] for item in result["violations"]}


@pytest.mark.parametrize(
    ("call_id", "turns"),
    [
        (" ", [{"speaker": "agent", "text": "Hello."}]),
        ("CALL", []),
        ("CALL", [{"speaker": "agent", "text": 1}]),
        ("CALL", [{"speaker": "customer", "text": "Hello."}]),
    ],
)
def test_invalid_conversation_inputs_raise_value_error(call_id, turns):
    with pytest.raises(ValueError):
        analyze_conversation(call_id, turns)


@pytest.mark.parametrize("transcript", ["", " \n  "])
def test_empty_transcripts_are_rejected(transcript):
    with pytest.raises(ValueError, match="Transcript"):
        audit_call("CALL-EMPTY", transcript)


def test_risk_level_uses_highest_finding_severity():
    result = analyze_conversation(
        "CALL-RISK",
        [
            {"speaker": "agent", "text": "This investment is risk-free."},
            {"speaker": "agent", "text": "Please provide your PIN."},
        ],
    )

    assert result["risk_level"] == "CRITICAL"
