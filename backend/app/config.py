import os

class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///C:/projects/one-question/onequestion.db"
    )
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production-12345")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    CHAT_TTL_HOURS: int = 24
    CHAT_EXTEND_PRICE_RUB: int = 99
    ANSWERS_TO_SEE: int = 20

settings = Settings()