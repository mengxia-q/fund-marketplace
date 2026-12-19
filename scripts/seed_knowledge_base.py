"""Load the demo knowledge base through the platform's own API.

Uploads the 15 fund factsheets and the AMD data-center briefing as `admin`, then approves them as
`compliance1`: documents need a second reviewer before the customer chat can retrieve them, so the
seed goes through the same four-eyes flow as a real upload. Safe to re-run: documents already in the
knowledge base are skipped, and only pending ones are approved.

    python3 scripts/seed_knowledge_base.py                  # gateway on http://localhost:9999
    python3 scripts/seed_knowledge_base.py --gateway http://<host>:9999 --password <pw>

Standard library only.
"""
import argparse
import json
import mimetypes
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = sorted((ROOT / "backend-ai-agent-service/ragDoc/factsheets").glob("factsheet_*.txt")) + [
    ROOT / "backend-ai-agent-service/ragDoc/amd_data_center_update_2026-12.txt",
]


def call(method, url, token=None, body=None, headers=None, timeout=300):
    headers = dict(headers or {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if isinstance(body, (dict, list)):
        body = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url} -> HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    return json.loads(raw) if raw else None


def login(gw, username, password):
    return call("POST", f"{gw}/admin/user/login", body={"username": username, "password": password})["accessToken"]


def upload(gw, token, path, audience):
    boundary = uuid.uuid4().hex
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="audience"\r\n\r\n{audience}\r\n'.encode(),
        (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
         f"Content-Type: {ctype}\r\n\r\n").encode() + path.read_bytes() + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    return call("POST", f"{gw}/api/v1/reports/upload", token, b"".join(parts),
                {"Content-Type": f"multipart/form-data; boundary={boundary}"})


def documents(gw, token):
    data = call("GET", f"{gw}/api/v1/reports", token)
    return data.get("documents", data) if isinstance(data, dict) else data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gateway", default="http://localhost:9999")
    ap.add_argument("--password", default="demo1234", help="password of the seeded staff accounts")
    a = ap.parse_args()

    uploader = login(a.gateway, "admin", a.password)
    present = {d.get("source") for d in documents(a.gateway, uploader)}
    for path in DOCS:
        if path.name in present:
            print(f"skip    {path.name} (already indexed)")
            continue
        upload(a.gateway, uploader, path, "public")
        print(f"upload  {path.name}")

    reviewer = login(a.gateway, "compliance1", a.password)
    for doc in documents(a.gateway, reviewer):
        if doc.get("status") == "pending":
            src = doc["source"]
            call("POST", f"{a.gateway}/api/v1/reports/{urllib.parse.quote(src)}/review", reviewer,
                 {"decision": "approve", "note": "demo seed"})
            print(f"approve {src}")
    print("Knowledge base ready.")


if __name__ == "__main__":
    main()
