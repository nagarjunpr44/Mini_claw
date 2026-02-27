"""
Application settings using Pydantic Settings.

Loads configuration from environment variables and .env file.
Auto-creates necessary data directories on initialization.
"""

import os
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env into os.environ so nested BaseSettings models can read them
load_dotenv(override=False)


class GitConfig(BaseSettings):
    """Git auto-commit configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    auto_commit: bool = Field(default=True, description="Enable automatic git commits")
    commit_frequency: Literal["per_message", "per_session", "manual"] = Field(
        default="per_message", description="How often to auto-commit"
    )


class LLMConfig(BaseSettings):
    """LLM provider configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    default_provider: Literal["openai", "anthropic"] = Field(
        default="openai", description="Default LLM provider"
    )
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o", description="OpenAI model name")
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API key")
    anthropic_model: str = Field(
        default="claude-sonnet-4-20250514", description="Anthropic model name"
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small", description="OpenAI embedding model"
    )


class MemoryConfig(BaseSettings):
    """Memory and RAG configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    max_context_tokens: int = Field(default=4000, description="Max tokens in context")
    rag_similarity_threshold: float = Field(
        default=0.7, description="Minimum similarity for RAG results"
    )
    rag_top_k: int = Field(default=5, description="Number of RAG results to retrieve")
    embedding_cache_size: int = Field(default=256, description="LRU cache size for embeddings")


class AgentConfig(BaseSettings):
    """Agent execution configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    max_iterations: int = Field(default=3, description="Max agent execution iterations")
    skill_execution_timeout: int = Field(
        default=30, description="Skill execution timeout in seconds"
    )


class OrchestrationConfig(BaseSettings):
    """Multi-agent orchestration configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    orchestrator_type: Literal["simple", "supervisor"] = Field(
        default="supervisor",
        description="Orchestrator: 'simple' (single agent) or 'supervisor' (multi-agent)"
    )
    
    enable_checkpointing: bool = Field(
        default=True,
        description="Enable LangGraph state checkpointing for resumability"
    )
    
    checkpoint_db_path: str = Field(
        default="data/checkpoints.db",
        description="SQLite path for checkpoints"
    )
    
    max_supervisor_iterations: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Max iterations for supervisor routing loop"
    )
    
    max_same_specialist_calls: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Max times to route to the same specialist before forcing synthesis"
    )
    
    specialist_timeout: int = Field(
        default=120,
        ge=10,
        le=600,
        description="Timeout per specialist execution (seconds)"
    )


class DatabaseConfig(BaseSettings):
    """Database configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/miniclaw.db",
        description="Database connection URL (PostgreSQL, SQLite, etc.)"
    )
    pool_size: int = Field(default=5, description="Connection pool size")
    max_overflow: int = Field(default=10, description="Max connections beyond pool_size")
    pool_pre_ping: bool = Field(default=True, description="Test connections before use")
    echo: bool = Field(default=False, description="Log SQL statements (debug)")


class TravelAPIConfig(BaseSettings):
    """Travel API keys configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    amadeus_api_key: Optional[str] = Field(default=None, description="Amadeus API key")
    amadeus_api_secret: Optional[str] = Field(default=None, description="Amadeus API secret")
    openweathermap_api_key: Optional[str] = Field(
        default=None, description="OpenWeatherMap API key"
    )
    exchangerate_api_key: Optional[str] = Field(
        default=None, description="ExchangeRate-API key"
    )
    google_places_api_key: Optional[str] = Field(
        default=None, description="Google Places API key"
    )
    yelp_api_key: Optional[str] = Field(default=None, description="Yelp Fusion API key")


class BookingConfig(BaseSettings):
    """Booking system configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    mock_booking_enabled: bool = Field(
        default=True, description="Use mock booking flow (no real payments)"
    )
    booking_confirmation_email: bool = Field(
        default=True, description="Send booking confirmation emails"
    )
    max_iterations_per_trip: int = Field(
        default=5, description="Max refinement iterations per trip planning"
    )
    sendgrid_api_key: Optional[str] = Field(default=None, description="SendGrid API key")
    notification_email_from: str = Field(
        default="noreply@miniclaw.ai", description="From email address"
    )


class APIConfig(BaseSettings):
    """FastAPI server configuration."""

    model_config = SettingsConfigDict(extra="ignore")

    host: str = Field(default="0.0.0.0", description="API host")
    port: int = Field(default=8000, description="API port")
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:8080", description="CORS origins"
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins as list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Nested configurations
    git_config: GitConfig = Field(default_factory=GitConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    orchestration: OrchestrationConfig = Field(default_factory=OrchestrationConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    travel_api: TravelAPIConfig = Field(default_factory=TravelAPIConfig)
    booking: BookingConfig = Field(default_factory=BookingConfig)
    api: APIConfig = Field(default_factory=APIConfig)

    # Directory configuration
    data_dir: Path = Field(default=Path("./data"), description="Base data directory")
    sessions_dir: Path = Field(
        default=Path("./data/sessions"), description="Session storage directory"
    )
    chromadb_dir: Path = Field(
        default=Path("./data/chromadb"), description="ChromaDB storage directory"
    )
    logs_dir: Path = Field(default=Path("./data/logs"), description="Logs directory")
    workspace_dir: Path = Field(
        default=Path("./data/workspace"), description="Workspace directory for skills"
    )

    # Messaging platform tokens
    telegram_bot_token: Optional[str] = Field(default=None, description="Telegram bot token")
    discord_bot_token: Optional[str] = Field(default=None, description="Discord bot token")

    # Access control
    allowed_user_ids: str = Field(
        default="", description="Comma-separated list of allowed user IDs"
    )

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: Literal["json", "console"] = Field(
        default="console", description="Log output format"
    )

    # External API keys (for skills)
    tavily_api_key: Optional[str] = Field(default=None, description="Tavily API key for search")
    serper_api_key: Optional[str] = Field(default=None, description="Serper API key for search")
    brave_search_api_key: Optional[str] = Field(
        default=None, description="Brave Search API key"
    )

    @field_validator("data_dir", "sessions_dir", "chromadb_dir", "logs_dir", "workspace_dir")
    def ensure_path_exists(cls, v: Path) -> Path:
        """Auto-create directories if they don't exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v

    @property
    def allowed_user_ids_list(self) -> list[str]:
        """Parse allowed user IDs as list."""
        return [uid.strip() for uid in self.allowed_user_ids.split(",") if uid.strip()]

    def validate_required_keys(self) -> None:
        """Validate that required API keys are present."""
        errors = []

        if self.llm.default_provider == "openai" and not self.llm.openai_api_key:
            errors.append("OPENAI_API_KEY is required when using OpenAI as default provider")

        if self.llm.default_provider == "anthropic" and not self.llm.anthropic_api_key:
            errors.append(
                "ANTHROPIC_API_KEY is required when using Anthropic as default provider"
            )

        if errors:
            raise ValueError(f"Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors))


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.validate_required_keys()
    return _settings
