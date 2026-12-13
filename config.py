import os
from datetime import timedelta

from dotenv import load_dotenv


load_dotenv()


class Config:
    """Application defaults shared by local, test, and production environments."""

    APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
    SECRET_KEY = os.getenv("SECRET_KEY")

    # SQLite is intentionally the local-development default only. Production
    # validation in create_app rejects SQLite to prevent ephemeral data loss.
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or "sqlite:///finance.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    DEBUG = (
        APP_ENV != "production"
        and os.getenv("FLASK_DEBUG", "false").strip().lower() == "true"
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = (
        APP_ENV == "production"
        or os.getenv("SESSION_COOKIE_SECURE", "false").strip().lower() == "true"
    )
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    SESSION_REFRESH_EACH_REQUEST = True

    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    WTF_CSRF_HEADERS = ["X-CSRFToken", "X-CSRF-Token"]
    WTF_CSRF_SSL_STRICT = APP_ENV == "production"

    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_ENABLED = True
    RATELIMIT_HEADERS_ENABLED = True

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
