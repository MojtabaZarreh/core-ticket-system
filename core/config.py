from pydantic_settings import BaseSettings, SettingsConfigDict
from urllib.parse import urlparse, urlunparse


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    REDIS_HOST: str
    REDIS_PORT: int
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    REFRESH_TOKEN_EXPIRE_DAYS: int
    RESEND_API_KEY: str
    
    model_config = SettingsConfigDict(
        env_file=".env"
    )
        
settings = Settings()