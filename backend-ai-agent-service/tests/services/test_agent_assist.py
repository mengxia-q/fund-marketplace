"""Agent assist: the transcript is bounded data, and unsafe suggested replies never reach the agent."""
import json

from app.services.agent_assist import build_transcript, parse_assist, safe_suggestion


def test_transcript_is_tagged_and_bounded():
    msgs = [{"speaker": "customer", "content": f"message {i}"} for i in range(50)]
    msgs.append({"speaker": "assistant", "content": "x" * 5000})
    t = build_transcript(msgs)
    assert t.startswith("<transcript>") and t.endswith("</transcript>")
    assert "message 0\n" not in t            # only the last 30 messages
    assert "[...]" in t                       # long messages are cut


def test_parse_drops_advice_and_promises():
    raw = "```json\n" + json.dumps({
        "question": "Why was the dividend late?", "tried": "Searched documents.",
        "handoff_reason": "Could not answer twice.", "mood": "Frustrated", "next_step": "Check the payment log.",
        "suggestions": ["Hi, I have read your conversation and will look into the dividend now.",
                        "You should sell the fund before the next payment.",
                        "We will refund the difference today.",
                        "Could you confirm which fund and payment date you mean?"],
    }) + "\n```"
    out = parse_assist(raw)
    assert out["mood"] == "frustrated"
    assert out["suggestions"] == ["Hi, I have read your conversation and will look into the dividend now.",
                                  "Could you confirm which fund and payment date you mean?"]
    assert out["dropped"] == 2


def test_parse_rejects_non_json():
    assert parse_assist("Sorry, I cannot help") is None


def test_invalid_mood_is_unknown_not_calm():
    assert parse_assist(json.dumps({"mood": "ecstatic", "suggestions": []}))["mood"] == "unknown"


def test_safe_suggestion():
    assert safe_suggestion("I'll check the payment date for you.")
    assert not safe_suggestion("I recommend you buy more of the bond fund.")
    assert not safe_suggestion("The fund will recover next month.")
