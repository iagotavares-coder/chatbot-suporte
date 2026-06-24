from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "ChatBot Suporte API"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = (
        "API REST para sistema de Chatbot de Suporte ao Cliente. "
        "Desenvolvido para o Centro Universitário de Brasília (UniCEUB)."
    )
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "postgresql://chatbot_user:chatbot_pass@localhost:5432/chatbot_db"

    SECRET_KEY: str = "supersecretkey-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    MAX_IDENTIFICATION_ATTEMPTS: int = 3
    SESSION_TIMEOUT_MINUTES: int = 5
    HUMAN_SUPPORT_START_HOUR: int = 8
    HUMAN_SUPPORT_END_HOUR: int = 18

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()