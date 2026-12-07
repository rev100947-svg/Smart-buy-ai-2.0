from functools import lru_cache
import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_db_url() -> str:
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/smartbuy.db"
    return "sqlite:///./smartbuy.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "SmartBuy AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production-32bytes"
    JWT_SECRET: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALLOWED_ORIGINS: str = "*"

    DATABASE_URL: str = _default_db_url()
    REDIS_URL: str = ""
    DATA_MODE: str = "demo"

    AMAZON_PA_ACCESS_KEY: str = ""
    AMAZON_PA_SECRET_KEY: str = ""
    AMAZON_PARTNER_TAG: str = ""
    FLIPKART_AFFILIATE_ID: str = ""
    FLIPKART_AFFILIATE_TOKEN: str = ""
    CROMA_API_KEY: str = ""
    RELIANCE_DIGITAL_API_KEY: str = ""

    LLM_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    VISION_API_KEY: str = ""
    STT_API_KEY: str = ""
    TTS_API_KEY: str = ""
    YOUTUBE_API_KEY: str = ""

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    TELEGRAM_BOT_TOKEN: str = ""
    WHATSAPP_BUSINESS_TOKEN: str = ""

    @property
    def effective_secret_key(self) -> str:
        return self.JWT_SECRET or self.SECRET_KEY

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
