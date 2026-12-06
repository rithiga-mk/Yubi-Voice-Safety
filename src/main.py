from src.policy_engine import analyze_conversation, parse_transcript
from src.verification import verify_audit_result
from src.database import initialize_database, save_audit_result


MAX_CALL_ID_LENGTH = 128
MAX_TRANSCRIPT_LENGTH = 50000


def audit_call(call_id: str, transcript: str) -> dict:
    if not isinstance(call_id, str) or not call_id.strip():
        raise ValueError("Call ID must be a non-empty string.")
    if len(call_id.strip()) > MAX_CALL_ID_LENGTH:
        raise ValueError(f"Call ID must be at most {MAX_CALL_ID_LENGTH} characters.")
    if not isinstance(transcript, str) or not transcript.strip():
        raise ValueError("Transcript must be a non-empty string.")
    if len(transcript) > MAX_TRANSCRIPT_LENGTH:
        raise ValueError(
            f"Transcript must be at most {MAX_TRANSCRIPT_LENGTH} characters."
        )

    initialize_database()
    turns = parse_transcript(transcript)
    result = analyze_conversation(call_id, turns)
    verification = verify_audit_result(result)
    if not verification["valid"]:
        raise RuntimeError(f"Audit verification failed: {verification['errors']}")
    save_audit_result(transcript, result)
    return result


if __name__ == "__main__":
    sample = "Agent: I guarantee you will receive 20% returns."
    print(audit_call("CALL001", sample))