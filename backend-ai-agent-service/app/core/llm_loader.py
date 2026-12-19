from typing import Optional
from functools import lru_cache
from loguru import logger
from langchain_core.language_models import BaseChatModel
from app.core.usage import usage_logger
from typing import Any # Import Any for settings type hint

# from app.core.config import settings # Removed global import


# The SDK's own retries back off for minutes on a 429 or 503, so a turn hits its 120 s timeout before
# the agent's retry and fallback model (basic_agent.resilient) get a chance. Keep the SDK short.
GEMINI_MAX_RETRIES = 1
GEMINI_TIMEOUT_S = 60


def get_fallback_llm(settings: Any) -> Optional[BaseChatModel]:
    """A second Gemini model for when the main one is unavailable; None if not configured."""
    name = getattr(settings, "gemini_fallback_model_name", "")
    if settings.llm_provider != "gemini" or not name or name == settings.gemini_model_name:
        return None
    from langchain_google_genai import ChatGoogleGenerativeAI
    logger.info(f"Fallback Gemini LLM: {name}")
    return ChatGoogleGenerativeAI(model=name, google_api_key=settings.google_api_key,
                                  temperature=settings.llm_temperature, streaming=True,
                                  max_retries=GEMINI_MAX_RETRIES, timeout=GEMINI_TIMEOUT_S,
                                  callbacks=[usage_logger])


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
                max_retries=GEMINI_MAX_RETRIES,
                timeout=GEMINI_TIMEOUT_S,
                callbacks=[usage_logger],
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
