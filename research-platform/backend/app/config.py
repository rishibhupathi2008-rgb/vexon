from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./research.db"
    cors_origins: list[str] = ["http://localhost:3000"]
    llm_provider_order: list[str] = ["groq", "openai", "anthropic"]
    groq_api_key: SecretStr | None = None
    groq_model: str = ""
    openai_api_key: SecretStr | None = None
    openai_model: str = ""
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = ""

    def available_providers(self) -> list[str]:
        ready = []
        for name in self.llm_provider_order:
            key = getattr(self, f"{name}_api_key", None)
            if key and key.get_secret_value() and getattr(self, f"{name}_model", ""):
                ready.append(name)
        return ready


settings = Settings()
