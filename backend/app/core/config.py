from functools import lru_cache
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from urllib.parse import urlparse

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    app_name: str = "Remo API"
    environment: str = "local"
    debug: bool = False
    api_v1_prefix: str = "/v1"
    secret_key: str = "local-development-only-secret-key-change-before-deploy"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    password_reset_minutes: int = 30
    invitation_hours: int = 72
    database_url: str = "postgresql+asyncpg://remo:remo@localhost:5432/remo"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    mock_mode: bool = True
    allow_public_registration: bool = True
    log_level: str = "INFO"
    rate_limit_per_minute: int = 120

    @field_validator("secret_key")
    @classmethod
    def validate_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("SECRET_KEY must contain at least 32 characters")
        return value

    @field_validator("database_url", mode="before")
    @classmethod
    def convert_database_url(cls, value: str) -> str:
        if not value:
            return value
        parsed = urlparse(value)
        if parsed.scheme in ("postgresql", "postgres") and "+asyncpg" not in value:
            return value.replace("://", "+asyncpg://", 1)
        return value

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.environment.lower() in {"production", "prod"}:
            if self.secret_key == "local-development-only-secret-key-change-before-deploy":
                raise ValueError("SECRET_KEY must be explicitly configured in production")
            if self.mock_mode:
                raise ValueError("MOCK_MODE must be false in production")
            if self.allow_public_registration:
                raise ValueError("ALLOW_PUBLIC_REGISTRATION must be false in production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
