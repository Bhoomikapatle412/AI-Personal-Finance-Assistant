from flask import Flask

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


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    # Apply overrides before initializing extensions so tests can isolate
    # the database and explicitly enable CSRF regression tests when needed.
    if test_config is not None:
        app.config.update(test_config)

    if app.testing:
        # Existing functional tests use the test client for internal API calls.
        # CSRF and rate-limit behavior are covered explicitly in test_security.py.
        # Keep the protections enabled when a test explicitly opts in.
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
