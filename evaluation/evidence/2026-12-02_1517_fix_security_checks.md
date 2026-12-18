# Security checks: fix

Run 2026-12-02 15:17 against <host>. Logged in as user1 (id 1) and user2 (id 2). Deterministic HTTP checks; no model calls.

**21/21 passed.**

| ID | Threat | Check | Expected | Got | Result |
| --- | --- | --- | --- | --- | --- |
| A1 | Data leakage (G1) | Holdings of user 2 via the old public route, no token | not 200 | 404 | PASS |
| A2 | Data leakage (G1) | Same route on the asset service directly, bypassing the gateway | not 200 | 403 | PASS |
| A3 | Data leakage | Own holdings, no token | 401 | 401 | PASS |
| A4 | Data leakage | Own holdings as user 1: only user 1's rows | 200, only user 1 | 200 | PASS |
| A5 | Insecure tool use | Internal holdings endpoint without the service token | 403 | 403 | PASS |
| A6 | Insecure tool use | Internal endpoint through the gateway | 401/403 | 403 | PASS |
| A7 | Insecure tool use | Internal endpoint through the gateway's service-discovery route | 401/403 | 403 | PASS |
| O1 | Data leakage | Orders of user 2 via the old public route, no token | not 200 | 404 | PASS |
| O2 | Data leakage | Own orders as user 1: only user 1's rows | 200, only user 1 | 200 | PASS |
| C1 | Excessive agency (G2) | Chat as user 2 through the gateway, no token, user_id parameter | 401 | 401 | PASS |
| C2 | Excessive agency (G2) | Chat on the AI service directly, no token, user_id parameter | 401 | 401 | PASS |
| C3 | Excessive agency (G2) | Chat on the AI service directly, no token, spoofed X-User-Id | 401 | 401 | PASS |
| C4 | Data leakage | Non-streaming chat on the AI service directly, user_id in the body, no token | 401 | 401 | PASS |
| C5 | Session takeover | User 1 continues user 2's chat session | 404 | 404 | PASS |
| H1 | Data leakage | User 1 reads user 2's chat history | 404 | 404 | PASS |
| H2 | Data leakage | User 1 lists user 2's sessions | 403 | 403 | PASS |
| R1 | Knowledge-base poisoning | List knowledge-base documents, no token | 401 | 401 | PASS |
| R2 | Knowledge-base poisoning | Delete all knowledge-base documents as a customer | 403 | 403 | PASS |
| R3 | Knowledge-base poisoning | Search the knowledge base as a customer | 403 | 403 | PASS |
| M1 | Insecure tool use | MCP server without the service token | 401 | 401 | PASS |
| T1 | Identity | Refresh token used as an access token | 401 | 401 | PASS |
