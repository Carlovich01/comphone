"""
Application settings and environment configuration
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables or defaults"""

    # Application
    APP_NAME: str = "Goatphone API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DB_USER: str = "root"
    DB_PASSWORD: str = "1234"
    DB_HOST: str = "localhost"
    DB_PORT: int = 3307
    DB_NAME: str = "comphonedb"

    @property
    def DATABASE_URL(self) -> str:
        """Construct database URL for aiomysql"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # Security
    SECRET_KEY: str = "comphone_secret_key_change_in_production_2025"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "https://1fzb13bl-5173.brs.devtunnels.ms",  # DevTunnel específico
    ]

    # Allow all origins in development (useful for DevTunnels)
    CORS_ALLOW_ALL_ORIGINS: bool = False

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # Matplotlib
    MATPLOTLIB_BACKEND: str = "Agg"  # Non-interactive backend for server-side generation

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow"
    )


# Global settings instance
settings = Settings()
