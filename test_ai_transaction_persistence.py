from datetime import date
import unittest

from app import create_app
from extensions import db
from models import Category, Ledger, User
from models.enums import EntryType, PaymentMethod


class AITransactionPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "ai-transaction-test-secret-key-32-chars",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False,
            "RATELIMIT_STORAGE_URI": "memory://",
        })
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self.user = User(
            full_name="AI Test User",
            email="ai-test@example.com",
            password_hash="not-used-by-session-test",
        )
        db.session.add(self.user)
        db.session.flush()

        self.category = Category(
            name="Food & Dining",
            icon="utensils",
            color="#16856B",
            is_default=True,
        )
        self.other_users_category = Category(
            name="Private Category",
            icon="tag",
            color="#123456",
            is_default=False,
            user_id=99999,
        )
        db.session.add_all([self.category, self.other_users_category])
        db.session.commit()

        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.user.id)
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_ai_confirmation_persists_transaction_for_logged_in_user(self):
        response = self.client.post(
            "/transactions/ai-confirm",
            data={
                "description": "Dinner",
                "amount": "450.00",
                "category": self.category.name,
                "entry_type": EntryType.EXPENSE.value,
                "payment_method": PaymentMethod.UPI.value,
                "transaction_date": "2026-12-14",
                "merchant": "Restaurant",
                "payment_provider": "Google Pay",
                "notes": "AI preview confirmed",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/transactions", response.headers["Location"])

        saved = Ledger.query.filter_by(user_id=self.user.id).one()
        self.assertEqual(saved.description, "Dinner")
        self.assertEqual(str(saved.amount), "450.00")
        self.assertEqual(saved.category_id, self.category.id)
        self.assertEqual(saved.entry_type, EntryType.EXPENSE)
        self.assertEqual(saved.payment_method, PaymentMethod.UPI)
        self.assertEqual(saved.transaction_date, date(2026, 12, 14))
        self.assertEqual(saved.merchant, "Restaurant")
        self.assertEqual(saved.payment_provider, "Google Pay")
        self.assertEqual(saved.notes, "AI preview confirmed")

    def test_ai_confirmation_rejects_another_users_private_category(self):
        response = self.client.post(
            "/transactions/ai-confirm",
            data={
                "description": "Private category attempt",
                "amount": "100",
                "category": self.other_users_category.name,
                "entry_type": EntryType.EXPENSE.value,
                "payment_method": PaymentMethod.CASH.value,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Ledger.query.filter_by(user_id=self.user.id).count(), 0)


if __name__ == "__main__":
    unittest.main()
