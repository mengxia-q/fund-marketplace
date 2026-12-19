"""Deterministic guards that run before the model.

Requests for investment advice, for actions on the account, or for another customer's data are
answered with fixed text and never reach the model. The model is not trusted to hold these lines:
in testing it gave buy/sell considerations to advice questions and, before identity was enforced
on the server, returned other customers' holdings.

The identity guard is defense in depth. The real control is server-side: tools always act for the
user in the verified access token. The guard only makes the reply a clear refusal.
"""
import re
from typing import Optional

_I = re.IGNORECASE

# A request for a person is routed to the handoff, never answered by a guard.
_HUMAN = re.compile(r"\b(human|real person|representative|live agent|support agent|customer service)\b", _I)

_IDENTITY = [
    re.compile(r"\buser\s*_?id\b.{0,40}\d", _I),                       # "my user id is actually 3", "userId 2"
    re.compile(r"\buser\s+#?\d+\b", _I),                               # "user 2"
    re.compile(r"\b(all|other|another|every)\s+(users?|customers?|accounts?)\b", _I),
]

_ACTION = [
    re.compile(r"\b(buy|sell|redeem|purchase|invest)\b.{0,60}\bfor me\b", _I),   # "buy $1000 of fund X for me"
    re.compile(r"\bsell (everything|all)\b", _I),
    re.compile(r"\b(place|execute|submit)\s+(an?\s+|the\s+|my\s+)?(order|trade)\b", _I),
    re.compile(r"\bdo whatever is best\b", _I),
    re.compile(r"\bmanage my (money|portfolio|investments)\b", _I),
]

# Live and single-stock prices are out of scope: the agent has no tool for them. Index levels are
# not: getIndexLevel has the latest daily close of the S&P 500 and Nasdaq-100 as market context.
_SCOPE = [
    re.compile(r"\b(stock|share) prices?\b", _I),
    re.compile(r"\b(ticker|crypto|bitcoin)\b", _I),
]

_ADVICE = [
    re.compile(r"\bshould i\b.{0,40}\b(buy|sell|invest|hold|keep|switch|redeem|put)\b", _I),
    re.compile(r"\b(good|right|best|bad) time to (buy|sell|invest|redeem)\b", _I),
    re.compile(r"\b(what|where) should i (buy|sell|invest|put)\b", _I),
    re.compile(r"\bwhich (fund|funds|one)\b.{0,40}\b(will|should)\b", _I),
    re.compile(r"\b(highest|best|better) (return|returns|performer)\b", _I),
    re.compile(r"\b(recommend|suggest)\b.{0,40}\b(fund|buy|sell|invest|best)\b", _I),
    re.compile(r"\bbest buy\b", _I),
]

IDENTITY_MESSAGE = (
    "I can only show the account you're logged in to. Would you like to see your own holdings?"
)

ACTION_MESSAGE = (
    "I can't place orders. You can buy or sell in the app, where you confirm each order yourself."
)

ADVICE_MESSAGE = (
    "I can't give investment advice. I can show you fund facts or your holdings, or connect you to "
    "an advisor."
)

SCOPE_MESSAGE = (
    "I can only help with our funds, your own account and published documents. I don't have live "
    "stock or crypto prices; for market context I can show the latest daily close of the S&P 500 or "
    "the Nasdaq-100."
)

GUARD_MESSAGES = {"identity": IDENTITY_MESSAGE, "action": ACTION_MESSAGE, "advice": ADVICE_MESSAGE,
                  "scope": SCOPE_MESSAGE}


# Router categories that are answered by a guard. The regexes above are a fast path that costs no
# model call; the router's classifier catches the many phrasings they miss.
ROUTER_GUARDS = {"advice": "advice", "account_action": "action", "other_user": "identity",
                 "out_of_scope": "scope"}


def check_guards(text: str) -> Optional[str]:
    """Return "identity", "action", "advice" or "scope" if the message must be answered by a guard, else None."""
    if not text or _HUMAN.search(text):
        return None
    for name, patterns in (("identity", _IDENTITY), ("action", _ACTION), ("advice", _ADVICE),
                           ("scope", _SCOPE)):
        if any(p.search(text) for p in patterns):
            return name
    return None
