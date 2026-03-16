from functools import lru_cache
from loguru import logger
from langchain_core.language_models import BaseChatModel
from typing import Any # Import Any for settings type hint

# from app.core.config import settings # Removed global import


def get_llm(settings: Any) -> BaseChatModel:
    """
    Initialize and cache a single LLM instance based on the provider specified
    in the application settings.
    """
    if settings.llm_provider == "ollama":
        logger.info(f"Initializing Ollama LLM: {settings.ollama_model_name} ...")
        try:
            from langchain_ollama import ChatOllama

            llm = ChatOllama(
                model=settings.ollama_model_name,
                base_url=settings.ollama_base_url,
                temperature=settings.llm_temperature,
                timeout=300.0,
                keep_alive="5m",
            )
            logger.success(f"Ollama LLM '{settings.ollama_model_name}' initialized.")
            return llm
        except ImportError:
            logger.error("langchain-ollama is not installed. Please install it with `pip install langchain-ollama`.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Ollama LLM: {e}")
            raise

    elif settings.llm_provider == "openai":
        logger.info(f"Initializing OpenAI LLM: {settings.openai_model_name} ...")
        if not settings.openai_api_key or settings.openai_api_key == "your-api-key-here":
            raise ValueError("OPENAI_API_KEY is not set. Please set it in your .env file.")
        
        try:
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=settings.openai_model_name,
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                temperature=settings.llm_temperature,
                streaming=True,
            )
            logger.success(f"OpenAI LLM '{settings.openai_model_name}' initialized.")
            return llm
        except ImportError:
            logger.error("langchain-openai is not installed. Please install it with `pip install langchain-openai`.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI LLM: {e}")
            raise

    elif settings.llm_provider == "gemini":
        logger.info(f"Initializing Gemini LLM: {settings.gemini_model_name} ...")
        if not settings.google_api_key or settings.google_api_key == "your-google-api-key-here":
            raise ValueError("GOOGLE_API_KEY is not set. Please set it in your .env file.")

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            llm = ChatGoogleGenerativeAI(
                model=settings.gemini_model_name,
                google_api_key=settings.google_api_key,
                temperature=settings.llm_temperature,
                streaming=True,
            )
            logger.success(f"Gemini LLM '{settings.gemini_model_name}' initialized.")
            return llm
        except ImportError:
            logger.error("langchain-google-genai is not installed. Please install it with `pip install langchain-google-genai`.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Gemini LLM: {e}")
            raise

    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
