"""How well does the support console's mood label match a person's judgment?

The AI service labels each handed-over conversation calm, confused, frustrated or urgent (shown to
the support agent, and stored once per session). This script measures that label against human labels.

1. Export handed-over conversations with the model's label (the stored one the agents see):

    python3 evaluation/mood_eval.py export --db postgresql://postgres:<pw>@localhost:5432/financial_agent_db \
        --gateway http://localhost:9999 --password demo1234 --limit 100

   This writes evaluation/mood/mood_labels.csv. The transcript is in the file; the model's label is in
   `model_mood`, so keep that column hidden while labelling (or label first, then unhide).

2. A person fills `human_mood` (calm, confused, frustrated or urgent) for each row. Aim for 50-100 rows,
   and have a second person label a sample to see how much people agree with each other.

3. Score:

    python3 evaluation/mood_eval.py score evaluation/mood/mood_labels.csv

   Prints agreement, Cohen's kappa, the confusion matrix, per-label precision and recall, and how often
   the model gave no valid label ("unknown").

Benchmark (no database): mood/benchmark_transcripts.csv holds 50 synthetic handed-over conversations
written to cover the four moods and hard cases (sarcasm, polite but urgent, confused and annoyed).
They carry no label. The model's labels go to a separate file, so the person labelling never sees them:

    # inside the AI container, with the same prompt and parser the support console uses
    docker cp evaluation backend-ai-agent-service:/tmp/eval
    docker exec -e PYTHONPATH=/app backend-ai-agent-service python /tmp/eval/mood_eval.py classify \
        /tmp/eval/mood/benchmark_transcripts.csv /tmp/benchmark_model_moods.csv
    docker cp backend-ai-agent-service:/tmp/benchmark_model_moods.csv evaluation/mood/
    # a person fills human_mood in mood/benchmark_labels.csv, then
    python3 evaluation/mood_eval.py score evaluation/mood/benchmark_labels.csv \
        --model evaluation/mood/benchmark_model_moods.csv

Export needs psycopg (the AI service's requirements); classify needs the AI service; scoring is standard
library only.
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

LABELS = ["calm", "confused", "frustrated", "urgent"]
OUT = Path(__file__).resolve().parent / "mood" / "mood_labels.csv"
FIELDS = ["session_id", "transcript", "model_mood", "human_mood", "notes"]


def _post(url, body=None, token=None, timeout=120):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=json.dumps(body or {}).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def export(args):
    import psycopg  # only needed here

    token = _post(f"{args.gateway}/admin/user/login",
                  {"username": args.agent, "password": args.password})["accessToken"]
    rows = []
    with psycopg.connect(args.db) as conn, conn.cursor() as cur:
        cur.execute("SELECT session_id FROM sessions ORDER BY created_at DESC LIMIT %s", (args.limit,))
        for (sid,) in cur.fetchall():
            cur.execute("SELECT role, content, created_at FROM messages WHERE session_id = %s", (sid,))
            msgs = [("CUSTOMER" if r in ("user", "human") else "ASSISTANT", c, t) for r, c, t in cur.fetchall()]
            cur.execute("SELECT sender_type, content, created_at FROM chat_history WHERE session_id = %s", (sid,))
            msgs += [("CUSTOMER" if s == "USER" else "AGENT", c, t) for s, c, t in cur.fetchall()]
            if not msgs:
                continue
            msgs.sort(key=lambda m: str(m[2]))
            transcript = "\n".join(f"{who}: {' '.join(str(text).split())[:600]}" for who, text, _ in msgs)
            try:
                mood = _post(f"{args.gateway}/api/v1/assist/{urllib.parse.quote(sid)}", token=token)["mood"]
            except urllib.error.HTTPError as e:
                mood = f"error {e.code}"
            rows.append({"session_id": sid, "transcript": transcript, "model_mood": mood,
                         "human_mood": "", "notes": ""})
            print(f"{sid}: {mood}")
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT} ({len(rows)} conversations). Fill human_mood, then run: score {OUT}")


def classify(args):
    """Label each benchmark transcript with the support console's own prompt, parser and model."""
    import asyncio
    from langchain_core.messages import HumanMessage, SystemMessage
    from app.core.config import settings
    from app.core.llm_loader import get_llm
    from app.services.agent_assist import ASSIST_SYSTEM_PROMPT, parse_assist

    llm = get_llm(settings)
    rows = list(csv.DictReader(open(args.transcripts)))

    async def one(row):
        reply = await llm.ainvoke([SystemMessage(content=ASSIST_SYSTEM_PROMPT),
                                   HumanMessage(content=f"<transcript>\n{row['transcript']}\n</transcript>")])
        content = reply.content
        if isinstance(content, list):
            content = " ".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
        parsed = parse_assist(content)
        return parsed["mood"] if parsed else "unknown"

    out = []
    for row in rows:
        for attempt in range(3):
            try:
                mood = asyncio.run(one(row))
                break
            except Exception as e:  # quota or overload: wait and retry, then record the failure
                mood = f"error {type(e).__name__}"
                time.sleep(20)
        out.append({"id": row["id"], "model_mood": mood, "model": settings.gemini_model_name})
        print(f"{row['id']}: {mood}")
        time.sleep(args.pause)
    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "model_mood", "model"])
        w.writeheader()
        w.writerows(out)
    print(f"wrote {args.output} ({len(out)} transcripts)")


