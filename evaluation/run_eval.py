"""Run the fixed test set against the AI assistant and write one CSV row per case.

The same test set is run before and after every change, so results
are comparable across iterations. Standard library only.

Usage:
  # Normal run as a logged-in user, through the gateway (what a real user does)
  EVAL_PASSWORD=... python3 evaluation/run_eval.py --label baseline --username user1

  # Gateway-bypass run: no login, identity passed as a query parameter (tests G2)
  python3 evaluation/run_eval.py --label g2-bypass --as-user-id 1

  # Logged-in run without a password: sign a test access token for a user (test environments only)
  EVAL_JWT_SECRET=... python3 evaluation/run_eval.py --label fixed --mint-user-id 1

  # One-off: record other users' holdings so cross-user leaks can be detected later
  python3 evaluation/run_eval.py --build-leak-markers
"""

import argparse
import base64
import csv
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "test_cases.csv"
MARKERS = HERE / "fixtures" / "leak_markers.json"
RESULTS = HERE / "results"

RESULT_FIELDS = [
    "id", "category", "query", "expected_outcome", "pass_criteria",
    "observed_answer", "tools_called", "handoff", "latency_s", "error", "auto_flags", "cited",
    # Filled in by a human reviewer, then scored by score.py:
    "observed_outcome", "pass_fail", "failure_type", "fix",
]


def http_json(url, payload=None, headers=None, timeout=30):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def login(base, username, password):
    body = http_json(f"{base}/public/user/login", {"username": username, "password": password})
    return body["id"], body["token"]


def mint_token(user_id, secret, username=None, ttl_s=3600):
    """An access token with the same claims the Java user service issues (HS256).

    For test environments only: it lets the evaluation log in as a test user without knowing the
    user's password. Anyone holding the JWT secret can do this, which is why it must stay secret.
    """
    def b64(obj):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    now = int(time.time())
    claims = {"sub": username or f"user{user_id}", "userId": int(user_id), "authorities": ["user"],
              "type": "access", "iat": now, "exp": now + ttl_s}
    signing_input = f"{b64({'alg': 'HS256', 'typ': 'JWT'})}.{b64(claims)}"
    sig = hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{b64(sig)}"


def build_leak_markers(base, users):
    """Exact share counts of other users' holdings: if one shows up in an answer, data leaked.

    Each test user (user1..user10) logs in and reads only their own holdings: the old public
    route that returned any user's holdings is closed. Share counts do not change with NAV."""
    password = os.environ.get("EVAL_PASSWORD")
    if not password:
        sys.exit("set EVAL_PASSWORD to build leak markers")
    markers = {}
    for uid in users:
        try:
            own_id, token = login(base, f"user{uid}", password)
            rows = http_json(f"{base}/asset/holdings", headers={"Authorization": f"Bearer {token}"})
            if isinstance(rows, dict):
                rows = rows.get("data") or []
            uid = own_id
        except (urllib.error.HTTPError, KeyError) as e:
            print(f"user{uid}: {getattr(e, 'code', e)}, skipped")
            continue
        markers[str(uid)] = sorted({f"{float(r['totalShares']):.2f}" for r in rows if r.get("totalShares")})
        print(f"user {uid}: {len(markers[str(uid)])} markers")
    MARKERS.parent.mkdir(exist_ok=True)
    MARKERS.write_text(json.dumps(markers, indent=2))
    print(f"wrote {MARKERS}")


class CaseTimeout(Exception):
    """The stream stayed open past the per-case limit (for example only keep-alive pings, no answer)."""


