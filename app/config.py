"""Application configuration; secrets never belong in source control."""
from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / '.env'), extra='ignore')
    app_name: str = 'SalesGenie AI'
    database_url: str = f'sqlite:///{ROOT / "salesgenie.db"}'
    cors_origins: str = 'http://localhost:8501,http://127.0.0.1:8501'
    llm_provider: str = 'mock'
    llm_api_key: str = ''
    llm_model: str = 'gpt-4o-mini'
    llm_api_url: str = 'https://api.openai.com/v1/chat/completions'
    model_path: str = str(ROOT / 'artifacts' / 'conversion_model.joblib')
    metrics_path: str = str(ROOT / 'artifacts' / 'model_metrics.json')
    max_csv_bytes: int = 5_000_000

    # Milestone 3 / Module 5. Always off by default; do NOT commit real secrets.
    crm_live_sync_enabled: bool = False
    crm_admin_key: str = ''
    salesforce_instance_url: str = ''
    salesforce_access_token: str = ''
    salesforce_api_version: str = 'v60.0'
    hubspot_access_token: str = ''

    # Local authentication rate limiting
    login_account_limit: int = Field(default=5, ge=1)
    login_client_limit: int = Field(default=30, ge=1)
    login_window_seconds: int = Field(default=900, ge=1)

    # Google OAuth authentication
    google_start_limit: int = Field(default=20, ge=1)
    google_callback_limit: int = Field(default=30, ge=1)
    google_exchange_limit: int = Field(default=30, ge=1)
    google_window_seconds: int = Field(default=60, ge=1)

    google_client_id: str = ''
    google_client_secret: str = ''
    google_redirect_uri: str = 'http://localhost:8000/api/auth/google/callback'
    google_frontend_url: str = 'http://localhost:8501'



@lru_cache
def get_settings() -> Settings:
    return Settings()
