from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from loguru import logger

# Resolve paths
BASE_DIR = Path(__file__).resolve().parent.parent
env_file_path = BASE_DIR / ".env"


class Settings(BaseSettings):
    """Central configuration loaded from environment variables and .env file."""

    # LLM API Keys
    GROQ_API_KEY: str = "YOUR_GROQ_API_KEY_HERE"
    GEMINI_API_KEY: str = "YOUR_GEMINI_API_KEY_HERE"

    # Financial Data API Keys
    NEWSAPI_KEY: str = "YOUR_NEWSAPI_KEY_HERE"
    MASSIVE_KEY: str = "YOUR_MASSIVE_KEY_HERE"

    # Databases & Queues
    DATABASE_URL: str = "postgresql://hivemind_user:hivemind_password@localhost:5432/hivemind_db"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    REDIS_URL: str = "redis://localhost:6379/0"

    # App Settings
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"

    # Tracked tickers (comma-separated in .env, parsed to list)
    TRACKED_TICKERS: str = "NVDA,AAPL,TSLA,MSFT,AMZN"

    model_config = SettingsConfigDict(
        env_file=str(env_file_path) if env_file_path.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def is_placeholder(self, key_name: str) -> bool:
        """Check whether an API key is still set to a placeholder value."""
        value = getattr(self, key_name, "")
        return not value or "YOUR_" in value or "HERE" in value

    @property
    def tracked_tickers_list(self) -> list[str]:
        """Parse the comma-separated tickers string into a list."""
        return [t.strip().upper() for t in self.TRACKED_TICKERS.split(",") if t.strip()]


settings = Settings()


def check_credentials():
    """Log the status of every required API credential on startup."""
    keys = ["GROQ_API_KEY", "GEMINI_API_KEY", "NEWSAPI_KEY", "MASSIVE_KEY"]
    for name in keys:
        if settings.is_placeholder(name):
            logger.warning(
                f"⚠  {name} is not configured — the corresponding agent will run in simulation mode."
            )
        else:
            logger.success(f"✓  {name} loaded successfully.")


check_credentials()
