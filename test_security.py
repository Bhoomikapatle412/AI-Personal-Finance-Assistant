import re
import unittest

from app import create_app
from extensions import db
from models import User
from services.gemini_service import GeminiService


class SecurityTestCase(unittest.TestCase):
    def create_test_app(self, **overrides):
        config = {
            "TESTING": True,
            "SECRET_KEY": "security-test-secret-key-32-characters-min",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False,
            "RATELIMIT_STORAGE_URI": "memory://",
        }
        config.update(overrides)
        app = create_app(config)
        self.app_context = app.app_context()
        self.app_context.push()
        db.create_all()
        self.addCleanup(self._cleanup_database)
        return app

    def _cleanup_database(self):
        db.session.remove()
        db.drop_all()
        db.session.remove()
        self.app_context.pop()


class CSRFProtectionTests(SecurityTestCase):
    def setUp(self):
        self.app = self.create_test_app(WTF_CSRF_ENABLED=True)
        self.client = self.app.test_client()

    def _csrf_token(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        match = re.search(
            r'<meta name="csrf-token" content="([^"]+)"',
            html
        )
        self.assertIsNotNone(match, "CSRF meta token should be rendered.")
        return match.group(1)

    def test_login_post_without_csrf_token_is_rejected(self):
        response = self.client.post(
            "/login",
            data={"email": "nobody@example.com", "password": "WrongPassword1"}
        )
        self.assertEqual(response.status_code, 400)

    def test_login_post_with_valid_form_token_reaches_login_view(self):
        token = self._csrf_token()
        response = self.client.post(
            "/login",
            data={
                "csrf_token": token,
                "email": "nobody@example.com",
                "password": "WrongPassword1",
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Invalid email or password",
            response.get_data(as_text=True)
        )

    def test_json_mutation_without_csrf_header_is_rejected(self):
        response = self.client.post("/subscription-bills/", json={})
        self.assertEqual(response.status_code, 400)

    def test_json_mutation_with_csrf_header_passes_csrf_check(self):
        token = self._csrf_token()
        response = self.client.post(
            "/subscription-bills/",
            json={},
            headers={"X-CSRFToken": token}
        )
        # The request passes CSRF and is then redirected by login_required.
        self.assertEqual(response.status_code, 302)

    def test_logout_is_not_available_as_a_get_request(self):
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 405)


class AuthenticationValidationTests(SecurityTestCase):
    def setUp(self):
        self.app = self.create_test_app()
        self.client = self.app.test_client()

    def test_registration_rejects_password_shorter_than_eight_characters(self):
        response = self.client.post(
            "/register",
            data={
                "full_name": "Test User",
                "email": "test@example.com",
                "password": "short1",
            }
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 8 characters", response.get_data(as_text=True))

    def test_registration_rejects_password_longer_than_128_characters(self):
        response = self.client.post(
            "/register",
            data={
                "full_name": "Test User",
                "email": "test@example.com",
                "password": "A" * 129,
            }
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("no more than 128 characters", response.get_data(as_text=True))

    def test_registration_rejects_invalid_email(self):
        response = self.client.post(
            "/register",
            data={
                "full_name": "Test User",
                "email": "not-an-email",
                "password": "StrongPass123",
            }
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("valid email address", response.get_data(as_text=True))

    def test_registration_rejects_names_longer_than_model_limit(self):
        response = self.client.post(
            "/register",
            data={
                "full_name": "N" * 101,
                "email": "test@example.com",
                "password": "StrongPass123",
            }
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("100 characters or fewer", response.get_data(as_text=True))


class RateLimitTests(SecurityTestCase):
    def setUp(self):
        self.app = self.create_test_app(RATELIMIT_ENABLED=True)
        self.client = self.app.test_client()

    def test_login_is_rate_limited_after_five_failed_attempts(self):
        for _ in range(5):
            response = self.client.post(
                "/login",
                data={
                    "email": "nobody@example.com",
                    "password": "WrongPassword1",
                }
            )
            self.assertEqual(response.status_code, 200)

        limited = self.client.post(
            "/login",
            data={
                "email": "nobody@example.com",
                "password": "WrongPassword1",
            }
        )
        self.assertEqual(limited.status_code, 429)


class GeminiValidationSecurityTests(unittest.TestCase):
    def setUp(self):
        self.service = GeminiService.__new__(GeminiService)
        self.valid_result = {
            "description": "Lunch",
            "category": "Food",
            "entry_type": "Expense",
        }

    def test_gemini_rejects_nan_amount(self):
        result = {**self.valid_result, "amount": float("nan")}
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.service.validate_transaction_result(result, ["Food"])

    def test_gemini_rejects_infinite_amount(self):
        result = {**self.valid_result, "amount": float("inf")}
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.service.validate_transaction_result(result, ["Food"])


if __name__ == "__main__":
    unittest.main()
