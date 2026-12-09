"""Settings: shob value .env (ba environment variable) theke ashe.
Required field (default nai) na thakle app start-i hobe na."""
from typing import Literal, Optional

from pydantic import Field, field_validator, model_validator
from sqlalchemy.engine import make_url
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Dhaka Flat Advisor API"
    environment: Literal["development", "production"] = "development"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # ---- Required secrets (default nai) ----
    secret_key: str = Field(min_length=32)
    database_url: str

    # ---- Auth ----
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    admin_email: Optional[str] = None      # scripts/seed.py ei admin banay
    admin_password: Optional[str] = None

    # ---- LLM: mock (key lage na) | groq (FREE key) | openai (DeepSeek/OpenAI) | anthropic ----
    llm_provider: Literal["mock", "groq", "anthropic", "openai"] = "mock"
    llm_model: Optional[str] = None           # faka hole provider er default (groq: openai/gpt-oss-120b)
    llm_api_key: Optional[str] = None
    llm_base_url: Optional[str] = None        # groq er jonno lagbe na. DeepSeek: https://api.deepseek.com/v1
    llm_max_output_tokens: int = 800

    # ---- Embeddings / RAG ----
    embedding_provider: Literal["hash", "tei", "openai"] = "hash"
    embedding_tei_url: str = "http://localhost:8080"    # docker-compose e: http://embeddings:80
    embedding_model: str = "text-embedding-3-small"
    embedding_api_key: Optional[str] = None
    embedding_base_url: str = "https://api.openai.com/v1"
    embedding_dim: int = 384
    rag_min_score: float = 0.2     # er niche score hole "kichu pawa jayni" bolbe

    # ---- ML model ----
    model_path: str = "data/models/price_model.joblib"

    @field_validator("database_url")
    @classmethod
    def _async_driver(cls, v: str) -> str:
        # Render/Heroku "postgres://" ba "postgresql://" dey; amader async driver (asyncpg) lage
        if v.startswith("postgres://"):
            v = "postgresql+asyncpg://" + v[len("postgres://"):]
        elif v.startswith("postgresql://"):
            v = "postgresql+asyncpg://" + v[len("postgresql://"):]
        url = make_url(v)
        if url.drivername == "postgresql+asyncpg" and "sslmode" in url.query:   # asyncpg "sslmode" bojhe na
            query = dict(url.query)
            mode = query.pop("sslmode")
            if mode in ("require", "verify-ca", "verify-full"):
                query["ssl"] = "require"
            v = url.set(query=query).render_as_string(hide_password=False)
        return v

    @model_validator(mode="after")
    def _need_keys(self) -> "Settings":
        if self.llm_provider != "mock" and not self.llm_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER is not 'mock' (Groq: https://console.groq.com/keys)")
        if self.llm_provider == "openai" and not self.llm_model:
            raise ValueError("LLM_MODEL is required when LLM_PROVIDER=openai")
        if self.embedding_provider == "openai" and not (self.embedding_api_key or self.llm_api_key):
            raise ValueError("EMBEDDING_API_KEY is required when EMBEDDING_PROVIDER=openai")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
