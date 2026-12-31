from enum import Enum
from typing import Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class EnvironmentOption(str, Enum):
    LOCAL = "local"
    STAGING = "staging"
    PRODUCTION = "production"

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or a .env file.
    """
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENVIRONMENT: EnvironmentOption = EnvironmentOption.LOCAL
    LOG_LEVEL: str = "INFO"

    APP_NAME: str = "AI CBP MDO Service"
    APP_DESC: str = "API for managing CBP MDO approval requests"
    APP_VERSION: str = "1.0.0"
    APP_ROOT_PATH: str = ""

    REQUIRED_ROLES: list[str] = ["MDO_ADMIN", "MDO_LEADER"]

    KB_BASE_URL: str = "https://portal.dev.karmayogibharat.net"
    KB_AUTH_TOKEN: str = ""
    
    SUNBIRD_SSO_REALM: str = "sunbird"
    SUNBIRD_SSO_URL: str = ""

    DATABASE_URL: str
    
    DEFAULT_RELEVANCY_SCORE: int = 90

    # Version of the marketplace licence acknowledgement wording shown by the
    # frontend. Keep in sync with cbp-ai-service; bump both when the text changes.
    MARKETPLACE_ACK_VERSION: str = "V1"

    NOTIFICATION_BASE_URL: str = ""
    ENABLE_EMAIL_NOTIFICATION: bool = False

    # Learner API cache (per process)
    LEARNER_CACHE_TTL_SECONDS: int = 14400  # 4 hours
    LEARNER_CACHE_MAX_ENTRIES: int = 20000

    # Redis (L2 cache). Leave REDIS_HOST empty to disable the Redis layer.
    REDIS_HOST: str = ""
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_MAX_CONNECTIONS: int = 500
    REDIS_SOCKET_TIMEOUT_SECONDS: float = 0.2
    REDIS_RETRY_AFTER_SECONDS: int = 5
    LEARNER_REDIS_TTL_SECONDS: int = 14400  # 4 hours
    # Key: {prefix}:{state}:{dept or _}:{designation}. Change the version when the stored format changes.
    LEARNER_REDIS_KEY_PREFIX: str = "learner:cbp-plan:v1"

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

# Create a settings instance that can be imported by other modules
settings = Settings()