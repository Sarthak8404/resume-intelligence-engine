from pydantic_settings import BaseSettings, SettingsConfigDict
# pydantic_settings - Reads, converts and validates .env values.
class Settings(BaseSettings):
    DATABASE_HOST: str
    DATABASE_PORT: int = 5432
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    DATABASE_NAME: str
    GEMINI_API_KEY: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL: int = 300
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8",extra="ignore")

settings = Settings()

