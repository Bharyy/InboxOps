from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite:///./inboxops.db"

    # AI
    anthropic_api_key: str = ""
    classifier_model: str = "claude-sonnet-4-6"

    # Gmail MCP
    gmail_mcp_server_url: str = "http://localhost:3100"
    gmail_user_email: str = ""

    # Notion MCP
    notion_mcp_server_url: str = "http://localhost:3101"
    notion_database_id: str = ""

    # Approval policies
    require_approval_for_replies: bool = True
    require_approval_for_notion: bool = False

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
