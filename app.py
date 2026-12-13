import secrets

from flask import Flask, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import Config
from extensions import db, login_manager, migrate, csrf, limiter

from models import (
    User,
    Category,
    Ledger,
    FinancialGoal,
    GoalContribution,
    SubscriptionBill,
    BillPayment,
)

from routes.home import home_bp
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.transaction import transaction_bp
from routes.transactions import transactions_bp
from routes.budget import budget_bp
from routes.recurring import recurring_bp
from routes.financial_goals import financial_goals_bp
from routes.subscription_bills import subscription_bills_bp
from routes.financial_reports import financial_reports_bp
from routes.financial_exports import financial_exports_bp


def normalize_database_uri(database_uri):
    """Use psycopg 3 explicitly for PostgreSQL connection URLs."""
    if not database_uri:
        return database_uri

    if database_uri.startswith("postgres://"):
        return "postgresql+psycopg://" + database_uri[len("postgres://"):]

    if database_uri.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_uri[len("postgresql://"):]

    return database_uri


def validate_and_configure_runtime(app):
    """Fail fast on unsafe production configuration; keep local setup simple."""
    environment = str(app.config.get("APP_ENV", "development")).strip().lower()
    app.config["APP_ENV"] = environment

    if environment == "production":
        secret_key = app.config.get("SECRET_KEY")
        if not secret_key or len(secret_key) < 32:
            raise RuntimeError(
                "Production requires SECRET_KEY to contain at least 32 characters."
            )

        database_uri = normalize_database_uri(
            app.config.get("SQLALCHEMY_DATABASE_URI")
        )
        if not database_uri or not database_uri.startswith("postgresql+psycopg://"):
            raise RuntimeError(
                "Production requires DATABASE_URL to point to PostgreSQL. "
                "SQLite is only supported for local development and tests."
            )

        app.config["SQLALCHEMY_DATABASE_URI"] = database_uri
        app.config["DEBUG"] = False
        app.config["SESSION_COOKIE_SECURE"] = True
        app.config["REMEMBER_COOKIE_SECURE"] = True
        app.config["WTF_CSRF_SSL_STRICT"] = True

        # Render terminates TLS and forwards one trusted proxy hop. Trust only
        # that hop so client IP-based rate limits use the forwarded client IP.
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(
            app.wsgi_app,
            x_for=1,
            x_proto=1,
            x_host=1,
        )
    elif not app.config.get("SECRET_KEY"):
        # Use a non-predictable per-process fallback for local development.
        # Set SECRET_KEY in .env to keep sessions stable across restarts.
        app.config["SECRET_KEY"] = secrets.token_urlsafe(48)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    # Apply overrides before production validation and extension initialization.
    # This also keeps the app factory easy to use with isolated test databases.
    if test_config is not None:
        app.config.update(test_config)

    validate_and_configure_runtime(app)

    if app.testing:
        # The existing functional suite exercises route behavior directly.
        # Security regressions explicitly opt in to CSRF and rate limiting.
        if not test_config or "WTF_CSRF_ENABLED" not in test_config:
            app.config["WTF_CSRF_ENABLED"] = False
        if not test_config or "RATELIMIT_ENABLED" not in test_config:
            app.config["RATELIMIT_ENABLED"] = False

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.session_protection = "basic"
    login_manager.login_message_category = "error"

    @app.get("/healthz")
    def health_check():
        """Render health check: report unhealthy if PostgreSQL is unreachable."""
        try:
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            app.logger.exception("Application health check could not reach the database.")
            return jsonify(status="unhealthy"), 503

        return jsonify(status="ok"), 200

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy",
            "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()"
        )

        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains"
            )

        return response

    app.register_blueprint(home_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transaction_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(recurring_bp)
    app.register_blueprint(financial_goals_bp)
    app.register_blueprint(subscription_bills_bp)
    app.register_blueprint(financial_reports_bp)
    app.register_blueprint(financial_exports_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
