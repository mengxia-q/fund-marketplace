"""Queue priority for conversations waiting for an agent.

Fixed rules over what the customer wrote, so an agent can see why a conversation is ranked where it
is. The console raises a normal conversation to high once the customer has waited five minutes.
"""
import re
from typing import Iterable

URGENT = "urgent"
HIGH = "high"
NORMAL = "normal"
RANK = {URGENT: 0, HIGH: 1, NORMAL: 2}

_MONEY = r"(dividend|payment|redemption|withdrawal|refund|money|transfer|deposit|proceeds)s?"
_NOT_THERE = (r"(late|missing|delayed|not (arrived|received|paid|credited)|never (arrived|came)"
              r"|has ?n[o']t (arrived|come)|did ?n[o']t (arrive|come))")

# Money that has not arrived, or the account may be in someone else's hands.
_URGENT_RULES = [
    (re.compile(rf"\b{_MONEY}\b[^.?!]{{0,40}}\b{_NOT_THERE}", re.I), "Payment problem"),
    (re.compile(rf"\b(where is|have ?n[o']t (received|got)|did ?n[o']t (receive|get)|never (received|got))\b"
                rf"[^.?!]{{0,30}}\b{_MONEY}\b", re.I), "Payment problem"),
    (re.compile(r"\b(charged|debited|deducted) twice\b|\bdouble[- ]charged?\b|\bwrong amount\b", re.I),
     "Wrong amount"),
    (re.compile(r"\bunauthori[sz]ed\b|\bfraud|\bscam|\bstolen\b|\bhacked\b|\bsomeone (else )?(logged|accessed|used)",
                re.I), "Account security"),
    (re.compile(r"\b(can(no|'|’| no)t|unable to) (withdraw|redeem|sell|access my account|log ?in|sign ?in)\b", re.I),
     "Cannot use account"),
]

_HIGH_RULES = [
    (re.compile(r"\burgent|\basap\b|\bimmediately\b|\bright now\b", re.I), "Asks for urgency"),
    (re.compile(r"\bcomplain|\bunacceptable\b|\bridiculous\b|\bfrustrat|\bangry\b|\bterrible\b|\bescalate\b",
                re.I), "Complaint"),
]


def classify(customer_messages: Iterable[str]) -> dict:
    """{"priority": urgent|high|normal, "priority_reason": short label or ""}."""
    text = "\n".join(m for m in customer_messages if m)
    for rules, level in ((_URGENT_RULES, URGENT), (_HIGH_RULES, HIGH)):
        for pattern, reason in rules:
            if pattern.search(text):
                return {"priority": level, "priority_reason": reason}
    return {"priority": NORMAL, "priority_reason": ""}
