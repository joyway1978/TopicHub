"""Configuration management for Topic Hub Web Backend."""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    All settings have sensible defaults for local development.
    Production values should be set via environment variables or .env file.
    """

    # Database settings
    database_url: str = Field(
        default="sqlite:///data/topic_hub.db",
        description="Main database URL for storing topics and platforms"
    )
    queue_url: str = Field(
        default="sqlite:///data/queue/task_queue.db",
        description="Task queue database URL"
    )

    # Cache settings
    cache_dir: str = Field(
        default="data/cache",
        description="Directory for cache files"
    )
    cache_ttl: int = Field(
        default=300,
        description="Default cache TTL in seconds"
    )

    # Scheduler settings
    scheduler_enabled: bool = Field(
        default=True,
        description="Enable APScheduler for background tasks"
    )
    fetch_interval_minutes: int = Field(
        default=5,
        description="Interval between scheduled fetch jobs"
    )
    queue_process_interval_seconds: int = Field(
        default=30,
        description="Interval between queue processing jobs"
    )
    cleanup_cron_hour: int = Field(
        default=2,
        description="Hour for daily cleanup job (24h format)"
    )
    cleanup_cron_minute: int = Field(
        default=0,
        description="Minute for daily cleanup job"
    )

    # API settings
    api_title: str = "Topic Hub API"
    api_description: str = "RESTful API for accessing hot topics from Chinese social media platforms"
    api_version: str = "1.0.0"
    cors_origins: list = Field(default=["*"], description="Allowed CORS origins")

    # Data retention
    data_retention_days: int = Field(
        default=30,
        description="Number of days to retain topic data"
    )
    queue_retention_days: int = Field(
        default=7,
        description="Number of days to retain completed queue tasks"
    )

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the global settings instance.

    Returns:
        Settings instance (singleton pattern)
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Reset the global settings instance.

    Useful for testing to ensure fresh settings.
    """
    global _settings
    _settings = None
