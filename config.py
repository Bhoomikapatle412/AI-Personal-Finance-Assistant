import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv


load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
_configured_secret = os.getenv("SECRET_KEY")

if APP_ENV == "production" and (
    not _configured_secret or len(_configured_secret) < 32
):
    raise RuntimeError(
        "Production requires a SECRET_KEY with at least 32 characters."
    )

# Random local fallback avoids a predictable development secret. Set SECRET_KEY
# in .env for stable sessions across local restarts.
SECRET_KEY = _configured_secret or secrets.token_urlsafe(48)


class Config:
    SECRET_KEY = SECRET_KEY
    DEBUG = (
        APP_ENV != "production"
        and os.getenv("FLASK_DEBUG", "false").strip().lower() == "true"
    )

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///finance.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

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
