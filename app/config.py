"""Configuration management for RepoPilot."""

from enum import Enum
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class LLMProvider(str, Enum):
    CLAUDE = "claude"
    OPENAI = "openai"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "RepoPilot"
    debug: bool = False
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # GitHub
    github_app_id: Optional[str] = None
    github_private_key_path: Optional[str] = None
    github_webhook_secret: Optional[str] = None

    # GitLab
    gitlab_url: Optional[str] = None
    gitlab_private_token: Optional[str] = None
    gitlab_webhook_secret: Optional[str] = None

    # LLM Configuration
    default_llm_provider: LLMProvider = LLMProvider.CLAUDE
    claude_api_key: Optional[str] = None
    claude_model: str = "claude-3-5-sonnet-20241022"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"

    # RAG Configuration
    embedding_model: str = "all-MiniLM-L6-v2"
    vectorstore_path: str = "./data/chromadb"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    retrieval_top_k: int = 10

    # Review Configuration
    risk_threshold_auto_fix: str = "low"  # Only auto-fix low-risk issues
    require_human_approval_for: list[str] = ["high", "critical"]
    max_diff_lines: int = 5000

    # Sandbox
    sandbox_timeout: int = 300  # seconds
    sandbox_memory_limit: str = "512m"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
