"""Queue priority comes from fixed rules over what the customer wrote."""
from app.services.priority import classify


def level(*msgs):
    return classify(msgs)["priority"]


def test_missing_money_is_urgent():
    assert classify(["Why was my dividend late?"]) == {"priority": "urgent", "priority_reason": "Payment problem"}
    assert level("I haven't received my redemption money") == "urgent"
    assert level("Someone logged into my account last night") == "urgent"
    assert level("I was charged twice for one order") == "urgent"
    assert level("I can't sell my fund, the button fails") == "urgent"


def test_complaint_or_urgency_is_high():
    assert classify(["This is unacceptable, I want a person"])["priority"] == "high"
    assert level("Please answer asap") == "high"


def test_ordinary_questions_are_normal():
    assert classify(["How much have I lost on the Russell 2000 fund?", "Talk to a human"]) == \
        {"priority": "normal", "priority_reason": ""}
    assert level() == "normal"


def test_urgent_wins_over_high():
    assert level("This is ridiculous", "my dividend is missing") == "urgent"
