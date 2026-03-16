import os # Import os module
from functools import lru_cache
from loguru import logger
from qdrant_client import QdrantClient, models
from langchain_qdrant import Qdrant

from app.core.config import settings # Import settings
from app.core.embedding_loader import get_embedding_model


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    """
    Initialize and return a singleton Qdrant client instance.
    """
    logger.info("Initializing Qdrant client...")
    client = QdrantClient(url=settings.qdrant_url)
    logger.success("Qdrant client initialized.")
    return client


@lru_cache(maxsize=1)
def get_vector_store() -> Qdrant:
    """
    Initialize and return a singleton Qdrant vector store instance.
    """
    logger.info("Initializing Qdrant vector store...")
    
    client = get_qdrant_client()
    embedding_model = get_embedding_model()
    collection_name = settings.qdrant_collection_name

    # Check if collection exists, if not, create it
    try:
        client.get_collection(collection_name=collection_name)
        logger.info(f"Qdrant collection '{collection_name}' already exists.")
    except Exception as e:
        logger.warning(f"Qdrant collection '{collection_name}' not found. Creating it...")
        vector_size = len(embedding_model.embed_query("test")) # Get embedding size
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )
        logger.success(f"Qdrant collection '{collection_name}' created.")

    vector_store = Qdrant(
        client=client,
        collection_name=collection_name,
        embeddings=embedding_model,
    )
    
    logger.success(f"Qdrant vector store initialized for collection: '{settings.qdrant_collection_name}'")
    return vector_store


async def get_all_documents_metadata() -> list[dict]:
    """
    Retrieve metadata for all unique documents in the vector store.
    """
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection_name
    
    try:
        # Use a scrolling search to get all points. We only need the payload.
        # We can't directly get *unique* sources, so we fetch all and process in memory.
        all_points = []
        next_offset = None
        while True:
            response, next_offset = client.scroll(
                collection_name=collection_name,
                limit=250,
                with_payload=True,
                with_vectors=False,
                offset=next_offset
            )
            all_points.extend(response)
            if next_offset is None:
                break
        
        # Use a dictionary to store the latest version of each unique source
        unique_sources = {}
        for point in all_points:
            source = point.payload.get("metadata", {}).get("source")
            if source:
                # You could add logic here to decide which metadata to keep if a source appears multiple times
                # For now, we just keep the one from the last point we encounter
                unique_sources[source] = point.payload.get("metadata", {})
                
        return list(unique_sources.values())

    except Exception as e:
        # This can happen if the collection doesn't exist yet
        if "not found" in str(e).lower():
            logger.warning(f"Collection '{collection_name}' not found. Returning empty list.")
            return []
        logger.error(f"Failed to retrieve document metadata: {e}")
        raise


async def clear_vector_store():
    """
    Deletes and recreates the entire Qdrant collection.
    """
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection_name
    vector_size = len(get_embedding_model().embed_query("test"))

    logger.warning(f"Attempting to clear collection: {collection_name}")
    try:
        # First, delete all physical files in the upload directory
        upload_path = settings.upload_dir
        if os.path.exists(upload_path):
            for filename in os.listdir(upload_path):
                file_path = os.path.join(upload_path, filename)
                if os.path.isfile(file_path):
                    os.remove(file_path)
                    logger.success(f"Successfully deleted physical file: {file_path}")
            logger.success(f"Successfully cleared all physical files from: {upload_path}")
        else:
            logger.warning(f"Upload directory not found: {upload_path}. No physical files to delete.")

        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )
        logger.success(f"Successfully cleared and recreated collection: {collection_name}")
    except Exception as e:
        logger.error(f"Failed to clear collection: {e}")
        raise


async def delete_document(source: str):
    """
    Deletes all vectors associated with a specific source document AND the physical file.
    """
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection_name
    
    logger.warning(f"Attempting to delete document with source: {source}")
    try:
        # Delete from Qdrant
        client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.source",
                            match=models.MatchValue(value=source),
                        )
                    ]
                )
            ),
        )
        logger.success(f"Successfully deleted document vectors for source: {source}")

        # Delete the physical file
        file_path = os.path.join(settings.upload_dir, source)
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.success(f"Successfully deleted physical file: {file_path}")
        else:
            logger.warning(f"Physical file not found for deletion: {file_path}")

    except Exception as e:
        logger.error(f"Failed to delete document with source {source}: {e}")
        raise
