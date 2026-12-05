from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    MONGO_URI: str = ""
    MONGO_DB_NAME: str = "borrowbuddy"

    JWT_SECRET_KEY: str = "change-this-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    OTP_SECRET_KEY: str = ""
    OTP_EXPIRE_MINUTES: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    OTP_MAX_RESENDS_PER_HOUR: int = 5
    OTP_MAX_ATTEMPTS: int = 5

    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    ALLOWED_EMAIL_DOMAINS: str = ""

    FRONTEND_URL: str = ""
    EMAIL_WEBHOOK_URL: str = ""
    EMAIL_WEBHOOK_SECRET: str = ""
    BREVO_API_KEY: str = ""
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_domains_list(self) -> list[str]:
        return [
            domain.strip().lower().lstrip("@")
            for domain in self.ALLOWED_EMAIL_DOMAINS.split(",")
            if domain.strip()
        ]

    @property
    def frontend_base_url(self) -> str:
        if self.FRONTEND_URL.strip():
            return self.FRONTEND_URL.strip().rstrip("/")
        origins = self.cors_origins_list
        for origin in origins:
            if "localhost" not in origin and "127.0.0.1" not in origin:
                return origin
        return origins[0] if origins else "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()
