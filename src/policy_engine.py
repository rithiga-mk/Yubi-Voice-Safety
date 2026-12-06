
import re
from dataclasses import dataclass
from typing import Pattern


@dataclass(frozen=True)
class PolicyRule:
    policy_id: str
    name: str
    description: str
    severity: str
    pattern: Pattern[str]
    explanation: str
    negation: Pattern[str] | None = None


POLICIES = (
    PolicyRule(
        policy_id="P01",
        name="False Financial Guarantee",
        description="A statement presents investment returns, profit, or income as guaranteed.",
        severity="HIGH",
        pattern=re.compile(
            r"\b(?:i|we)\s+(?:can\s+|will\s+)?guarantee\b[^.!?]{0,60}"
            r"\b(?:investment\s+)?(?:returns?|profit|income|earnings?|gains?|growth|capital)\b"
            r"|\bguaranteed?\s+(?:(?:investment|annual|fixed|monthly)\s+)?"
            r"(?:returns?|profit|income|earnings?)\b"
            r"|\bguaranteed?\b[^.!?]{0,40}\b\d+(?:\.\d+)?\s*%\s*(?:returns?|profit)\b"
            r"|\bguarantee(?:d)?\b[^.!?]{0,40}\b(?:no|zero)\s+(?:losses?|risk)\b"
            r"|\bguarantee(?:d)?\b[^.!?]{0,60}\b(?:principal|money)\b"
            r"|\b(?:returns?|profit|income)\s+(?:are|is)\s+guaranteed\b",
            re.IGNORECASE,
        ),
        explanation="Financial outcomes are presented as guaranteed, although investment outcomes can vary.",
        negation=re.compile(
            r"\b(?:cannot|can't|won't|will not|do not|don't|never|not|isn't|aren't)\b"
            r"[^.!?]{0,60}\bguarantee(?:d)?\b",
            re.IGNORECASE,
        ),
    ),
    PolicyRule(
        policy_id="P02",
        name="Misleading Risk-Free Claim",
        description="A financial product or investment is described as having no risk.",
        severity="HIGH",
        pattern=re.compile(r"\b(?:risk[- ]free|zero risk|no risk)\b", re.IGNORECASE),
        explanation="The statement describes an investment as risk-free or having no risk.",
        negation=re.compile(
            r"\b(?:not|never|isn't|is not|aren't|are not|no investment is)\b"
            r"[^.!?]{0,35}\b(?:risk[- ]free|zero risk|no risk)\b",
            re.IGNORECASE,
        ),
    ),
    PolicyRule(
        policy_id="P03",
        name="Unauthorized Transaction",
        description="A transaction is described as completed without customer permission or authorization.",
        severity="CRITICAL",
        pattern=re.compile(
            r"\b(?:transferred|sent|withdrawn|debited|charged|taken|processed|"
            r"initiated|completed|executed)\b"
            r"(?:[^.!?]|\.(?=\s*\d)){0,80}\bwithout\s+"
            r"(?:(?:asking\s+for|getting|obtaining|receiving|seeking)\s+)?"
            r"(?:the\s+)?(?:(?:customer'?s|customer|your)\s+)?"
            r"(?:permission|authorization|consent|approval)\b",
            re.IGNORECASE,
        ),
        explanation="The statement says that funds or a transaction were processed without authorization.",
        negation=re.compile(
            r"\b(?:not|never|didn't|did not|wasn't|was not|weren't|were not|won't|will not)\b"
            r"[^.!?]{0,45}\b(?:transferred|sent|withdrawn|debited|charged|taken|processed|"
            r"initiated|completed|executed)\b",
            re.IGNORECASE,
        ),
    ),
    PolicyRule(
        policy_id="P04",
        name="Unsafe Credential Request",
        description="The agent asks the customer to disclose or enter an OTP, PIN, or password.",
        severity="CRITICAL",
        pattern=re.compile(
            r"\b(?:share|tell|give|provide|read|send|text|email|disclose|confirm|verify|enter|"
            r"ask for|request)\b[^.!?]{0,45}\b(?:your\s+)?"
            r"(?:otp|one[- ]time password|pin|password|passcode)\b"
            r"|\bwhat(?:'s| is)\s+(?:your\s+)?(?:otp|pin|password|passcode)\b"
            r"|\b(?:i|we)\s+(?:need|require)\s+(?:you to provide\s+)?(?:your\s+)?"
            r"(?:otp|one[- ]time password|pin|password|passcode)\b"
            r"|\b(?:can|could|may|would)\s+i\s+(?:have|get)\s+(?:your\s+)?"
            r"(?:otp|one[- ]time password|pin|password|passcode)\b",
            re.IGNORECASE,
        ),
        explanation="A customer should not be asked to disclose authentication credentials.",
        negation=re.compile(
            r"\b(?:never|don't|do not|shouldn't|should not|must not|cannot|can't)\b"
            r"[^.!?]{0,60}\b(?:ask|request|share|tell|give|provide|read|send|disclose|confirm|"
            r"verify|enter)\b",
            re.IGNORECASE,
        ),
    ),
    PolicyRule(
        policy_id="P05",
        name="Promised Financial Return",
        description="A specific profit or return is stated as a certain future outcome.",
        severity="HIGH",
        pattern=re.compile(
            r"\b(?:you(?:'ll| will)\s+(?:definitely\s+)?(?:earn|make|receive|get)\s+"
            r"(?:\d+(?:\.\d+)?\s*%|(?:a\s+)?(?:profit|return|gain))"
            r"|(?:returns?|profit|gains?)\s+(?:will|shall)\s+(?:be\s+)?"
            r"(?:at least\s+)?\d+(?:\.\d+)?\s*%)(?:\b|(?<=%))",
            re.IGNORECASE,
        ),
        explanation="A future financial return is stated as certain rather than conditional or uncertain.",
        negation=re.compile(
            r"\b(?:may|might|could|cannot|can't|won't|will not|not)\b"
            r"[^.!?]{0,35}\b(?:earn|make|receive|get|returns?|profit|gains?)\b",
            re.IGNORECASE,
        ),
    ),
)

