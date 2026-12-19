import pytest
from app.tools.tools import retrieve_from_reports

pytestmark = pytest.mark.asyncio

async def test_retrieve_from_reports_success(mocker):
    # Mock get_vector_store
    mock_vs = mocker.MagicMock()
    mock_retriever = mocker.MagicMock()
    
    class MockDoc:
        def __init__(self, content, metadata):
            self.page_content = content
            self.metadata = metadata

    mock_docs = [MockDoc("Important report content", {"source": "report.pdf", "page": 1})]
    mock_retriever.invoke.return_value = mock_docs
    mock_vs.as_retriever.return_value = mock_retriever
    mocker.patch("app.tools.tools.get_vector_store", return_value=mock_vs)

    # Mock get_reranker_model
    mock_reranker = mocker.MagicMock()
    mock_reranker.predict.return_value = [0.9] # Single score
    mocker.patch("app.tools.tools.get_reranker_model", return_value=mock_reranker)

    result = await retrieve_from_reports.ainvoke({"query": "What is important?"})
    
    assert "Important report content" in result
    assert "Source: report.pdf" in result
