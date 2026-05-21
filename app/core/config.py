from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# Per-provider defaults. base_url is empty for providers whose SDK already
# knows the endpoint (anthropic, openai). groq/gemini are OpenAI-compatible
# and only need a base_url override on the OpenAI client.
PROVIDER_DEFAULTS: dict[str, dict[str, str]] = {
    "anthropic": {"base_url": "", "model": "claude-sonnet-4-6"},
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.0-flash",
    },
    "openai": {"base_url": "", "model": "gpt-4o-mini"},
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite:///./inboxops.db"

    # AI provider selection: anthropic | groq | gemini | openai
    llm_provider: str = "anthropic"
    # Generic LLM key/overrides (preferred). If unset, falls back to provider defaults.
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""

    # Backward-compatible Anthropic-specific settings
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

    @property
    def is_anthropic(self) -> bool:
        return self.llm_provider == "anthropic"

    @property
    def effective_llm_api_key(self) -> str:
        """Resolve the API key: explicit llm_api_key wins, else provider-specific."""
        if self.llm_api_key:
            return self.llm_api_key
        if self.is_anthropic:
            return self.anthropic_api_key
        return ""

    @property
    def effective_llm_base_url(self) -> str:
        if self.llm_base_url:
            return self.llm_base_url
        return PROVIDER_DEFAULTS.get(self.llm_provider, {}).get("base_url", "")

    @property
    def effective_llm_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        default = PROVIDER_DEFAULTS.get(self.llm_provider, {}).get("model", "")
        return default or self.classifier_model


@lru_cache
def get_settings() -> Settings:
    return Settings()
