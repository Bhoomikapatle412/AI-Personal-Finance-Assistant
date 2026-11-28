
import unittest

from datetime import date
from decimal import Decimal

from app import create_app
from extensions import db

from models import User, Category, Ledger
from models.enums import EntryType, PaymentMethod

from services.financial_export_service import (
    generate_financial_report_pdf
)


class TestFinancialExportPDF(unittest.TestCase):

    def setUp(self):
        self.app = create_app()

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite://"
        )

        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()

        self.user = User(
            full_name="Test User",
            email="test@example.com",
            password_hash="test-password-hash"
        )

        self.other_user = User(
            full_name="Other User",
            email="other@example.com",
            password_hash="test-password-hash"
        )

        db.session.add_all([
            self.user,
            self.other_user
        ])
        db.session.commit()

        self.user_id = self.user.id

        self.category = Category(
            name="Food",
            icon="utensils",
            color="#22c55e",
            is_default=True,
            user_id=None
        )

        db.session.add(self.category)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def add_transaction(
        self,
        user_id=None,
        entry_type=EntryType.EXPENSE,
        amount=1000,
        transaction_date=date(2026, 1, 10),
        description="Test transaction"
    ):
        transaction = Ledger(
            user_id=user_id or self.user_id,
            category_id=self.category.id,
            entry_type=entry_type,
            amount=Decimal(str(amount)),
            description=description,
            payment_method=PaymentMethod.UPI,
            transaction_date=transaction_date
        )

        db.session.add(transaction)
        db.session.commit()

        return transaction

    # --------------------------------------------------------
    # PDF GENERATION
    # --------------------------------------------------------

    def test_generates_valid_pdf(self):
        self.add_transaction()

        pdf_content = generate_financial_report_pdf(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertIsInstance(pdf_content, bytes)
        self.assertTrue(pdf_content.startswith(b"%PDF-"))
        self.assertTrue(pdf_content.endswith(b"%%EOF\n"))

    def test_pdf_contains_report_metadata(self):
        self.add_transaction()

        pdf_content = generate_financial_report_pdf(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertIn(
            b"Financial Statement",
            pdf_content
        )

        self.assertIn(
            b"AI Personal Finance Assistant",
            pdf_content
        )

    def test_generates_pdf_without_transactions(self):
        pdf_content = generate_financial_report_pdf(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertIsInstance(pdf_content, bytes)
        self.assertTrue(pdf_content.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_content), 500)

    def test_pdf_excludes_other_users_transactions(self):
        self.add_transaction(
            user_id=self.user_id,
            description="My transaction"
        )

        self.add_transaction(
            user_id=self.other_user.id,
            amount=90000,
            description="Other user's transaction"
        )

        pdf_content = generate_financial_report_pdf(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        # ReportLab's default PDF output stores text in
        # content streams, so we verify user isolation through
        # the underlying transaction retrieval service separately.
        from services.financial_export_service import (
            get_export_transactions
        )

        transactions = get_export_transactions(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertEqual(len(transactions), 1)
        self.assertEqual(
            transactions[0].description,
            "My transaction"
        )

        self.assertTrue(pdf_content.startswith(b"%PDF-"))

    def test_invalid_date_range_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_financial_report_pdf(
                self.user_id,
                date(2026, 2, 1),
                date(2026, 1, 1)
            )

    def test_missing_user_id_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_financial_report_pdf(
                None,
                date(2026, 1, 1),
                date(2026, 1, 31)
            )


if __name__ == "__main__":
    unittest.main()
