from typing import cast
from fastapi import Request, HTTPException, status
from langchain_core.runnables import Runnable
from langchain_ollama import ChatOllama
from psycopg_pool import AsyncConnectionPool # Import AsyncConnectionPool
from loguru import logger



def get_agent(request: Request) -> Runnable:
    """
    Return the global agent instance from app.state.
    """
    if not hasattr(request.app.state, "agent") or request.app.state.agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent service is not initialized.",
        )
    return request.app.state.agent

def get_llm(request: Request) -> ChatOllama:
    """
    Return the global LLM instance from app.state.
    """
    if not hasattr(request.app.state, "llm") or request.app.state.llm is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM service is not initialized.",
        )
    return request.app.state.llm

def get_db_pool(request: Request) -> AsyncConnectionPool:
    """
    Return the global database connection pool from app.state.
    """
    if not hasattr(request.app.state, "db_pool") or request.app.state.db_pool is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection pool is not initialized.",
        )
    return request.app.state.db_pool
