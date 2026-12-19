from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import PositiveInt


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    REDIS_HOST: str
    REDIS_PORT: int
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    REFRESH_TOKEN_EXPIRE_DAYS: int
    RESEND_API_KEY: str
    MAX_UPLOAD_FILES: PositiveInt = 5
    MAX_UPLOAD_FILE_BYTES: PositiveInt = 10 * 1024 * 1024
    MAX_REQUEST_BODY_BYTES: PositiveInt = 51 * 1024 * 1024
    PANEL_SECURE_COOKIES: bool = False
    
    model_config = SettingsConfigDict(
        env_file=".env", dotenv_filtering="only_existing"
    )
        
settings = Settings()