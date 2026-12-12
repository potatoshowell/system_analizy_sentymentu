from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Jedno źródło konfiguracji systemu. Wartości z pliku .env (lub zmiennych środowiskowych) nadpisują domyślne."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Baza danych
    database_url: str = "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_db"

    # Model ML
    model_path: Path = PROJECT_ROOT / "models" / "herbert-sentiment-v1"
    model_version: str = "herbert-v1.0"

    # API
    api_url: str = "http://127.0.0.1:8000"
    api_timeout_seconds: float = 10

    # Symulator strumienia opinii
    ingestion_interval_seconds: int = 5
    ingestion_batch_size: int = 1
    worker_poll_seconds: float = 1.0

    @field_validator("model_path")
    @classmethod
    def resolve_relative_to_project(cls, path: Path) -> Path:
        # Ścieżka względna liczona od folderu projektu, a nie od miejsca uruchomienia programu.
        return path if path.is_absolute() else PROJECT_ROOT / path


settings = Settings()
