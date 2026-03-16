import asyncio
from langchain_core.tools import tool, ToolException
import yfinance as yf
import pandas as pd
from ddgs import DDGS
from functools import lru_cache

from app.core.vector_store import get_vector_store

# Set pandas display options to show all data
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 1000)

import time
from loguru import logger

# Initialize the re-ranker model once
@lru_cache(maxsize=1)
def get_reranker_model():
    """
    Loads and returns the CrossEncoder re-ranker model.
    """
    # Import CrossEncoder here to avoid slow app startup/pytest issues
    from sentence_transformers import CrossEncoder

    # Using the model specified by the user
    model_name = "BAAI/bge-reranker-v2-m3"
    logger.info(f"Loading re-ranker model: {model_name}")
    start_time = time.time()
    model = CrossEncoder(model_name)
    end_time = time.time()
    logger.info(f"Re-ranker model loaded in {end_time - start_time:.2f} seconds.")
    return model


@tool
async def retrieve_from_reports(query: str) -> str:
    """
    Retrieve relevant information from uploaded financial reports to answer a query.
    This tool uses a re-ranking step to improve the relevance of retrieved documents.
    Use this tool to find in-depth information, analysis, or specific data points
    that are likely contained within your internal knowledge base of reports.
    :param query: A specific question or topic to search for in the reports.
    """
    logger.info(f"Executing retrieve_from_reports tool with query: {query}")
    try:
        vector_store = get_vector_store()
        # Retrieve more documents initially for re-ranking
        retriever = vector_store.as_retriever(search_kwargs={"k": 10})
        
        initial_relevant_docs = await asyncio.to_thread(retriever.invoke, query)
        
        if not initial_relevant_docs:
            return "No relevant information found in the uploaded reports."
        
        # Prepare documents for re-ranking
        passages = [doc.page_content for doc in initial_relevant_docs]
        
        # Get the re-ranker model
        reranker = get_reranker_model()
        
        # Create pairs of (query, passage) for the re-ranker
        sentence_pairs = [[query, passage] for passage in passages]
        
        # Score the pairs
        # The scores indicate relevance, higher is better
        logger.info("Performing re-ranking...")
        start_time = time.time()
        scores = await asyncio.to_thread(reranker.predict, sentence_pairs)
        end_time = time.time()
        logger.info(f"Re-ranking completed in {end_time - start_time:.2f} seconds.")
        
        # Combine documents with their scores and sort
        scored_docs = sorted(zip(initial_relevant_docs, scores), key=lambda x: x[1], reverse=True)
        
        # Select the top 3 re-ranked documents
        top_reranked_docs = [doc for doc, score in scored_docs[:3]]

        # Format the output
        formatted_output = "\n\n---\n\n".join([
            f"Source: {doc.metadata.get('source', 'N/A')}, Page: {doc.metadata.get('page', 'N/A')}\n\n{doc.page_content}"
            for doc in top_reranked_docs
        ])
        
        return f"Retrieved the following re-ranked information from uploaded reports:\n\n{formatted_output}"
    except Exception as e:
        raise ToolException(f"Error retrieving from reports with re-ranking: {e}")


@tool
async def get_stock_price(symbol: str) -> str:
    """
    Get the latest stock price data for a given symbol.
    :param symbol: The stock symbol, e.g., AAPL for Apple.
    """
    logger.info(f"Executing get_stock_price tool for symbol: {symbol}")
    try:
        ticker = await asyncio.to_thread(yf.Ticker, symbol)
        # Use history() to get the most recent data
        hist = await asyncio.to_thread(ticker.history, period="1d")
        if hist.empty:
            raise ToolException(f"Could not find price data for symbol: {symbol}. The symbol may be invalid.")
        
        latest_price_info = hist.iloc[-1]
        return f"""Latest price data for {symbol}:
Open: {latest_price_info['Open']:.2f}
High: {latest_price_info['High']:.2f}
Low: {latest_price_info['Low']:.2f}
Close: {latest_price_info['Close']:.2f}
Volume: {latest_price_info['Volume']}
"""
    except Exception as e:
        raise ToolException(f"Error fetching stock price for {symbol}: {e}")


@tool
async def get_financial_statements(symbol: str) -> str:
    """
    Get the most recent annual financial statements (Income Statement, Balance Sheet, and Cash Flow) for a given stock symbol.
    :param symbol: The stock symbol, e.g., AAPL for Apple.
    """
    logger.info(f"Executing get_financial_statements tool for symbol: {symbol}")
    try:
        ticker = await asyncio.to_thread(yf.Ticker, symbol)
        
        # Fetch annual data
        income_stmt = await asyncio.to_thread(getattr, ticker, 'income_stmt')
        balance_sheet = await asyncio.to_thread(getattr, ticker, 'balance_sheet')
        cash_flow = await asyncio.to_thread(getattr, ticker, 'cashflow')
        
        if income_stmt.empty and balance_sheet.empty and cash_flow.empty:
            raise ToolException(f"Could not find financial statements for symbol: {symbol}. The symbol may be invalid or data may not be available.")

        response = f"Financial Statements for {symbol} (Most Recent Year):\n\n"
        
        if not income_stmt.empty:
            response += "--- Income Statement ---\n"
            response += await asyncio.to_thread(income_stmt.iloc[:, 0].to_string)
            response += "\n\n"
        else:
            response += "--- Income Statement not available ---\n\n"

        if not balance_sheet.empty:
            response += "--- Balance Sheet ---\n"
            response += await asyncio.to_thread(balance_sheet.iloc[:, 0].to_string)
            response += "\n\n"
        else:
            response += "--- Balance Sheet not available ---\n\n"
            
        if not cash_flow.empty:
            response += "--- Cash Flow Statement ---\n"
            response += await asyncio.to_thread(cash_flow.iloc[:, 0].to_string)
            response += "\n"
        else:
            response += "--- Cash Flow Statement not available ---\n"
            
        return response
    except Exception as e:
        raise ToolException(f"Error fetching financial statements for {symbol}: {e}")


@tool
async def web_search(query: str) -> str:
    """
    Perform a web search for a given query and return the top 5 results.
    Useful for finding recent news, analyst ratings, or other relevant information.
    :param query: The search query.
    """
    logger.info(f"Executing web_search tool with query: {query}")
    try:
        with DDGS() as ddgs:
            results = await asyncio.to_thread(list, ddgs.text(query, max_results=5))
            if not results:
                return "No results found."
            
            return "\n\n".join([f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}" for r in results])
    except Exception as e:
        raise ToolException(f"Error performing web search for query '{query}': {e}")


from app.tools.memory_tools import get_user_profile, save_memory, recall_memories

# Unified tool registry for the agent.
tools = [get_stock_price, get_financial_statements, retrieve_from_reports, get_user_profile, save_memory, recall_memories]
