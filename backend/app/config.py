from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CareBeacon API"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+psycopg2://carebeacon:carebeacon_dev_pw@localhost:5432/carebeacon"

    JWT_SECRET_KEY: str = "carebeacon-dev-secret-key-change-in-production-32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    ENCRYPTION_KEY: str = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    FIREBASE_CREDENTIALS_PATH: str = ""

    GOOGLE_FIT_CLIENT_ID: str = ""
    GOOGLE_FIT_CLIENT_SECRET: str = ""

    # Configurable provisional clinical / risk / alert thresholds
    RISK_BASELINE_MIN_DAYS: int = 7
    RISK_ROLLING_WINDOW_DAYS: int = 30
    RISK_MODERATE_Z_THRESHOLD: float = 1.75
    RISK_HIGH_Z_THRESHOLD: float = 2.75
    RISK_ANOMALY_PERSISTENCE_HOURS: float = 6.0
    RISK_HIGH_DAILY_ALERT_FREQ: int = 3
    ALERT_COOLDOWN_MINUTES: int = 120
    ALERT_REPEATED_IGNORE_THRESHOLD: int = 2
    STALE_DATA_THRESHOLD_HOURS: int = 24

    AUTO_SEED_DEMO: bool = True
    REPORTS_DIR: str = "./reports"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
