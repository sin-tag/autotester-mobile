from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8026
    DEBUG: bool = False
    CORS_ORIGINS: list[str] = ["http://localhost:3018"]

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27018"
    MONGODB_DB_NAME: str = "autotester_mobile"

    # ADB
    ADB_PATH: str = "adb"

    # LLM defaults
    DEFAULT_TEXT_MODEL: str = "gpt-4o-mini"
    DEFAULT_VISION_MODEL: str = "gpt-4o"

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-random-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # File storage
    APK_STORAGE_DIR: str = "./storage/apks"
    SCREENSHOT_STORAGE_DIR: str = "./storage/screenshots"

    model_config = {"env_prefix": "ATM_", "env_file": ".env"}


settings = Settings()
