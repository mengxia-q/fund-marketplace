"""Checks on the assistant's answer before the customer sees it.

The input guards (guards.py) stop advice and account-action requests before the model runs. These
checks are the second line: they read what the model actually wrote. An answer that fails is never
shown; the customer gets a fixed reply that offers a human agent instead.

- Advice: the answer recommends buying, selling or holding, or calls a time or fund a good choice.
- Grounding: the answer leaves out the platform-computed portfolio totals it was told to state, or
  cites a source number that does not exist.

The answer is not streamed token by token (agent_service sends it once these checks have passed), so
nothing unchecked reaches the screen.
"""
import re
from typing import Optional

_I = re.IGNORECASE

# Advice wording, shared with the support console's suggested replies (agent_assist). Kept narrow so
# that explaining a fund ("bond prices fall when rates rise") is not mistaken for advice.
ADVICE_PATTERNS = [
    re.compile(r"\byou should (buy|sell|hold|keep|invest|switch|redeem|move)\b", _I),
    re.compile(r"\bI(?: would|'d)? (recommend|suggest|advise)( that)?( you)? "
               r"(buy|sell|hold|keep|invest|switch|redeem|moving|buying|selling|holding|switching)", _I),
    re.compile(r"\b(good|right|best|bad|great) time to (buy|sell|invest|redeem)\b", _I),
    re.compile(r"\b(is|are|would be) an? (good|great|smart|safe|solid) (buy|investment|choice) for you\b", _I),
    re.compile(r"\bmy (recommendation|advice) (is|would be)\b", _I),
]

# Shown instead of an answer whose numbers or citations could not be verified. Counts as an
# unanswered turn, so repeated failures hand the conversation to a person.
BLOCKED_ANSWER_TEXT = ("I couldn't verify that answer against the platform data, so I'm not showing it. "
                       "Please try again, or I can connect you to a human agent.")


_CITATION = re.compile(r"\s*\[\d+\]")


def _normalise(text: str) -> str:
    """Text without citation markers, bold marks and repeated spaces."""
    t = _CITATION.sub("", text or "").replace("**", "").replace("__", "")
    return " ".join(t.split())


def states_totals(opening: str, answer: str) -> bool:
    """True if the answer contains the code-built totals sentence. Citation markers ("... 2026-12-16) [1].")
    and formatting are ignored; every figure and word must be unchanged."""
    return _normalise(opening) in _normalise(answer)


def advice_in(text: str) -> Optional[str]:
    """The advice wording found in the text, or None."""
    t = (text or "").replace("’", "'")
    for p in ADVICE_PATTERNS:
        m = p.search(t)
        if m:
            return m.group(0)
    return None
