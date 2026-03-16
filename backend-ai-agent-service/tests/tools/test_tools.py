import pytest
import pandas as pd
from unittest.mock import MagicMock
from app.tools.tools import get_stock_price, get_financial_statements, retrieve_from_reports, web_search

pytestmark = pytest.mark.asyncio

async def test_get_stock_price_success(mocker):
    # Mock yfinance Ticker 
    mock_ticker = mocker.MagicMock()
    
    # Create a dummy DataFrame that mimics what history returns
    import pandas as pd
    data = {'Open': [150.0], 'High': [155.0], 'Low': [149.0], 'Close': [154.0], 'Volume': [1000000]}
    df = pd.DataFrame(data)
    
    mock_ticker.history.return_value = df
    mocker.patch('yfinance.Ticker', return_value=mock_ticker)

    result = await get_stock_price.ainvoke({"symbol": "AAPL"})
    
    assert "Latest price data for AAPL" in result
    assert "Open: 150.00" in result
    assert "Close: 154.00" in result

async def test_get_financial_statements_success(mocker):
    mock_ticker = mocker.MagicMock()
    
    # Needs to return a non-empty dataframe for at least one statement
    data = {'2023': [1000]}
    df = pd.DataFrame(data, index=['Revenue'])
    
    # Assign properties directly instead of patching builtins.getattr to avoid recursion
    mock_ticker.income_stmt = df
    mock_ticker.balance_sheet = pd.DataFrame() # empty to cover other branches
    mock_ticker.cashflow = pd.DataFrame()
    
    mocker.patch('yfinance.Ticker', return_value=mock_ticker)

    result = await get_financial_statements.ainvoke({"symbol": "AAPL"})
    
    assert "Financial Statements for AAPL" in result
    assert "Revenue" in result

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

async def test_web_search_success(mocker):
    mock_ddgs = mocker.MagicMock()
    
    # Mock ddgs.text to return an iterable of results
    mock_ddgs.text.return_value = [
        {"title": "Test Result", "href": "http://test.com", "body": "This is a test web result."}
    ]
    
    # The context manager returns the mock itself
    mocker.patch("app.tools.tools.DDGS", return_value=mocker.MagicMock(__enter__=lambda x: mock_ddgs, __exit__=lambda *args: None))

    result = await web_search.ainvoke({"query": "test query"})
    
    assert "Title: Test Result" in result
    assert "http://test.com" in result
