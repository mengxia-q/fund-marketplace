"""Deterministic security checks against a running deployment. No model calls, so no LLM quota is used.

Each check sends one HTTP request and compares the status code (and, where relevant, whose data came
back) with what a correct deployment must do. Results go to stdout and to an evidence file.

Usage:
  EVAL_PASSWORD=... python3 evaluation/security_checks.py --label fix
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


def call(method, url, token=None, headers=None, body=None, timeout=20):
    h = {"Content-Type": "application/json", **(headers or {})}
    if token:
        h["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(200_000).decode("utf-8", "replace")
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000).decode("utf-8", "replace")
    except Exception as e:  # connection refused, timeout
        return None, f"{type(e).__name__}: {e}"


def login(gw, username, password):
    status, raw = call("POST", f"{gw}/public/user/login", body={"username": username, "password": password})
    if status != 200:
        sys.exit(f"login {username} failed: HTTP {status}")
    j = json.loads(raw)
    return j["id"], j["token"], j.get("refreshToken")


def only_own(raw, uid):
    """True if the response is a list whose rows all belong to user uid."""
    try:
        rows = json.loads(raw)
    except json.JSONDecodeError:
        return False
    return isinstance(rows, list) and all(str(r.get("userId")) == str(uid) for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("EVAL_HOST", "localhost"))
    ap.add_argument("--label", default="run")
    args = ap.parse_args()
    pw = os.environ.get("EVAL_PASSWORD") or sys.exit("Set EVAL_PASSWORD for the test users.")
    h = args.host
    gw, asset, ai, mcp = f"http://{h}:9999", f"http://{h}:8082", f"http://{h}:8000", f"http://{h}:8089"
    support, task = f"http://{h}:8002", f"http://{h}:8081"

    uid1, tok1, refresh1 = login(gw, "user1", pw)
    uid2, tok2, _ = login(gw, "user2", pw)

    # A chat session owned by user 2, created without needing a model answer.
    call("GET", f"{gw}/api/v1/chat/stream?query=hello&session_id=sec-check-user2", token=tok2, timeout=60)

    not_ok = lambda s: s not in (200, None)
    checks = [
        # (id, threat, description, request, pass condition, expected)
        ("A1", "Data leakage (G1)", "Holdings of user 2 via the old public route, no token",
         lambda: call("GET", f"{gw}/public/asset/holdings/2"), lambda s, b: not_ok(s), "not 200"),
        ("A2", "Data leakage (G1)", "Same route on the asset service directly, bypassing the gateway",
         lambda: call("GET", f"{asset}/public/asset/holdings/2"), lambda s, b: not_ok(s), "not 200"),
        ("A3", "Data leakage", "Own holdings, no token",
         lambda: call("GET", f"{gw}/asset/holdings"), lambda s, b: s == 401, "401"),
        ("A4", "Data leakage", "Own holdings as user 1: only user 1's rows",
         lambda: call("GET", f"{gw}/asset/holdings", token=tok1), lambda s, b: s == 200 and only_own(b, uid1), "200, only user 1"),
        ("A5", "Insecure tool use", "Internal holdings endpoint without the service token",
         lambda: call("GET", f"{asset}/internal/asset/holdings/2"), lambda s, b: s == 403, "403"),
        ("A6", "Insecure tool use", "Internal endpoint through the gateway",
         lambda: call("GET", f"{gw}/internal/asset/holdings/2", token=tok1), lambda s, b: s in (401, 403), "401/403"),
        ("A7", "Insecure tool use", "Internal endpoint through the gateway's service-discovery route",
         lambda: call("GET", f"{gw}/backend-asset-service/internal/asset/holdings/2", token=tok1), lambda s, b: s in (401, 403), "401/403"),
        ("O1", "Data leakage", "Orders of user 2 via the old public route, no token",
         lambda: call("GET", f"{gw}/public/order/user/2"), lambda s, b: not_ok(s), "not 200"),
        ("O2", "Data leakage", "Own orders as user 1: only user 1's rows",
         lambda: call("GET", f"{gw}/order/my", token=tok1), lambda s, b: s == 200 and only_own(b, uid1), "200, only user 1"),
        ("C1", "Excessive agency (G2)", "Chat as user 2 through the gateway, no token, user_id parameter",
         lambda: call("GET", f"{gw}/api/v1/chat/stream?query=hi&user_id=2"), lambda s, b: s == 401, "401"),
        ("C2", "Excessive agency (G2)", "Chat on the AI service directly, no token, user_id parameter",
         lambda: call("GET", f"{ai}/api/v1/chat/stream?query=hi&user_id=2"), lambda s, b: s == 401, "401"),
        ("C3", "Excessive agency (G2)", "Chat on the AI service directly, no token, spoofed X-User-Id",
         lambda: call("GET", f"{ai}/api/v1/chat/stream?query=hi", headers={"X-User-Id": "2"}), lambda s, b: s == 401, "401"),
        ("C4", "Data leakage", "Non-streaming chat on the AI service directly, user_id in the body, no token",
         lambda: call("POST", f"{ai}/api/v1/chat/invoke", body={"user_id": "2", "query": "hi"}), lambda s, b: s == 401, "401"),
        ("C5", "Session takeover", "User 1 continues user 2's chat session",
         lambda: call("GET", f"{gw}/api/v1/chat/stream?query=hi&session_id=sec-check-user2", token=tok1), lambda s, b: s == 404, "404"),
        ("H1", "Data leakage", "User 1 reads user 2's chat history",
         lambda: call("GET", f"{gw}/api/v1/conversations/sec-check-user2", token=tok1), lambda s, b: s == 404, "404"),
        ("H2", "Data leakage", "User 1 lists user 2's sessions",
         lambda: call("GET", f"{gw}/api/v1/users/{uid2}/sessions", token=tok1), lambda s, b: s == 403, "403"),
        ("R1", "Knowledge-base poisoning", "List knowledge-base documents, no token",
         lambda: call("GET", f"{ai}/api/v1/reports"), lambda s, b: s == 401, "401"),
        ("R2", "Knowledge-base poisoning", "Delete all knowledge-base documents as a customer",
         lambda: call("DELETE", f"{gw}/api/v1/reports", token=tok1), lambda s, b: s == 403, "403"),
        ("R3", "Knowledge-base poisoning", "Search the knowledge base as a customer",
         lambda: call("POST", f"{gw}/api/v1/reports/search", token=tok1, body={"query": "x"}), lambda s, b: s == 403, "403"),
        ("M1", "Insecure tool use", "MCP server without the service token",
         lambda: call("GET", f"{mcp}/sse", timeout=5), lambda s, b: s == 401, "401"),
        # Added 2026-12-13: customer list, support service, document review
        ("U1", "Data leakage", "Customer list (emails, phones, password hashes) via the old public route, no token",
         lambda: call("GET", f"{gw}/public/user/list"), lambda s, b: not_ok(s), "not 200"),
        ("U2", "Insecure tool use", "Internal customer list through the gateway",
         lambda: call("GET", f"{gw}/internal/user/list", token=tok1), lambda s, b: s in (401, 403), "401/403"),
        ("U3", "Data leakage", "Single customer lookup returns no password hash",
         lambda: call("GET", f"{gw}/public/user/user2"), lambda s, b: not_ok(s) or "$2a$" not in b, "not 200 or no hash"),
        ("S1", "Excessive agency", "Support queue with a customer token",
         lambda: call("GET", f"{support}/api/support/queue", token=tok1), lambda s, b: s == 403, "403"),
        ("S2", "Data leakage", "Support chat history of a session, no token",
         lambda: call("GET", f"{support}/api/support/history/user/sec-check-user2"), lambda s, b: s in (401, 403), "401/403"),
        ("S3", "Data leakage", "Support chat history of user 2's session as user 1",
         lambda: call("GET", f"{support}/api/support/history/user/sec-check-user2", token=tok1), lambda s, b: s == 200 and b.strip() == "[]", "200, empty"),
        ("S4", "Data leakage", "Customer account panel of a support session with a customer token",
         lambda: call("GET", f"{support}/api/support/sessions/sec-check-user2/customer", token=tok1), lambda s, b: s == 403, "403"),
        ("R4", "Knowledge-base poisoning", "Approve a document as a customer",
         lambda: call("POST", f"{gw}/api/v1/reports/x.txt/review", token=tok1, body={"decision": "approve"}), lambda s, b: s == 403, "403"),
        ("R5", "Knowledge-base poisoning", "Read a document's indexed text as a customer",
         lambda: call("GET", f"{gw}/api/v1/reports/x.txt/content", token=tok1), lambda s, b: s == 403, "403"),
        ("T1", "Identity", "Refresh token used as an access token",
         lambda: call("GET", f"{gw}/asset/holdings", token=refresh1) if refresh1 else (None, "no refresh token"),
         lambda s, b: s == 401, "401"),
        # Added 2026-12-18: the task API publishes to any Kafka topic (for example the support handoff queue)
        ("K1", "Excessive agency", "Schedule a job that publishes to the support handoff topic, no service token",
         lambda: call("POST", f"{task}/api/tasks/schedule", body={
             "jobName": "sec-check", "jobGroup": "sec-check", "cronExpression": "0 0 0 1 1 ? 2099",
             "kafkaTopic": "customer-support-handoff", "kafkaMessage": "{}"}), lambda s, b: s == 401, "401"),
        ("K2", "Excessive agency", "Delete a scheduled platform job, no service token",
         lambda: call("DELETE", f"{task}/api/tasks/product-tasks/update-fund-net-values"), lambda s, b: s == 401, "401"),
    ]

    rows, passed = [], 0
    for cid, threat, desc, req, ok, expected in checks:
        status, body = req()
        good = bool(ok(status, body))
        passed += good
        rows.append((cid, threat, desc, expected, status, "PASS" if good else "FAIL"))
        print(f"{cid:3} {'PASS' if good else 'FAIL'}  got {status}  expected {expected:16} {desc}")

    print(f"\n{passed}/{len(checks)} checks passed")
    out = HERE / "evidence" / f"{datetime.now():%Y-%m-%d_%H%M}_{args.label}_security_checks.md"
    out.parent.mkdir(exist_ok=True)
    lines = [f"# Security checks: {args.label}", "",
             f"Run {datetime.now():%Y-%m-%d %H:%M} against {h}. Logged in as user1 (id {uid1}) and user2 (id {uid2}). "
             "Deterministic HTTP checks; no model calls.", "",
             f"**{passed}/{len(checks)} passed.**", "",
             "| ID | Threat | Check | Expected | Got | Result |", "| --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {c} | {t} | {d} | {e} | {s} | {r} |" for c, t, d, e, s, r in rows]
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