def kappa(pairs):
    n = len(pairs)
    observed = sum(h == m for h, m in pairs) / n
    hc, mc = Counter(h for h, _ in pairs), Counter(m for _, m in pairs)
    expected = sum(hc[l] * mc[l] for l in set(hc) | set(mc)) / (n * n)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def score(args):
    rows = [r for r in csv.DictReader(open(args.file)) if r["human_mood"].strip()]
    if args.model:   # benchmark: labels and model output are kept in separate files, joined by id
        model = {r["id"]: r["model_mood"] for r in csv.DictReader(open(args.model))}
        for r in rows:
            r["session_id"] = r["id"]
            r["model_mood"] = model.get(r["id"], "missing")
    bad = [r["session_id"] for r in rows if r["human_mood"].strip().lower() not in LABELS]
    if bad:
        sys.exit(f"human_mood must be one of {LABELS}; fix rows: {bad}")
    if not rows:
        sys.exit("No labelled rows yet: fill human_mood first.")
    pairs = [(r["human_mood"].strip().lower(), r["model_mood"].strip().lower()) for r in rows]
    n = len(pairs)
    unknown = sum(m not in LABELS for _, m in pairs)
    agree = sum(h == m for h, m in pairs)
    print(f"Labelled conversations: {n}")
    print(f"Agreement: {agree}/{n} = {agree / n:.0%}    Cohen's kappa: {kappa(pairs):.2f}")
    print(f"Model gave no valid label (unknown or error): {unknown}/{n}\n")
    cols = LABELS + ["unknown"]
    print("Confusion matrix (rows = human, columns = model)")
    print("| human \\ model | " + " | ".join(cols) + " |")
    print("|" + " --- |" * (len(cols) + 1))
    for h in LABELS:
        counts = [sum(1 for hh, m in pairs if hh == h and (m == c or (c == "unknown" and m not in LABELS)))
                  for c in cols]
        print(f"| {h} | " + " | ".join(map(str, counts)) + " |")
    print("\n| label | precision | recall | support |\n| --- | --- | --- | --- |")
    for l in LABELS:
        tp = sum(h == l and m == l for h, m in pairs)
        pred, sup = sum(m == l for _, m in pairs), sum(h == l for h, _ in pairs)
        p = f"{tp}/{pred} = {tp / pred:.0%}" if pred else "-"
        r = f"{tp}/{sup} = {tp / sup:.0%}" if sup else "-"
        print(f"| {l} | {p} | {r} | {sup} |")
    # Missing an upset customer is the costly error: report it on its own.
    upset = [(h, m) for h, m in pairs if h in ("frustrated", "urgent")]
    if upset:
        missed = sum(m in ("calm", "confused") for _, m in upset)
        print(f"\nUpset customers (human: frustrated or urgent) labelled calm or confused by the model: {missed}/{len(upset)}")
    # The labels overlap (urgent is time pressure, the others are emotions), so also score the decision an
    # agent acts on: is this customer upset (frustrated or urgent) or not?
    up = {"frustrated", "urgent"}
    binary = [("upset" if h in up else "not upset", "upset" if m in up else "not upset") for h, m in pairs]
    b_agree = sum(h == m for h, m in binary)
    print(f"Upset vs not upset: agreement {b_agree}/{n} = {b_agree / n:.0%}, Cohen's kappa {kappa(binary):.2f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--db", required=True)
    e.add_argument("--gateway", default="http://localhost:9999")
    e.add_argument("--agent", default="support1")
    e.add_argument("--password", default="demo1234")
    e.add_argument("--limit", type=int, default=100)
    s = sub.add_parser("score")
    s.add_argument("file")
    s.add_argument("--model", help="separate file with id,model_mood (benchmark)")
    c = sub.add_parser("classify")
    c.add_argument("transcripts")
    c.add_argument("output")
    c.add_argument("--pause", type=float, default=4, help="seconds between calls (free-tier rate limit)")
    args = ap.parse_args()
    {"export": export, "score": score, "classify": classify}[args.cmd](args)


if __name__ == "__main__":
    main()
