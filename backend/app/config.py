from pathlib import Path
from pydantic_settings import BaseSettings

# Look for .env in backend/ first, then fall back to repo root (antbox/)
_ROOT_ENV = Path(__file__).parent.parent.parent / ".env"  # antbox/.env


class Settings(BaseSettings):
    google_api_key: str = ""

    model_config = {
        "env_file": str(_ROOT_ENV),
        "env_file_encoding": "utf-8",
        "extra": "ignore",   # silently ignore VITE_* and other frontend vars
    }


settings = Settings()
