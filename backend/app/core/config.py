from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="RAG_",
        extra="ignore",
    )

    app_name: str = "Advanced RAG System"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str | None = Field(default=None, description="Optional complete database URL.")
    database_host: str = "localhost"
    database_port: int = 5433
    database_name: str = "advanced_rag"
    database_user: str = "rag_user"
    database_password: str = "postgres"
    opensearch_url: str = "http://localhost:9200"
    opensearch_username: str | None = None
    opensearch_password: str | None = None
    opensearch_verify_certs: bool = False
    opensearch_timeout: float = 5.0
    opensearch_index: str = "rag-chunks-v1"
    jwt_secret_key: str = "development-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    storage_path: str = "storage"
    max_upload_size_bytes: int = 10 * 1024 * 1024
    ingestion_max_attempts: int = 3
    ingestion_chunk_size: int = 1000
    ingestion_chunk_overlap: int = 150
    litellm_api_key: SecretStr | None = None
    litellm_api_base: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    llm_max_tokens: int = 800
    llm_temperature: float = 0.1
    litellm_timeout: float = 60.0

    @property
    def cors_origin_list(self) -> list[str]:
        """Return configured browser origins for CORS."""

        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_database_url(self) -> str:
        """Return a safely encoded SQLAlchemy database URL."""

        if self.database_url:
            return self.database_url

        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""

    return Settings()
