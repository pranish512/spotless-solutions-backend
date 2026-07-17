from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=False)


class Config(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    app_name: str = Field(default="Spotless Solutions API", validation_alias="APP_NAME")
    app_env: str = Field(default="development", validation_alias="APP_ENV")

    debug: bool = Field(default=True, validation_alias="DEBUG")
    api_v1_prefix: str = Field(default="/api/v1", validation_alias="API_V1_PREFIX")

    # Bind address for uvicorn. Set to "localhost" in dev, "0.0.0.0" (or the
    # loopback if fronted by nginx) in prod — via .env only. Not used to build
    # public URLs anymore — asset URLs are now returned relative to the API
    # base and resolved against the caller's origin on the frontend.
    app_host: str = Field(default="localhost", validation_alias="APP_HOST")
    app_port: int = Field(default=8000, validation_alias="APP_PORT")

    db_host: str = Field(default="localhost", validation_alias="DB_HOST")
    db_port: int = Field(default=5432, validation_alias="DB_PORT")
    db_name: str = Field(default="spotless_solutions", validation_alias="DB_NAME")
    db_user: str = Field(default="postgres", validation_alias="DB_USER")
    db_password: str = Field(default="postgres", validation_alias="DB_PASSWORD")

    backend_cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        validation_alias="BACKEND_CORS_ORIGINS",
    )

    jwt_secret_key: str = Field(default="change-this-secret-key", validation_alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, validation_alias="REFRESH_TOKEN_EXPIRE_DAYS")

    log_file: Path = Field(default=BASE_DIR / "logs" / "spotless-debug.log", validation_alias="LOG_FILE")
    log_max_bytes: int = Field(default=20 * 1024 * 1024, validation_alias="LOG_MAX_BYTES")
    log_backup_count: int = Field(default=10, validation_alias="LOG_BACKUP_COUNT")

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def database_url(self) -> str:
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password)
        return (
            f"postgresql+asyncpg://{user}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache
def get_config() -> Config:
    """Cache settings so every import uses the same validated config object."""
    return Config()
