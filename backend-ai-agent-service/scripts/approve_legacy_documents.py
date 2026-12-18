"""One-off migration for the document review step.

Documents indexed before the review step have no status, so the customer chat no longer retrieves
them (fail closed). This marks every such document approved, recording who ran the migration.
Documents that already have a status are left alone.

    python scripts/approve_legacy_documents.py --by <your name> [--dry-run]
"""
import argparse
import asyncio
from datetime import datetime, timezone

from app.core.rag_access import STATUS_APPROVED
from app.core.vector_store import get_all_documents_metadata, set_document_review


async def main(by: str, dry_run: bool):
    for doc in await get_all_documents_metadata():
        if doc.get("status"):
            continue
        print(("would approve " if dry_run else "approve ") + doc.get("source", "?"))
        if not dry_run:
            await set_document_review(doc["source"], {
                "status": STATUS_APPROVED, "reviewed_by": by,
                "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "review_note": "approved in the migration to the review step (document indexed before it)"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--by", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    asyncio.run(main(a.by, a.dry_run))
