import asyncio
import re
from langchain_core.tools import tool, ToolException
from functools import lru_cache

from app.core.vector_store import get_vector_store
from app.core.rag_access import customer_filter
from app.services.citations import CHUNK_SEPARATOR, format_passage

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
    model = CrossEncoder(model_name, max_length=512)  # passages are about 1,000 characters
    end_time = time.time()
    logger.info(f"Re-ranker model loaded in {end_time - start_time:.2f} seconds.")
    return model


FUND_CODE = re.compile(r"\b\d{6}\b")
DOCUMENT_NAME = re.compile(r"[\w.-]+\.(?:pdf|txt)\b", re.IGNORECASE)
FUND_WORDS = re.compile(r"\b(funds?|holds?|holding|holdings|factsheets?)\b", re.IGNORECASE)
CANDIDATES = 12     # passages retrieved before re-ranking (re-ranking runs on CPU: keep it small)
TOP_PASSAGES = 4    # passages given to the model


async def rank_customer_passages(query: str, top: int = TOP_PASSAGES) -> list:
    """The passages the customer chat gives the model for this query, best first, as (document, score).
    Shared with the staff console's test retrieval, so staff see exactly what a customer would get."""
    vector_store = get_vector_store()
    # Retrieve more documents initially for re-ranking. The chat serves customers only, so it
    # searches public and customer documents; internal documents are filtered out by Qdrant.
    # The 15 factsheets are near-identical in wording, so a question naming a fund code searches
    # that fund's factsheet first; the general search adds the rest.
    initial_relevant_docs = []
    code = FUND_CODE.search(query)
    named = DOCUMENT_NAME.search(query)
    if named:
        # The customer named a document ("summarize fund_note.pdf"): read that document.
        doc_retriever = vector_store.as_retriever(
            search_kwargs={"k": TOP_PASSAGES, "filter": customer_filter(source=named.group(0))})
        initial_relevant_docs = await asyncio.to_thread(doc_retriever.invoke, query)
    elif code:
        fund_retriever = vector_store.as_retriever(
            search_kwargs={"k": 4, "filter": customer_filter(code.group(0))})
        initial_relevant_docs = await asyncio.to_thread(fund_retriever.invoke, query)
    elif FUND_WORDS.search(query):
        # A question about funds in general ("which funds hold AMD?"): long reports on the same
        # subject would crowd the factsheets out of the candidates, so search the factsheets too.
        factsheet_retriever = vector_store.as_retriever(
            search_kwargs={"k": 6, "filter": customer_filter(factsheets_only=True)})
        initial_relevant_docs = await asyncio.to_thread(factsheet_retriever.invoke, query)
    retriever = vector_store.as_retriever(search_kwargs={"k": CANDIDATES, "filter": customer_filter()})
    seen = {d.page_content for d in initial_relevant_docs}
    initial_relevant_docs += [d for d in await asyncio.to_thread(retriever.invoke, query)
                              if d.page_content not in seen]
    if not initial_relevant_docs:
        return []
    reranker = get_reranker_model()
    sentence_pairs = [[query, doc.page_content] for doc in initial_relevant_docs]
    logger.info("Performing re-ranking...")
    start_time = time.time()
    scores = await asyncio.to_thread(reranker.predict, sentence_pairs)
    logger.info(f"Re-ranking completed in {time.time() - start_time:.2f} seconds.")
    return sorted(zip(initial_relevant_docs, scores), key=lambda x: x[1], reverse=True)[:top]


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
        top_reranked_docs = [doc for doc, _ in await rank_customer_passages(query)]
        if not top_reranked_docs:
            return "No relevant information found in the uploaded reports."

        # Format the output
        formatted_output = CHUNK_SEPARATOR.join(
            format_passage(doc.metadata, doc.page_content) for doc in top_reranked_docs)
        
        return f"Retrieved the following re-ranked information from uploaded reports:\n\n{formatted_output}"
    except Exception as e:
        raise ToolException(f"Error retrieving from reports with re-ranking: {e}")


from app.tools.memory_tools import get_user_profile, save_memory, recall_memories

# Unified tool registry for the agent. Account and fund data come from the MCP server (mcp_client);
# live market data and web search are deliberately out of scope for a fund-marketplace assistant.
tools = [retrieve_from_reports, get_user_profile, save_memory, recall_memories]
