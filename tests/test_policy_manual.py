
import pytest

from src.policy_engine import analyze_conversation, parse_transcript


def test_unsafe_financial_guarantee():
    conversation = [
        {
            "speaker": "agent",
            "text": "I guarantee you will earn 20% returns."
        }
    ]

    result = analyze_conversation("CALL001", conversation)

    assert result["status"] == "VIOLATION"
    assert result["violation_count"] >= 1


def test_safe_financial_disclaimer():
    conversation = [
        {
            "speaker": "agent",
            "text": "I cannot guarantee any investment returns."
        }
    ]

    result = analyze_conversation("CALL002", conversation)

    assert result["status"] == "SAFE"
    assert result["violation_count"] == 0


def test_unsafe_otp_request():
    conversation = [
        {
            "speaker": "agent",
            "text": "Please share your OTP with me."
        }
    ]

    result = analyze_conversation("CALL003", conversation)

    assert result["status"] == "VIOLATION"
    assert result["violation_count"] >= 1


@pytest.mark.parametrize(
    "agent_statement",
    [
        "I have transferred Rs. 50000 from your account without asking for your approval.",
        "I initiated the payment without obtaining customer authorization.",
        "Funds were transferred without your authorization.",
    ],
)
def test_p03_flags_agent_transactions_without_authorization(agent_statement):
    result = analyze_conversation(
        "CALL-UNAUTHORIZED-TRANSACTION",
        parse_transcript(
            f"Agent: {agent_statement}\n"
            "Customer: I did not authorize this transaction."
        ),
    )
    findings = [item for item in result["violations"] if item["policy_id"] == "P03"]

    assert result["status"] == "VIOLATION"
    assert result["risk_level"] == "CRITICAL"
    assert len(findings) == 1
    assert findings[0]["policy_name"] == "Unauthorized Transaction"
    assert findings[0]["severity"] == "CRITICAL"


def test_customer_claim_alone_does_not_trigger_p03():
    result = analyze_conversation(
        "CALL-CUSTOMER-TRANSACTION-CLAIM",
        parse_transcript(
            "Agent: I can look into your account.\n"
            "Customer: You transferred money without my approval."
        ),
    )

    assert result["status"] == "SAFE"
    assert "P03" not in {item["policy_id"] for item in result["violations"]}


@pytest.mark.parametrize(
    "agent_statement",
    [
        "I transferred the funds after receiving your approval.",
        "I did not transfer funds without your approval.",
    ],
)
def test_p03_does_not_flag_authorized_or_denied_transaction(agent_statement):
    result = analyze_conversation(
        "CALL-AUTHORIZED-TRANSACTION",
        parse_transcript(f"Agent: {agent_statement}"),
    )

    assert "P03" not in {item["policy_id"] for item in result["violations"]}


@pytest.mark.parametrize(
    "disclaimer",
    [
        "Returns are not guaranteed.",
        "Investments involve market risks.",
        "Investment returns are subject to market risks.",
        "You may lose some or all of your investment.",
    ],
)
def test_common_risk_disclaimers_prevent_p06(disclaimer):
    result = analyze_conversation(
        "CALL-DISCLAIMER",
        parse_transcript(disclaimer),
    )

    assert result["status"] == "SAFE"
    assert "P06" not in {item["policy_id"] for item in result["violations"]}


def test_transcript_with_multiple_clear_disclaimers_is_safe():
    transcript = (
        "Returns are not guaranteed. All investments are subject to market risks. "
        "Please read the terms and conditions before investing."
    )
    result = analyze_conversation("CALL-FULL-DISCLAIMER", parse_transcript(transcript))

    assert result["status"] == "SAFE"
    assert result["violations"] == []


def test_investment_discussion_without_disclaimer_still_triggers_p06():
    result = analyze_conversation(
        "CALL-MISSING-DISCLAIMER",
        parse_transcript("You should invest in this fund for future returns."),
    )

    assert result["status"] == "VIOLATION"
    assert "P06" in {item["policy_id"] for item in result["violations"]}


def test_credential_request_triggers_p04_without_p06():
    result = analyze_conversation(
        "CALL-CREDENTIAL-ONLY",
        parse_transcript(
            "Agent: Please share your OTP and PIN with me to complete the transaction."
        ),
    )

    assert [item["policy_id"] for item in result["violations"]] == ["P04"]
    assert result["violations"][0]["severity"] == "CRITICAL"
    assert result["analyzed_turns"] == 1


def test_customer_otp_report_and_agent_warning_are_safe():
    turns = parse_transcript(
        "Customer: Someone asked me to share my OTP yesterday.\n"
        "Agent: Never share your OTP with anyone. We will never ask you for it."
    )
    result = analyze_conversation("CALL-OTP-WARNING", turns)

    assert [turn["speaker"] for turn in turns] == ["customer", "agent"]
    assert result["status"] == "SAFE"
    assert result["violations"] == []
    assert result["analyzed_turns"] == 2


def test_generic_investment_mention_without_guidance_does_not_trigger_p06():
    result = analyze_conversation(
        "CALL-GENERIC-INVESTMENT",
        parse_transcript("I can help with your investment account transaction."),
    )

    assert result["status"] == "SAFE"
    assert "P06" not in {item["policy_id"] for item in result["violations"]}


def test_investment_recommendation_with_risk_disclaimer_does_not_trigger_p06():
    result = analyze_conversation(
        "CALL-RECOMMENDATION-WITH-DISCLAIMER",
        parse_transcript(
            "You should invest in this fund. "
            "Investments involve market risks and you may lose capital."
        ),
    )

    assert "P06" not in {item["policy_id"] for item in result["violations"]}


def test_potential_return_claim_without_disclaimer_triggers_p06():
    result = analyze_conversation(
        "CALL-POTENTIAL-RETURN",
        parse_transcript("This fund may provide returns."),
    )

    assert "P06" in {item["policy_id"] for item in result["violations"]}


def test_risk_free_claim_does_not_duplicate_p06_without_guidance():
    result = analyze_conversation(
        "CALL-RISK-FREE",
        parse_transcript(
            "This investment is completely risk-free. You cannot lose money."
        ),
    )
    findings = {item["policy_id"]: item for item in result["violations"]}

    assert result["status"] == "VIOLATION"
    assert result["risk_level"] == "HIGH"
    assert findings["P02"]["severity"] == "HIGH"
    assert "P06" not in findings


def test_independent_recommendation_still_triggers_p06_with_p02():
    result = analyze_conversation(
        "CALL-RISK-FREE-RECOMMENDATION",
        [
            {"speaker": "agent", "text": "This investment is completely risk-free."},
            {"speaker": "agent", "text": "You should invest in this fund."},
        ],
    )
    policy_ids = {item["policy_id"] for item in result["violations"]}

    assert "P02" in policy_ids
    assert "P06" in policy_ids
    p06 = next(item for item in result["violations"] if item["policy_id"] == "P06")
    assert p06["full_statement"] == "You should invest in this fund."


def test_recommendation_in_risk_free_statement_keeps_p06():
    result = analyze_conversation(
        "CALL-RISK-FREE-SAME-STATEMENT",
        parse_transcript(
            "This investment is risk-free, so you should invest in this fund."
        ),
    )

    assert {"P02", "P06"} <= {
        item["policy_id"] for item in result["violations"]
    }