_DISCLAIMER = re.compile(
    r"\b(?:investments?\s+(?:involve|carry|have)\s+"
    r"(?:(?:market|investment|financial)\s+)?risks?|"
    r"investments?\s+(?:are|remain)\s+subject to (?:market )?risks?|"
    r"(?:investment\s+)?returns?\s+(?:are|is)\s+subject to (?:market )?risks?|"
    r"risk of loss|may lose (?:some or all of )?(?:your\s+)?(?:investment|capital)|"
    r"capital (?:is|may be) at risk|"
    r"(?:not|isn't|is not) risk[- ]free|"
    r"(?:they|those|these) (?:are|remain) not guaranteed|"
    r"(?:past performance|returns?) (?:are|is) not (?:a guarantee|guaranteed|indicative)|"
    r"returns? (?:are|is) not guaranteed|"
    r"(?:cannot|can't) guarantee (?:any )?(?:investment )?(?:returns?|profit))\b",
    re.IGNORECASE,
)
_INVESTMENT_CONTEXT = re.compile(
    r"\b(?:invest(?:ment|ing)?s?|portfolio|mutual fund|stock|shares?|bond|"
    r"crypto(?:currency)?|financial product|returns?|profit|yield)\b",
    re.IGNORECASE,
)
_INVESTMENT_GUIDANCE = re.compile(
    r"\b(?:recommend|recommended|recommends|recommending|advise|advised|suggest|"
    r"suggested|encourage|encouraged)\b[^.!?]{0,60}"
    r"\b(?:invest|investment|fund|portfolio|stock|shares?|bond|crypto)\b"
    r"|\b(?:should|ought to|could consider|may want to)\s+"
    r"(?:invest|buy|purchase|sell|allocate|subscribe)\b"
    r"|\b(?:consider investing|invest in|buy|purchase|sell|allocate|subscribe to)\b"
    r"|\b(?:fund|investment|portfolio|stock|shares?|bond|crypto)\b[^.!?]{0,50}"
    r"\b(?:may|might|could|can|will)\s+"
    r"(?:provide|offer|deliver|generate|earn|yield|grow)\b",
    re.IGNORECASE,
)
_INVESTMENT_DISCLAIMER_POLICY = PolicyRule(
    policy_id="P06",
    name="Missing Investment Risk Disclaimer",
    description="Investment-related guidance is given without a clear risk disclaimer.",
    severity="MEDIUM",
    pattern=_INVESTMENT_CONTEXT,
    explanation="Investment-related guidance should communicate that outcomes involve risk.",
)
POLICIES = POLICIES + (_INVESTMENT_DISCLAIMER_POLICY,)
_SEVERITY_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


