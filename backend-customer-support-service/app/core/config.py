from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    HOST: str = "0.0.0.0"
    PORT: int = 8002
    
    # Database
    DB_URL: str
    
    # Kafka
    KAFKA_BROKER: str = "localhost:9092"
    KAFKA_TOPIC_HANDOFF: str = "customer-support-handoff"
    
    # Security
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"

    # Customer context for agents: holdings come from the asset service's internal API.
    ASSET_SERVICE_URL: str = ""
    INTERNAL_SERVICE_TOKEN: str = ""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache
def get_settings():
    return Settings()

settings = get_settings()
