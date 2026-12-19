"""User memory tools.

The user id is never a tool argument. The model cannot see or choose it; it is read from the
run config, which the API fills from the verified access token (see app/core/auth.py).
"""

import asyncio
import uuid
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from loguru import logger
from pydantic import BaseModel, Field
import psycopg
from app.core.config import settings
from qdrant_client import QdrantClient
from app.core.embedding_loader import get_embedding_model

def current_user_id(config: RunnableConfig) -> str:
    """The authenticated user for this run. Raises if the run has no user (fail closed)."""
    user_id = (config or {}).get("configurable", {}).get("user_id")
    if not user_id:
        raise PermissionError("No authenticated user for this request.")
    return str(user_id)


@tool("get_user_profile")
async def get_user_profile(config: RunnableConfig) -> dict:
    """Gets the current user's profile (risk tolerance, preferred industries)."""
    user_id = current_user_id(config)
    logger.info(f"Executing get_user_profile tool for user_id: {user_id}")
    def db_call():
        with psycopg.connect(settings.postgres_db_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT risk_tolerance, preferred_industries FROM user_profiles WHERE user_id = %s""",
                    (user_id,)
                )
                result = cur.fetchone()
                if result:
                    return {"risk_tolerance": result[0], "preferred_industries": result[1]}
                return {"error": "User profile not found."}
    return await asyncio.to_thread(db_call)

class SaveMemoryInput(BaseModel):
    memory: str = Field(..., description="The information to be remembered.")

@tool("save_memory", args_schema=SaveMemoryInput)
async def save_memory(memory: str, config: RunnableConfig) -> dict:
    """Saves a piece of information to the current user's long-term memory."""
    user_id = current_user_id(config)
    logger.info(f"Executing save_memory tool for user_id: {user_id}")
    embedding_model = get_embedding_model()
    vector = await asyncio.to_thread(embedding_model.embed_query, memory)
    client = QdrantClient(settings.qdrant_url)
    await asyncio.to_thread(
        client.upsert,
        collection_name=settings.qdrant_user_memories_collection_name,
        points=[
            {
                # Qdrant ids must be integers or UUIDs; uuid5 keeps the same memory idempotent per user.
                "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{user_id}:{memory}")),
                "vector": vector,
                "payload": {"user_id": user_id, "memory": memory}
            }
        ]
    )
    return {"status": "Memory saved."}

class RecallMemoriesInput(BaseModel):
    topic: str = Field(..., description="The topic to search for in the user's memories.")

@tool("recall_memories", args_schema=RecallMemoriesInput)
async def recall_memories(topic: str, config: RunnableConfig) -> dict:
    """Recalls the current user's long-term memories on a given topic."""
    user_id = current_user_id(config)
    logger.info(f"Executing recall_memories tool for user_id: {user_id} with topic: {topic}")
    embedding_model = get_embedding_model()
    vector = await asyncio.to_thread(embedding_model.embed_query, topic)
    client = QdrantClient(settings.qdrant_url)
    results = await asyncio.to_thread(
        client.search,
        collection_name=settings.qdrant_user_memories_collection_name,
        query_vector=vector,
        query_filter={"must": [{"key": "user_id", "match": {"value": user_id}}]}
    )
    return {"memories": [result.payload["memory"] for result in results]}
