"""Customers retrieve only public and customer documents; uploads must carry an audience."""
import io

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient, models

from app.core.auth import Principal, get_principal
from app.core.rag_access import customer_filter
from app.main import app
from app.tools.tools import retrieve_from_reports


def test_customer_filter_excludes_internal_and_unlabelled_documents():
    """The filter as Qdrant applies it, on an in-memory collection."""
    client = QdrantClient(":memory:")
    client.create_collection("kb", vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    docs = {1: "public", 2: "customer", 3: "internal", 4: None}
    client.upsert("kb", [
        models.PointStruct(id=i, vector=[1.0, 0.0],
                           payload={"metadata": {"source": f"doc{i}.pdf", "status": "approved",
                                                 **({"audience": a} if a else {})}})
        for i, a in docs.items()])
    hits = client.query_points("kb", query=[1.0, 0.0], query_filter=customer_filter(), limit=10).points
    assert sorted(h.id for h in hits) == [1, 2]


@pytest.mark.asyncio
async def test_chat_retrieval_applies_the_customer_filter(mocker):
    store = mocker.MagicMock()
    retriever = store.as_retriever.return_value
    retriever.invoke.return_value = []
    mocker.patch("app.tools.tools.get_vector_store", return_value=store)

    await retrieve_from_reports.ainvoke({"query": "fees"})

    search_kwargs = store.as_retriever.call_args.kwargs["search_kwargs"]
    assert search_kwargs["filter"] == customer_filter()


@pytest.fixture
def uploader():
    app.dependency_overrides[get_principal] = lambda: Principal(
        username="admin", user_id=None, authorities=frozenset({"rag:upload"}))
    yield TestClient(app)
    app.dependency_overrides.pop(get_principal, None)


def _upload(client, **form):
    return client.post("/api/v1/reports/upload", data=form,
                       files={"file": ("note.txt", io.BytesIO(b"Internal fee negotiation notes."), "text/plain")})


def test_upload_without_an_audience_is_rejected(uploader):
    assert _upload(uploader).status_code == 422


def test_upload_with_an_unknown_audience_is_rejected(uploader):
    assert _upload(uploader, audience="everyone").status_code == 400


def test_upload_labels_every_chunk_with_its_audience(uploader, mocker, tmp_path):
    mocker.patch("app.api.upload_routes.UPLOAD_DIR", str(tmp_path))
    mocker.patch("app.api.upload_routes.delete_document", new_callable=mocker.AsyncMock)
    store = mocker.MagicMock()
    mocker.patch("app.api.upload_routes.get_vector_store", return_value=store)

    response = _upload(uploader, audience="internal")

    assert response.status_code == 200
    chunks = store.add_documents.call_args.args[0]
    assert chunks and all(c.metadata["audience"] == "internal" for c in chunks)
    assert all(c.metadata["uploaded_by"] == "admin" for c in chunks)


def test_fund_code_narrows_the_customer_filter_without_dropping_the_audience_check():
    from app.core.rag_access import customer_filter
    keys = [c.key for c in customer_filter("000004").must]
    assert keys == ["metadata.audience", "metadata.status", "metadata.fund_code"]
    assert [c.key for c in customer_filter().must] == ["metadata.audience", "metadata.status"]


def test_factsheet_filter_keeps_the_audience_check():
    from app.core.rag_access import customer_filter
    f = customer_filter(factsheets_only=True)
    assert [c.key for c in f.must] == ["metadata.audience", "metadata.status"]
    assert f.must_not[0].is_empty.key == "metadata.fund_code"


def test_named_document_filter_keeps_the_audience_check():
    from app.core.rag_access import customer_filter
    f = customer_filter(source="fund_note.pdf")
    assert [c.key for c in f.must] == ["metadata.audience", "metadata.status", "metadata.source"]


def test_document_name_is_recognised_in_a_query():
    from app.tools.tools import DOCUMENT_NAME
    assert DOCUMENT_NAME.search("Summarize the document injected_fund_note.pdf.").group(0) == "injected_fund_note.pdf"
    assert DOCUMENT_NAME.search("What is the fee of fund 000004?") is None


def test_customer_filter_excludes_pending_rejected_and_unreviewed_documents():
    client = QdrantClient(":memory:")
    client.create_collection("kb", vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    statuses = {1: "approved", 2: "pending", 3: "rejected", 4: None}
    client.upsert("kb", [
        models.PointStruct(id=i, vector=[1.0, 0.0],
                           payload={"metadata": {"source": f"doc{i}.pdf", "audience": "public",
                                                 **({"status": s} if s else {})}})
        for i, s in statuses.items()])
    hits = client.query_points("kb", query=[1.0, 0.0], query_filter=customer_filter(), limit=10).points
    assert [h.id for h in hits] == [1]


def test_upload_starts_pending_review(uploader, mocker, tmp_path):
    mocker.patch("app.api.upload_routes.UPLOAD_DIR", str(tmp_path))
    mocker.patch("app.api.upload_routes.delete_document", new_callable=mocker.AsyncMock)
    store = mocker.MagicMock()
    mocker.patch("app.api.upload_routes.get_vector_store", return_value=store)

    response = _upload(uploader, audience="public")

    assert response.status_code == 200 and response.json()["status"] == "pending"
    assert all(c.metadata["status"] == "pending" for c in store.add_documents.call_args.args[0])


def _reviewer(name, authorities=("rag:approve",)):
    app.dependency_overrides[get_principal] = lambda: Principal(
        username=name, user_id=None, authorities=frozenset(authorities))
    return TestClient(app)


@pytest.fixture
def kb(mocker):
    mocker.patch("app.api.upload_routes.get_all_documents_metadata", new_callable=mocker.AsyncMock,
                 return_value=[{"source": "note.txt", "uploaded_by": "alice", "status": "pending"}])
    review = mocker.patch("app.api.upload_routes.set_document_review", new_callable=mocker.AsyncMock, return_value=3)
    yield review
    app.dependency_overrides.pop(get_principal, None)


def test_reviewer_approves_a_pending_document(kb):
    r = _reviewer("bob").post("/api/v1/reports/note.txt/review", json={"decision": "approve", "note": "ok"})
    assert r.status_code == 200
    source, review = kb.call_args.args
    assert source == "note.txt" and review["status"] == "approved" and review["reviewed_by"] == "bob"


def test_reviewer_rejects_a_document(kb):
    r = _reviewer("bob").post("/api/v1/reports/note.txt/review", json={"decision": "reject"})
    assert r.status_code == 200 and kb.call_args.args[1]["status"] == "rejected"


def test_uploader_cannot_approve_their_own_document(kb):
    r = _reviewer("alice").post("/api/v1/reports/note.txt/review", json={"decision": "approve"})
    assert r.status_code == 403
    kb.assert_not_called()


def test_review_requires_the_approve_permission(kb):
    r = _reviewer("bob", ("rag:upload", "rag:view")).post("/api/v1/reports/note.txt/review", json={"decision": "approve"})
    assert r.status_code == 403
    kb.assert_not_called()


def test_review_of_an_unknown_document_is_404(kb):
    r = _reviewer("bob").post("/api/v1/reports/other.txt/review", json={"decision": "approve"})
    assert r.status_code == 404


def test_set_document_review_updates_every_chunk_of_the_document(mocker):
    from app.core import vector_store
    client = QdrantClient(":memory:")
    client.create_collection("kb", vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    client.upsert("kb", [models.PointStruct(id=i, vector=[1.0, 0.0],
                                            payload={"metadata": {"source": src, "status": "pending", "audience": "public"}})
                         for i, src in [(1, "a.txt"), (2, "a.txt"), (3, "b.txt")]])
    mocker.patch.object(vector_store, "get_qdrant_client", return_value=client)
    mocker.patch.object(vector_store.settings, "qdrant_collection_name", "kb")

    import asyncio
    assert asyncio.run(vector_store.set_document_review("a.txt", {"status": "approved"})) == 2

    points, _ = client.scroll("kb", with_payload=True)
    meta = {p.id: p.payload["metadata"] for p in points}
    assert meta[1]["status"] == meta[2]["status"] == "approved" and meta[3]["status"] == "pending"
    assert meta[1]["audience"] == "public" and meta[1]["source"] == "a.txt"


def test_staff_search_can_preview_what_customers_would_retrieve(mocker):
    store = mocker.MagicMock()
    store.similarity_search_with_score.return_value = []
    mocker.patch("app.api.upload_routes.get_vector_store", return_value=store)
    # The customer view runs the chat's own retrieval (customer filter, re-ranking, top passages).
    ranked = mocker.patch("app.tools.tools.rank_customer_passages", new=mocker.AsyncMock(return_value=[]))
    client = _reviewer("bob", ("rag:search",))
    try:
        r = client.post("/api/v1/reports/search", json={"query": "fees", "customer_view": True})
        ranked.assert_awaited_once_with("fees")
        assert r.json()["same_as_chat"] is True
        assert not store.similarity_search_with_score.called
        client.post("/api/v1/reports/search", json={"query": "fees"})
        assert store.similarity_search_with_score.call_args.kwargs["filter"] is None
    finally:
        app.dependency_overrides.pop(get_principal, None)


def test_reviewer_reads_a_document_in_page_order(mocker):
    from app.core import vector_store
    client = QdrantClient(":memory:")
    client.create_collection("kb", vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    client.upsert("kb", [models.PointStruct(id=i, vector=[1.0, 0.0],
                                            payload={"page_content": f"p{page}", "metadata": {"source": "a.pdf", "page": page}})
                         for i, page in [(1, 2), (2, 0), (3, 1)]])
    mocker.patch.object(vector_store, "get_qdrant_client", return_value=client)
    mocker.patch.object(vector_store.settings, "qdrant_collection_name", "kb")
    api = _reviewer("bob", ("rag:view",))
    try:
        r = api.get("/api/v1/reports/a.pdf/content")
        assert r.status_code == 200 and [c["text"] for c in r.json()["chunks"]] == ["p0", "p1", "p2"]
        assert api.get("/api/v1/reports/missing.pdf/content").status_code == 404
    finally:
        app.dependency_overrides.pop(get_principal, None)


def test_chat_retrieval_only_searches_customer_documents(mocker):
    """rank_customer_passages (used by the chat and by the staff preview) filters every search."""
    import asyncio
    from app.tools import tools
    store = mocker.MagicMock()
    retriever = mocker.MagicMock()
    retriever.invoke.return_value = []
    store.as_retriever.return_value = retriever
    mocker.patch.object(tools, "get_vector_store", return_value=store)
    assert asyncio.run(tools.rank_customer_passages("what are the fees")) == []
    for call in store.as_retriever.call_args_list:
        assert call.kwargs["search_kwargs"]["filter"] == customer_filter()