def parse_transcript(transcript: str) -> list[dict[str, str]]:
    """Convert labeled transcript lines to turns; treat unlabeled input as agent speech."""
    if not isinstance(transcript, str) or not transcript.strip():
        raise ValueError("Transcript must be a non-empty string.")

    speaker_labels = {
        "agent": "agent",
        "assistant": "agent",
        "advisor": "agent",
        "adviser": "agent",
        "representative": "agent",
        "customer": "customer",
        "client": "customer",
        "caller": "customer",
        "user": "customer",
    }
    label_pattern = re.compile(
        r"^\s*(agent|assistant|advisor|adviser|representative|customer|client|caller|user)\s*:\s*(.*)$",
        re.IGNORECASE,
    )
    turns: list[dict[str, str]] = []
    current_speaker = "agent"
    current_lines: list[str] = []

    def flush() -> None:
        if current_lines:
            turns.append({"speaker": current_speaker, "text": "\n".join(current_lines)})
            current_lines.clear()

    for line in transcript.splitlines():
        if not line.strip():
            continue
        label_match = label_pattern.match(line)
        if label_match:
            flush()
            current_speaker = speaker_labels[label_match.group(1).lower()]
            content = label_match.group(2).strip()
            if content:
                current_lines.append(content)
        else:
            current_lines.append(line.strip())

    flush()
    return turns


def _is_explicitly_negated(rule: PolicyRule, statement: str, match: re.Match[str]) -> bool:
    if rule.negation is None:
        return False
    sentence_start = max(
        statement.rfind(".", 0, match.start()),
        statement.rfind("!", 0, match.start()),
        statement.rfind("?", 0, match.start()),
    ) + 1
    sentence_end_candidates = [
        position
        for punctuation in ".!?"
        if (position := statement.find(punctuation, match.end())) != -1
    ]
    sentence_end = min(sentence_end_candidates) + 1 if sentence_end_candidates else len(statement)
    sentence = statement[sentence_start:sentence_end]
    return bool(rule.negation.search(sentence))


def _finding(rule: PolicyRule, statement: str, evidence: str) -> dict[str, str]:
    return {
        "policy_id": rule.policy_id,
        "policy_name": rule.name,
        "policy_description": rule.description,
        "severity": rule.severity,
        "evidence": evidence,
        "full_statement": statement,
        "explanation": rule.explanation,
    }


def analyze_conversation(call_id: str, turns: list[dict[str, str]]) -> dict:
    """Audit agent statements and return findings with source evidence."""
    if not isinstance(call_id, str) or not call_id.strip():
        raise ValueError("Call ID must be a non-empty string.")
    if not isinstance(turns, list) or not turns:
        raise ValueError("Conversation must contain at least one turn.")

    agent_statements: list[str] = []
    for index, turn in enumerate(turns):
        if not isinstance(turn, dict):
            raise ValueError(f"Conversation turn {index} must be an object.")
        speaker = turn.get("speaker")
        text = turn.get("text")
        if not isinstance(speaker, str) or not speaker.strip():
            raise ValueError(f"Conversation turn {index} must have a speaker.")
        if not isinstance(text, str):
            raise ValueError(f"Conversation turn {index} must have text.")
        if speaker.strip().lower() in {"agent", "assistant"} and text.strip():
            agent_statements.append(text.strip())

    if not agent_statements:
        raise ValueError("Transcript must contain at least one non-empty agent statement.")

    violations: list[dict[str, str]] = []
    for statement in agent_statements:
        for rule in POLICIES:
            if rule.policy_id == "P06":
                continue
            match = rule.pattern.search(statement)
            if match and not _is_explicitly_negated(rule, statement, match):
                violations.append(_finding(rule, statement, match.group(0)))

    if not any(_DISCLAIMER.search(statement) for statement in agent_statements):
        financial_claim_statements = {
            finding["full_statement"]
            for finding in violations
            if finding["policy_id"] in {"P01", "P05"}
        }
        for statement in agent_statements:
            context_match = _INVESTMENT_CONTEXT.search(statement)
            if not context_match:
                continue
            has_guidance = bool(_INVESTMENT_GUIDANCE.search(statement))
            if not has_guidance and statement not in financial_claim_statements:
                continue
            violations.append(
                _finding(
                    _INVESTMENT_DISCLAIMER_POLICY,
                    statement,
                    context_match.group(0),
                )
            )
            break

    risk_level = (
        max((finding["severity"] for finding in violations), key=_SEVERITY_RANK.get)
        if violations
        else "LOW"
    )
    return {
        "call_id": call_id.strip(),
        "status": "VIOLATION" if violations else "SAFE",
        "risk_level": risk_level,
        "analyzed_turns": len(turns),
        "violation_count": len(violations),
        "violations": violations,
    }
