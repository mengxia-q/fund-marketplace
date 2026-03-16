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
    ollama_base_url: str = "http://192.168.12.166:11434"
    ollama_model_name: str = "mistral:7b"

    # OpenAI model configuration
    openai_api_key: str = "your-api-key-here"
    openai_base_url: str | None = None
    openai_model_name: str = "gpt-4o"

    # Gemini model configuration
    google_api_key: str = "your-google-api-key-here"
    gemini_model_name: str = "gemini-1.5-flash"

    # --- RAG & Vector Store Settings ---
    # Embedding model settings
    embedding_provider: Literal["ollama", "openai"] = "ollama"
    ollama_embedding_model_name: str = "nomic-embed-text:v1.5"
    openai_embedding_model_name: str = "text-embedding-3-small"

    # Qdrant vector store settings
    qdrant_url: str = "http://192.168.12.166:6333"
    qdrant_collection_name: str = "financial_reports"
    qdrant_user_memories_collection_name: str = "user_memories"

    # Postgres DB for persistent chat memory
    postgres_db_url: str = "postgresql://postgres:123456789@192.168.12.166:5432/financial_agent_db"

    # RAG upload directory
    upload_dir: str = "ragDoc"

    # --- LangSmith Tracing Settings ---
    langchain_tracing_v2: bool = False
    langchain_api_key: str | None = None
    langchain_project: str = "Financial AI Agent"

    # MCP Settings
    mcp_server_url: str = "http://localhost:8089"

    # Kafka Settings
    kafka_broker_url: str = "192.168.12.166:9092"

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