
from functools import lru_cache
from loguru import logger
from langchain_core.embeddings import Embeddings

from app.core.config import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> Embeddings:
    """
    Initialize and cache a single embedding model instance based on the provider 
    specified in the application settings.
    """
    provider = settings.embedding_provider
    
    if provider == "ollama":
        logger.info(f"Initializing Ollama embedding model: {settings.ollama_embedding_model_name} ...")
        try:
            from langchain_community.embeddings import OllamaEmbeddings
            embeddings = OllamaEmbeddings(
                model=settings.ollama_embedding_model_name,
                base_url=settings.ollama_base_url,
            )
            logger.success(f"Ollama embedding model '{settings.ollama_embedding_model_name}' initialized.")
            return embeddings
        except ImportError:
            logger.error("langchain-community is not installed. Please install it with `pip install langchain-community`.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Ollama embedding model: {e}")
            raise

    elif provider == "openai":
        logger.info(f"Initializing OpenAI embedding model: {settings.openai_embedding_model_name} ...")
        if not settings.openai_api_key or settings.openai_api_key == "your-api-key-here":
            raise ValueError("OPENAI_API_KEY is not set. Please set it in your .env file.")
        
        try:
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings(
                model=settings.openai_embedding_model_name,
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
            logger.success(f"OpenAI embedding model '{settings.openai_embedding_model_name}' initialized.")
            return embeddings
        except ImportError:
            logger.error("langchain-openai is not installed. Please install it with `pip install langchain-openai`.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI embedding model: {e}")
            raise

    else:
        raise ValueError(f"Unsupported embedding provider: {provider}")
