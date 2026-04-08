"""Application configuration settings"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""

    # Application
    app_name: str = "DataAnalyticsSandbox API"
    app_version: str = "0.1.0"
    debug: bool = True

    # API
    api_prefix: str = "/api"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/dataanalytics_sandbox"

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4-turbo-preview"

    # E2B Sandbox
    e2b_api_key: str = ""

    # Vercel Blob Storage
    vercel_blob_token: str = ""

    # Limits
    max_file_size_mb: int = 100
    max_execution_time_seconds: int = 60
    max_conversation_history: int = 10
    disable_ssl_verification: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
