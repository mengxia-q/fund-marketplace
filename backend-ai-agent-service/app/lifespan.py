import sys
import logging
from typing import TypedDict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import get_settings
from app.core.llm_loader import get_llm, get_fallback_llm
from app.agents.basic_agent import assemble_langgraph_agent
from app.core.vector_store import get_qdrant_client
from app.core.embedding_loader import get_embedding_model
from app.services.mcp_client import mcp_client
from qdrant_client import models

# Intercept standard logging to ensure all logs are captured
class InterceptHandler(logging.Handler):
    def emit(self, record):
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


logging.basicConfig(handlers=[InterceptHandler()], level=logging.INFO, force=True)


class AppState(TypedDict):
    """Shared state carried through FastAPI lifespan."""
    llm: BaseChatModel
    agent: Runnable
    db_pool: AsyncConnectionPool
    checkpointer: AsyncPostgresSaver

db_pool: AsyncConnectionPool | None = None
llm: BaseChatModel | None = None
agent: Runnable | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool, llm, agent
    """
    Initialize global resources (LLM, Postgres checkpointer, agent) and
    tear them down on shutdown.
    """
    # ----- Startup -----
    # Configure logging for debugging
    logger.remove()
    logger.add(sys.stderr, level="DEBUG")

    settings = get_settings()
    logger.info("App starting, config ready.")

    # --- LangSmith Diagnostics ---
    if settings.langchain_tracing_v2:
        logger.success(f"LangSmith tracing is ENABLED for project: '{settings.langchain_project}'")
        if not settings.langchain_api_key:
            logger.warning("LangSmith API key is NOT set. Tracing will not work.")
        else:
            logger.success("LangSmith API key is set.")
    else:
        logger.warning("LangSmith tracing is DISABLED.")
    # -------------------------


    try:
        # 1) Establish Postgres connection pool
        logger.info("Initializing Postgres connection pool...")
        db_pool = AsyncConnectionPool(
            settings.postgres_db_url,
            min_size=1,
            max_size=10,
        )
        await db_pool.wait() # Wait for the pool to be ready
        logger.success("Postgres connection pool initialized.")

        # 2) Ensure Qdrant collections exist
        logger.info("Checking/creating Qdrant collections...")
        qdrant_client = get_qdrant_client()
        embedding_model = get_embedding_model()
        vector_size = len(embedding_model.embed_query("test"))
        
        try:
            qdrant_client.get_collection(collection_name=settings.qdrant_user_memories_collection_name)
            logger.info(f"Qdrant collection '{settings.qdrant_user_memories_collection_name}' already exists.")
        except Exception:
            logger.warning(f"Qdrant collection '{settings.qdrant_user_memories_collection_name}' not found. Creating it...")
            qdrant_client.recreate_collection(
                collection_name=settings.qdrant_user_memories_collection_name,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )
            logger.success(f"Qdrant collection '{settings.qdrant_user_memories_collection_name}' created.")


        # 3) Construct Postgres checkpointer (using default serializer)
        logger.info("Constructing LangGraph Postgres checkpointer...")
        checkpointer = AsyncPostgresSaver(db_pool, serde=JsonPlusSerializer()) # Pass db_pool as positional argument
        logger.success("LangGraph Postgres checkpointer constructed.")

        # 3.5) Connect MCP Client
        logger.info("Connecting to MCP Client...")
        await mcp_client.connect()
        mcp_tools = await mcp_client.list_tools()
        logger.info(f"Loaded {len(mcp_tools)} MCP tools.")
        # Tool calls open their own sessions; do not keep a long-lived one that can expire.
        await mcp_client.close()

        # 4) Load LLM and assemble multi-node/Agent graph, explicitly pass checkpointer for recoverability/replay
        logger.info("Loading LLM and assembling agent...")
        llm = get_llm(settings) # Pass settings to get_llm
        agent = assemble_langgraph_agent(llm, checkpointer=checkpointer, mcp_tools=mcp_tools,
                                         fallback_llm=get_fallback_llm(settings))
        logger.success("LLM loaded and agent assembled.")

        # 5) Attach shared instances to app.state for routes/dependency injection
        app.state.llm = llm
        app.state.agent = agent
        app.state.db_pool = db_pool
        app.state.checkpointer = checkpointer

        # Assign to global variables
        globals()["llm"] = llm
        globals()["agent"] = agent
        globals()["db_pool"] = db_pool

        logger.info("Lifespan init completed: LLM, PostgresSaver, Agent are ready.")

        # Load the re-ranker in the background: loading it on the first document question took
        # about 70 s. The service answers other questions meanwhile.
        if settings.preload_reranker:
            import asyncio
            from app.tools.tools import get_reranker_model
            asyncio.get_running_loop().run_in_executor(None, get_reranker_model)

        yield # Application runs here
    finally:
        logger.info("Shutting down application...")
        # ----- Shutdown -----
        await mcp_client.close()
        
        # Close resources as needed (Postgres connection pool)
        if db_pool:
            try:
                logger.info("Closing Postgres connection pool...")
                await db_pool.close()
                logger.success("Postgres connection pool closed.")
            except Exception as e:
                logger.warning(f"Error closing Postgres pool: {e}")
        logger.info("App shutdown. Resources released.")