from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SB_", extra="ignore")

    app_name: str = "SmartBooks API"
    database_url: str = "postgresql+psycopg://smartbooks:smartbooks@localhost:5432/smartbooks"

    # Production'da SB_JWT_SECRET orqali uzun tasodifiy qiymat berilishi shart
    jwt_secret: str = "dev-only-secret-change-me-in-production-0123456789"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    refresh_token_days: int = 30
    bcrypt_rounds: int = 12

    # Kun chegarasi (limitlar uchun) shu vaqt mintaqasida hisoblanadi
    timezone: str = "Asia/Tashkent"

    # "Topa olmadim" tugmasi: o'quvchi kamida 1 marta javob yozgan bo'lishi
    # yoki oxirgi yordamdan beri shuncha soniya o'tgan bo'lishi kerak
    help_min_seconds: int = 30

    # Bepul foydalanuvchi uchun kuniga nechta yangi misol
    free_daily_problems: int = 3

    cors_origins: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
