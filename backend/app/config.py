import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "College Enrollment Automation System"

    database_url: str = f"sqlite:///{BASE_DIR / 'enrollment.db'}"

    secret_key: str = "dev-secret-key-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    upload_dir: Path = BASE_DIR / "uploads"

    # LLM provider selection for the LangGraph agents. If no key is set the
    # agents fall back to a deterministic mock so the whole system still
    # runs end-to-end without any paid API access.
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-5")

    # n8n integration: base URL of the n8n instance's webhook endpoints and
    # a shared secret n8n sends back when polling/calling our webhooks.
    n8n_webhook_url: str | None = os.getenv("N8N_WEBHOOK_URL")
    n8n_shared_secret: str = os.getenv("N8N_SHARED_SECRET", "dev-n8n-secret")

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
