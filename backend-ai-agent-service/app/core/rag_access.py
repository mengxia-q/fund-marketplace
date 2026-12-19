"""Who may read which knowledge-base documents.

Every document is labelled with an audience when it is uploaded:
- public:   anyone, for example published fund reports
- customer: logged-in customers, for example fee schedules and terms
- internal: staff only, for example compliance notes; never reaches the customer chat

The customer chat retrieves only public and customer documents. A document without a label is
excluded (fail closed), so an unlabelled upload can never reach customers. Staff search the whole
collection through the rag:search endpoint.

Every upload also starts as pending review. A reviewer with rag:approve approves or rejects it;
the customer chat retrieves only approved documents. A document without a review status is
excluded too (fail closed): documents indexed before the review step are approved once with
scripts/approve_legacy_documents.py.
"""
from qdrant_client import models

AUDIENCES = ("public", "customer", "internal")
CUSTOMER_AUDIENCES = ("public", "customer")

# The langchain Qdrant store keeps document metadata under this payload key.
AUDIENCE_KEY = "metadata.audience"

STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED = "pending", "approved", "rejected"
STATUS_KEY = "metadata.status"


FUND_CODE_KEY = "metadata.fund_code"


SOURCE_KEY = "metadata.source"


def customer_filter(fund_code: str | None = None, factsheets_only: bool = False,
                    source: str | None = None) -> models.Filter:
    """Qdrant filter for retrieval in the customer chat, optionally narrowed to one document (by
    file name), one fund's documents, or fund factsheets (documents that carry a fund code)."""
    must = [models.FieldCondition(key=AUDIENCE_KEY, match=models.MatchAny(any=list(CUSTOMER_AUDIENCES))),
            models.FieldCondition(key=STATUS_KEY, match=models.MatchValue(value=STATUS_APPROVED))]
    must_not = []
    if source:
        must.append(models.FieldCondition(key=SOURCE_KEY, match=models.MatchValue(value=source)))
    elif fund_code:
        must.append(models.FieldCondition(key=FUND_CODE_KEY, match=models.MatchValue(value=fund_code)))
    elif factsheets_only:
        must_not.append(models.IsEmptyCondition(is_empty=models.PayloadField(key=FUND_CODE_KEY)))
    return models.Filter(must=must, must_not=must_not or None)
