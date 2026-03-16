import asyncio
from langchain_core.tools import tool
from loguru import logger
from pydantic import BaseModel, Field
import psycopg
from app.core.config import settings
from qdrant_client import QdrantClient
from app.core.embedding_loader import get_embedding_model

class GetUserProfileInput(BaseModel):
    user_id: str = Field(..., description="The ID of the user whose profile to retrieve.")

@tool("get_user_profile", args_schema=GetUserProfileInput)
async def get_user_profile(user_id: str) -> dict:
    """Gets a user's profile from the database."""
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
    user_id: str = Field(..., description="The ID of the user to associate the memory with.")
    memory: str = Field(..., description="The information to be remembered.")

@tool("save_memory", args_schema=SaveMemoryInput)
async def save_memory(user_id: str, memory: str) -> dict:
    """Saves a piece of information to the user's long-term memory."""
    logger.info(f"Executing save_memory tool for user_id: {user_id}")
    embedding_model = get_embedding_model()
    vector = await asyncio.to_thread(embedding_model.embed_query, memory)
    client = QdrantClient(settings.qdrant_url)
    await asyncio.to_thread(
        client.upsert,
        collection_name=settings.qdrant_user_memories_collection_name,
        points=[
            {
                "id": f"{user_id}:{memory}",
                "vector": vector,
                "payload": {"user_id": user_id, "memory": memory}
            }
        ]
    )
    return {"status": "Memory saved."}

class RecallMemoriesInput(BaseModel):
    user_id: str = Field(..., description="The ID of the user whose memories to recall.")
    topic: str = Field(..., description="The topic to search for in the user's memories.")

@tool("recall_memories", args_schema=RecallMemoriesInput)
async def recall_memories(user_id: str, topic: str) -> dict:
    """Recalls long-term memories for a user on a given topic."""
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
