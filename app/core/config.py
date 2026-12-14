"""
Configuration centralisée de l'application.
Analogie : c'est ton fichier .env de Laravel, mais typé et validé
automatiquement par Pydantic (si une variable manque, l'app refuse
de démarrer plutôt que de planter en silence plus tard).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Base de données
    DATABASE_URL: str = "postgresql://postgres:postgres@db:5432/expense_tracker"

    # JWT
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h

    # App
    APP_NAME: str = "Expense Tracker API"
    ENVIRONMENT: str = "development"


settings = Settings()
