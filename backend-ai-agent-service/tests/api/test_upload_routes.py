import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

pytestmark = pytest.mark.asyncio

async def test_list_reports_success(mocker):
    # Mock the get_all_documents_metadata function
    mock_metadata = [{"source": "report1.pdf"}, {"source": "report2.txt"}]
    mocker.patch(
        "app.api.upload_routes.get_all_documents_metadata",
        return_value=mock_metadata,
        new_callable=mocker.AsyncMock
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/reports")

    assert response.status_code == 200
    assert response.json() == {"documents": mock_metadata}

async def test_list_reports_error(mocker):
    mocker.patch(
        "app.api.upload_routes.get_all_documents_metadata",
        side_effect=Exception("Qdrant connection error"),
        new_callable=mocker.AsyncMock
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/reports")

    assert response.status_code == 500
    assert "Failed to list documents" in response.json()["detail"]

async def test_clear_reports_success(mocker):
    mocker.patch(
        "app.api.upload_routes.clear_vector_store",
        return_value=None,
        new_callable=mocker.AsyncMock
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.delete("/api/v1/reports")

    assert response.status_code == 200
    assert "cleared" in response.json()["message"]

async def test_delete_report_success(mocker):
    mocker.patch(
        "app.api.upload_routes.delete_document",
        return_value=None,
        new_callable=mocker.AsyncMock
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.delete("/api/v1/reports/test_report.pdf")

    assert response.status_code == 200
    assert "successfully deleted" in response.json()["message"]

async def test_search_reports_success(mocker):
    # Mock get_vector_store and similarity_search_with_score
    mock_vs = mocker.MagicMock()
    
    class MockDoc:
        def __init__(self, content, metadata):
            self.page_content = content
            self.metadata = metadata

    mock_docs = [
        (MockDoc("Content 1", {"source": "f1.txt"}), 0.9),
        (MockDoc("Content 2", {"source": "f2.txt"}), 0.8)
    ]
    mock_vs.similarity_search_with_score.return_value = mock_docs

    mocker.patch("app.api.upload_routes.get_vector_store", return_value=mock_vs)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/v1/reports/search", json={"query": "test query", "rerank": False})

    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 2
    assert data["results"][0]["page_content"] == "Content 1"
    assert data["results"][0]["metadata"]["source"] == "f1.txt"
    assert data["results"][0]["score"] == 0.9


def test_txt_header_becomes_citation_metadata():
    from app.api.upload_routes import document_header
    text = ("Title: US Treasury Bond 4 Factsheet\nFund code: 000004\nAs of: 2026-11-30\n"
            "Publisher: MM Fund Corp\n\nObjective: ...\nNot: a header line")
    assert document_header(text) == {"title": "US Treasury Bond 4 Factsheet", "fund_code": "000004",
                                      "as_of": "2026-11-30", "publisher": "MM Fund Corp"}
    assert document_header("Plain text with no header.\nMore text.") == {}
