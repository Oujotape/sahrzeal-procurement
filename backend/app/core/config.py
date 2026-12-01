"""Configuração da aplicação, lida de variáveis de ambiente (ou do arquivo .env)."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql+psycopg://sahrzeal:sahrzeal@localhost:5432/sahrzeal"

    # Obrigatório: sem valor padrão para nunca subir com um segredo conhecido.
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30

    cors_origins: str = "http://localhost:5173"

    # Etapa 4: "mock" roda sem chave de API; "claude" exige anthropic_api_key.
    llm_provider: str = "mock"
    anthropic_api_key: str | None = None

    @model_validator(mode="after")
    def _validate_secrets(self) -> "Settings":
        if len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET deve ter pelo menos 32 caracteres")
        if self.llm_provider == "claude" and not self.anthropic_api_key:
            raise ValueError("LLM_PROVIDER=claude exige ANTHROPIC_API_KEY")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