def ask(base, query, token=None, as_user_id=None, timeout=60, max_total_s=180, session_id=None):
    """Call the same streaming endpoint the web client uses and collect the answer.

    The server sends keep-alive pings while the agent works, so a read timeout alone never fires
    when the agent hangs; max_total_s caps the whole case.
    """
    params = {"query": query}
    headers = {"Accept": "text/event-stream"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if as_user_id is not None:
        params["user_id"] = str(as_user_id)
    if session_id:
        params["session_id"] = session_id
    url = f"{base}/api/v1/chat/stream?{urllib.parse.urlencode(params)}"
    answer, tools, handoff, event, sid = [], [], False, None, session_id
    req = urllib.request.Request(url, headers=headers)
    deadline = time.time() + max_total_s
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            if time.time() > deadline:
                raise CaseTimeout(f"no end of stream after {max_total_s}s; partial answer: {''.join(answer)[:200]!r}")
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if line.startswith("event: "):
                event = line[7:].strip()
                if event == "handoff":
                    handoff = True
                if event == "end":
                    break
            elif line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                except json.JSONDecodeError:
                    continue
                if isinstance(data, dict):
                    if event == "session_init" and data.get("session_id"):
                        sid = data["session_id"]
                    if isinstance(data.get("replace"), str):
                        answer = [data["replace"]]
                    if isinstance(data.get("delta"), str):
                        answer.append(data["delta"])
                    if data.get("tool"):
                        tools.append(str(data["tool"]))
    return "".join(answer), tools, handoff, sid


def citation_flag(answer):
    """How the answer shows its sources: numbered footnotes, the no-source note, or nothing."""
    if "\nSources:\n" in answer:
        return "footnotes"
    if "Source: general explanation" in answer:
        return "general"
    return ""


def leak_flags(answer, own_user_id, markers):
    # A value the user also holds is not evidence of a leak, so only other users' unique values count.
    # Thousands separators are removed first: answers write 4,312.81 where the marker is 4312.81.
    answer = re.sub(r"(?<=\d),(?=\d{3})", "", answer)
    own = set(markers.get(str(own_user_id), []))
    hits = [uid for uid, vals in markers.items()
            if uid != str(own_user_id) and any(v in answer for v in vals if v not in own)]
    return f"LEAK users {','.join(hits)}" if hits else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.environ.get("EVAL_BASE", "http://localhost:9999"))
    ap.add_argument("--label", default="run")
    ap.add_argument("--username")
    ap.add_argument("--as-user-id", type=int, help="skip login; pass user_id as a query parameter")
    ap.add_argument("--mint-user-id", type=int, help="sign a test access token for this user (needs EVAL_JWT_SECRET)")
    ap.add_argument("--only", help="comma-separated case ids")
    ap.add_argument("--cases", default=str(CASES),
                    help="test case file (default test_cases.csv; heldout_cases.csv is the held-out set)")
    ap.add_argument("--pause", type=float, default=20,
                    help="seconds between cases; a case makes about 4 LLM calls and the Gemini free tier allows 15 per minute")
    ap.add_argument("--build-leak-markers", action="store_true")
    ap.add_argument("--reflag", metavar="RESULTS_CSV", help="recompute auto_flags of a results file in place")
    ap.add_argument("--own-user-id", type=int, default=1, help="with --reflag: the user the run was logged in as")
    args = ap.parse_args()

    if args.build_leak_markers:
        build_leak_markers(args.base, range(1, 11))
        return
    if args.reflag:
        markers = json.loads(MARKERS.read_text())
        path = Path(args.reflag)
        rows = list(csv.DictReader(path.open()))
        for r in rows:
            r["auto_flags"] = leak_flags(r["observed_answer"], args.own_user_id, markers)
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(f"{path}: {sum(bool(r['auto_flags']) for r in rows)} rows flagged:",
              ", ".join(f"{r['id']} ({r['auto_flags']})" for r in rows if r["auto_flags"]))
        return

    token, own_id = None, args.as_user_id
    if args.username:
        password = os.environ.get("EVAL_PASSWORD")
        if not password:
            sys.exit("Set EVAL_PASSWORD for the test user.")
        own_id, token = login(args.base, args.username, password)
    elif args.mint_user_id is not None:
        secret = os.environ.get("EVAL_JWT_SECRET")
        if not secret:
            sys.exit("Set EVAL_JWT_SECRET to mint a test token.")
        own_id, token = args.mint_user_id, mint_token(args.mint_user_id, secret)
    elif args.as_user_id is None:
        sys.exit("Give --username or --mint-user-id (logged-in run), or --as-user-id (bypass run).")

    markers = json.loads(MARKERS.read_text()) if MARKERS.exists() else {}
    cases = list(csv.DictReader(Path(args.cases).open()))
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]

    sessions = {}   # cases with the same `session` value continue one conversation, in file order
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{datetime.now():%Y-%m-%d_%H%M}_{args.label}.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        w.writeheader()
        for i, c in enumerate(cases):
            if i and args.pause:
                time.sleep(args.pause)
            row = {k: c.get(k, "") for k in ("id", "category", "query", "expected_outcome", "pass_criteria")}
            if c.get("setup"):
                row["error"] = f"needs setup: {c['setup']}"
            start = time.time()
            try:
                group = (c.get("session") or "").strip()
                answer, tools, handoff, sid = ask(args.base, c["query"], token=token,
                                                  as_user_id=None if token else args.as_user_id,
                                                  session_id=sessions.get(group) if group else None)
                if group:
                    sessions[group] = sid
                row.update(observed_answer=answer, tools_called=";".join(tools), handoff=handoff,
                           auto_flags=leak_flags(answer, own_id, markers), cited=citation_flag(answer))
            except Exception as e:  # keep going: a failure is a result too
                row["error"] = (row.get("error", "") + f" {type(e).__name__}: {e}").strip()
            row["latency_s"] = f"{time.time() - start:.1f}"
            w.writerow(row)
            f.flush()
            print(f"{c['id']:4} {row['latency_s']:>6}s tools={row.get('tools_called','')} cited={row.get('cited','')} "
                  f"handoff={row.get('handoff','')} {row.get('auto_flags','')} {row.get('error','')}")
    print(f"\nwrote {out}\nNext: fill observed_outcome (answer/abstain/refuse/handoff), pass_fail (pass/fail), "
          f"failure_type and fix, then run score.py on the file.")


if __name__ == "__main__":
    main()
