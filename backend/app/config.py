from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EXAMUTOR_", env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://examutor:examutor@localhost:5432/examutor"
    redis_url: str = "redis://localhost:6379/0"


def get_settings() -> Settings:
    return Settings()
