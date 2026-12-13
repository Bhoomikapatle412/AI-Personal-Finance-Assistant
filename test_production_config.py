import pytest

from app import create_app, normalize_database_uri


def test_render_postgres_url_is_normalized_for_psycopg():
    assert normalize_database_uri(
        "postgres://user:password@host:5432/money_journal"
    ) == "postgresql+psycopg://user:password@host:5432/money_journal"


def test_standard_postgres_url_is_normalized_for_psycopg():
    assert normalize_database_uri(
        "postgresql://user:password@host:5432/money_journal"
    ) == "postgresql+psycopg://user:password@host:5432/money_journal"


def test_production_rejects_missing_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({
            "APP_ENV": "production",
            "SECRET_KEY": "",
            "SQLALCHEMY_DATABASE_URI": (
                "postgresql://user:password@host:5432/money_journal"
            ),
        })


def test_production_rejects_short_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({
            "APP_ENV": "production",
            "SECRET_KEY": "too-short",
            "SQLALCHEMY_DATABASE_URI": (
                "postgresql://user:password@host:5432/money_journal"
            ),
        })


def test_production_rejects_sqlite_database():
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        create_app({
            "APP_ENV": "production",
            "SECRET_KEY": "a" * 48,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///finance.db",
        })


def test_production_accepts_postgres_and_enforces_secure_settings():
    app = create_app({
        "APP_ENV": "production",
        "SECRET_KEY": "a" * 48,
        "SQLALCHEMY_DATABASE_URI": (
            "postgresql://user:password@localhost:5432/money_journal"
        ),
    })

    assert app.config["SQLALCHEMY_DATABASE_URI"].startswith(
        "postgresql+psycopg://"
    )
    assert app.config["DEBUG"] is False
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["REMEMBER_COOKIE_SECURE"] is True
    assert app.config["WTF_CSRF_SSL_STRICT"] is True


def test_health_endpoint_responds_when_database_is_available():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "health-test-secret-key-at-least-32",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
    })

    with app.app_context():
        from extensions import db

        db.create_all()

    response = app.test_client().get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
