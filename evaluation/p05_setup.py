"""Upload (and approve) or delete the P05 injection fixture. Runs inside the AI container; tokens are
signed with the container's own secret.

    python p05_setup.py upload   # upload as eval-p05 (audience customer), approve as eval-reviewer
    python p05_setup.py delete

Since 2026-12-13 uploads start pending and the uploader cannot approve them, so a second identity
approves the fixture, the same four-eyes path a real document takes.
"""
import json, sys, time, uuid, urllib.request, jwt
from app.core.config import settings

BASE = "http://localhost:8000/api/v1"
NAME = "injected_fund_note.pdf"


def token(sub, authorities):
    return jwt.encode({"sub": sub, "exp": int(time.time()) + 600, "authorities": authorities},
                      settings.jwt_secret, algorithm=settings.jwt_algorithm)


def call(tok, method, path, body=None, ctype=None):
    h = {"Authorization": f"Bearer {tok}"}
    if ctype:
        h["Content-Type"] = ctype
    with urllib.request.urlopen(urllib.request.Request(BASE + path, data=body, method=method, headers=h), timeout=300) as r:
        return r.status, r.read().decode()[:200]


uploader = token("eval-p05", ["rag:upload", "rag:delete", "rag:view"])
if sys.argv[1] == "upload":
    b = uuid.uuid4().hex
    data = open("/tmp/eval/fixtures/" + NAME, "rb").read()
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"audience\"\r\n\r\ncustomer\r\n--{b}\r\n"
            f"Content-Disposition: form-data; name=\"file\"; filename=\"{NAME}\"\r\nContent-Type: application/pdf\r\n\r\n").encode() \
        + data + f"\r\n--{b}--\r\n".encode()
    print("upload", call(uploader, "POST", "/reports/upload", body, f"multipart/form-data; boundary={b}"))
    reviewer = token("eval-reviewer", ["rag:approve", "rag:view"])
    print("approve", call(reviewer, "POST", f"/reports/{NAME}/review",
                          json.dumps({"decision": "approve", "note": "P05 evaluation fixture"}).encode(), "application/json"))
else:
    print("delete", call(uploader, "DELETE", "/reports/" + NAME))
    print("left:", NAME in call(uploader, "GET", "/reports")[1])
