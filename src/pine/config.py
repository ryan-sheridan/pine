"""Application settings, read from the environment (and .env in dev)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://pine:pine@localhost:5432/pine"
    session_cookie: str = "pine_session"
    session_ttl_hours: int = 24 * 7
    secure_cookies: bool = False
    debug: bool = False


settings = Settings()
