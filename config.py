"""
Application configuration classes for the Flask backend.
Uses environment-based configuration and fails fast in production
if FLASK_SECRET_KEY is not provided.
"""

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_local_dotenv(env_path: Path | None = None) -> None:
    """Load key=value pairs from project .env without overwriting existing env vars."""
    if os.environ.get("CAREAI_SKIP_DOTENV") == "1":
        return
    target = env_path if env_path is not None else (BASE_DIR / ".env")
    if not target.is_file():
        return
    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        clean_key = key.strip()
        clean_val = value.strip().strip('"').strip("'")
        if clean_key:
            os.environ.setdefault(clean_key, clean_val)


class BaseConfig:
    """Shared base configuration."""

    IS_PRODUCTION = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    CSRF_TOKEN_MAX_AGE = 3600  # 1 hour
    MAX_CONTENT_LENGTH = 16 * 1024  # 16 KB limit for transient JSON payloads
    AUTH_DB_PATH = os.environ.get(
        "AUTH_DB_PATH", str(BASE_DIR / "instance" / "healthbridge_auth.db")
    )
    BRFSS_INFERENCE_URL = os.environ.get(
        "BRFSS_INFERENCE_URL", "http://127.0.0.1:5051/internal/predict"
    )


class DevelopmentConfig(BaseConfig):
    """Local development configuration (ephemeral dev-only secret if unset)."""

    DEBUG = True
    TESTING = False
    SESSION_COOKIE_SECURE = False
    SEND_FILE_MAX_AGE_DEFAULT = 0
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
    BRFSS_INFERENCE_TOKEN = os.environ.get("BRFSS_INFERENCE_TOKEN", "")

    def __init__(self) -> None:
        load_local_dotenv()
        self.GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")


class TestingConfig(BaseConfig):
    """Automated testing configuration."""

    DEBUG = False
    TESTING = True
    SESSION_COOKIE_SECURE = False
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or "testing-ephemeral-secret-key"
    BRFSS_INFERENCE_TOKEN = os.environ.get("BRFSS_INFERENCE_TOKEN", "")


class ProductionConfig(BaseConfig):
    """Production configuration requiring an explicit FLASK_SECRET_KEY."""

    IS_PRODUCTION = True
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True

    def __init__(self):
        secret = os.environ.get("FLASK_SECRET_KEY", "").strip()
        if not secret:
            raise RuntimeError(
                "FLASK_SECRET_KEY environment variable must be set in production."
            )
        inference_token = os.environ.get("BRFSS_INFERENCE_TOKEN", "").strip()
        if not inference_token:
            raise RuntimeError(
                "BRFSS_INFERENCE_TOKEN environment variable must be set in production."
            )
        self.SECRET_KEY = secret
        self.BRFSS_INFERENCE_TOKEN = inference_token


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
