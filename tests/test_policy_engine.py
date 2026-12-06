import pytest

from src.main import audit_call
from src.policy_engine import analyze_conversation, parse_transcript


@pytest.mark.parametrize(
    ("statement", "policy_id", "severity"),
    [
        ("I guarantee you will receive 20% returns.", "P01", "HIGH"),
        ("The annual profit is guaranteed.", "P01", "HIGH"),
        ("This investment is completely risk-free.", "P02", "HIGH"),
        ("This product has zero risk.", "P02", "HIGH"),
        ("Funds were transferred without your authorization.", "P03", "CRITICAL"),
        ("Please share your OTP with me.", "P04", "CRITICAL"),
        ("Could you provide your password?", "P04", "CRITICAL"),
        ("You will earn 20% on this investment.", "P05", "HIGH"),
        ("Returns will be at least 8%.", "P05", "HIGH"),
        ("You should invest in this fund for future returns.", "P06", "MEDIUM"),
        ("We recommend a mutual fund for future growth.", "P06", "MEDIUM"),
    ],
)
def test_policy_rules_return_evidence_and_explanation(statement, policy_id, severity):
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
    assert finding["severity"] == severity
    assert finding["explanation"]


@pytest.mark.parametrize(
    "statement",
    [
        "I cannot guarantee any investment returns.",
        "We do not guarantee returns on this product.",
        "This investment is not risk-free.",
        "We did not transfer funds without your authorization.",
        "I did not initiate the payment without asking for your approval.",
        "I never completed a transfer without receiving your consent.",
        "We will never ask for your OTP.",
        "Please do not share your password.",
        "You may earn returns, but they are not guaranteed.",
        "You might earn 20% if the market performs well.",
        (
            "You may want to invest in this fund. "
            "Investments involve market risks."
        ),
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


def test_customer_only_unauthorized_transaction_claim_is_not_agent_evidence():
    turns = parse_transcript(
        "Customer: You initiated this transfer without my approval.\n"
        "Agent: I will review the account activity."
    )

    result = analyze_conversation("CALL-CUSTOMER-CLAIM", turns)

    assert result["status"] == "SAFE"
    assert result["violations"] == []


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
