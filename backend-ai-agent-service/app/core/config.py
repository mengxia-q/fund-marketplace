from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # App info
    app_name: str = "Agent Service Demo"
    debug: bool = True

    # LLM general settings，use .env first
    llm_provider: Literal["ollama", "openai", "gemini"] = "ollama"
    llm_temperature: float = 0.7

    # Ollama model configuration
    ollama_base_url: str = "http://localhost:11434"
    ollama_model_name: str = "mistral:7b"

    # OpenAI model configuration
    openai_api_key: str = "your-api-key-here"
    openai_base_url: str | None = None
    openai_model_name: str = "gpt-4o"

    # Gemini model configuration
    google_api_key: str = "your-google-api-key-here"
    gemini_model_name: str = "gemini-3.5-flash-lite"
    # Used when the main model fails twice in a row (for example 503, model overloaded). Empty = none.
    gemini_fallback_model_name: str = "gemini-3.1-flash-lite"

    # --- RAG & Vector Store Settings ---
    # Embedding model settings
    embedding_provider: Literal["ollama", "openai"] = "ollama"
    ollama_embedding_model_name: str = "nomic-embed-text:v1.5"
    openai_embedding_model_name: str = "text-embedding-3-small"

    # Qdrant vector store settings
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "financial_reports"
    qdrant_user_memories_collection_name: str = "user_memories"

    # Postgres DB for persistent chat memory
    postgres_db_url: str = "postgresql://postgres:postgres@localhost:5432/financial_agent_db"

    # RAG upload directory
    upload_dir: str = "ragDoc"
    # Four-eyes review: the person who uploaded a document may not approve it.
    rag_require_second_reviewer: bool = True
    # Answer checks (advice wording, portfolio totals, citation numbers): "block" replaces a failing
    # answer with a fixed reply; "log" only records it (for tuning the checks, never in production).
    answer_check_mode: Literal["block", "log"] = "block"

    # --- LangSmith Tracing Settings ---
    langchain_tracing_v2: bool = False
    langchain_api_key: str | None = None
    langchain_project: str = "Financial AI Agent"

    # --- Security ---
    # Same secret the Java services use to sign access tokens. Empty means every request is rejected.
    jwt_secret: str = ""
    preload_reranker: bool = True  # load the re-ranker at startup instead of on first use
    jwt_algorithm: str = "HS256"
    # Shared secret for service-to-service calls (sent to the MCP server). Empty means MCP calls are rejected.
    internal_service_token: str = ""

    # MCP Settings
    mcp_server_url: str = "http://localhost:8089"

    # Kafka Settings
    kafka_broker_url: str = "localhost:9092"

    # pydantic-settings config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()