
import csv
import io
import unittest

from datetime import date
from decimal import Decimal

from app import create_app
from extensions import db
from models import User, Category, Ledger
from models.enums import EntryType, PaymentMethod

from services.financial_export_service import (
    get_export_transactions,
    generate_transactions_csv
)


class TestFinancialExportService(unittest.TestCase):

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

        self.other_category = Category(
            name="Shopping",
            icon="shopping-cart",
            color="#ef4444",
            is_default=True,
            user_id=None
        )

        db.session.add_all([
            self.category,
            self.other_category
        ])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def add_transaction(
        self,
        entry_type=EntryType.EXPENSE,
        amount=1000,
        transaction_date=date(2026, 1, 10),
        category=None,
        payment_method=PaymentMethod.UPI,
        user_id=None,
        description="Test transaction",
        merchant=None,
        payment_provider=None,
        notes=None
    ):
        transaction = Ledger(
            user_id=user_id or self.user_id,
            category_id=(category or self.category).id,
            entry_type=entry_type,
            amount=Decimal(str(amount)),
            description=description,
            merchant=merchant,
            payment_method=payment_method,
            payment_provider=payment_provider,
            transaction_date=transaction_date,
            notes=notes
        )

        db.session.add(transaction)
        db.session.commit()

        return transaction

    # --------------------------------------------------------
    # TRANSACTION RETRIEVAL
    # --------------------------------------------------------

    def test_retrieves_transactions_within_date_range(self):
        self.add_transaction(
            transaction_date=date(2025, 12, 31)
        )

        self.add_transaction(
            transaction_date=date(2026, 1, 10)
        )

        self.add_transaction(
            transaction_date=date(2026, 2, 1)
        )

        transactions = get_export_transactions(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertEqual(len(transactions), 1)
        self.assertEqual(
            transactions[0].transaction_date,
            date(2026, 1, 10)
        )

    def test_retrieves_transactions_for_only_the_requested_user(self):
        self.add_transaction(
            amount=1000,
            user_id=self.user_id
        )

        self.add_transaction(
            amount=90000,
            user_id=self.other_user.id
        )

        transactions = get_export_transactions(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertEqual(len(transactions), 1)
        self.assertEqual(
            transactions[0].user_id,
            self.user_id
        )
        self.assertEqual(
            transactions[0].amount,
            Decimal("1000.00")
        )

    def test_transactions_are_ordered_by_date(self):
        self.add_transaction(
            transaction_date=date(2026, 1, 20),
            description="Later transaction"
        )

        self.add_transaction(
            transaction_date=date(2026, 1, 5),
            description="Earlier transaction"
        )

        transactions = get_export_transactions(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertEqual(
            [transaction.description for transaction in transactions],
            ["Earlier transaction", "Later transaction"]
        )

    def test_empty_date_range_returns_empty_list(self):
        transactions = get_export_transactions(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        self.assertEqual(transactions, [])

    def test_invalid_date_range_is_rejected(self):
        with self.assertRaises(ValueError):
            get_export_transactions(
                self.user_id,
                date(2026, 2, 1),
                date(2026, 1, 1)
            )

    def test_invalid_user_id_is_rejected(self):
        with self.assertRaises(ValueError):
            get_export_transactions(
                None,
                date(2026, 1, 1),
                date(2026, 1, 31)
            )

    # --------------------------------------------------------
    # CSV GENERATION
    # --------------------------------------------------------

    def test_csv_contains_expected_headers(self):
        csv_content = generate_transactions_csv(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        reader = csv.reader(io.StringIO(csv_content))
        headers = next(reader)

        self.assertEqual(
            headers,
            [
                "Transaction ID",
                "Date",
                "Type",
                "Description",
                "Category",
                "Amount",
                "Merchant",
                "Payment Method",
                "Payment Provider",
                "Notes"
            ]
        )

    def test_csv_contains_transaction_details(self):
        self.add_transaction(
            entry_type=EntryType.EXPENSE,
            amount=250.50,
            transaction_date=date(2026, 1, 15),
            description="Lunch",
            merchant="Restaurant",
            payment_method=PaymentMethod.UPI,
            payment_provider="Google Pay",
            notes="Team lunch"
        )

        csv_content = generate_transactions_csv(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        self.assertEqual(len(rows), 1)

        row = rows[0]

        self.assertEqual(row["Date"], "2026-01-15")
        self.assertEqual(row["Type"], "Expense")
        self.assertEqual(row["Description"], "Lunch")
        self.assertEqual(row["Category"], "Food")
        self.assertEqual(row["Amount"], "250.50")
        self.assertEqual(row["Merchant"], "Restaurant")
        self.assertEqual(row["Payment Method"], "UPI")
        self.assertEqual(row["Payment Provider"], "Google Pay")
        self.assertEqual(row["Notes"], "Team lunch")

    def test_csv_does_not_include_other_users_transactions(self):
        self.add_transaction(
            amount=1000,
            description="My transaction",
            user_id=self.user_id
        )

        self.add_transaction(
            amount=90000,
            description="Other user's transaction",
            user_id=self.other_user.id
        )

        csv_content = generate_transactions_csv(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0]["Description"],
            "My transaction"
        )

    def test_csv_with_no_transactions_contains_headers_only(self):
        csv_content = generate_transactions_csv(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        reader = csv.reader(io.StringIO(csv_content))
        rows = list(reader)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "Transaction ID")

    def test_csv_protects_against_formula_injection(self):
        self.add_transaction(
            description="=HYPERLINK('https://example.com')",
            merchant="@SUM(A1:A2)",
            notes="+1+1"
        )

        csv_content = generate_transactions_csv(
            self.user_id,
            date(2026, 1, 1),
            date(2026, 1, 31)
        )

        reader = csv.DictReader(io.StringIO(csv_content))
        row = next(reader)

        self.assertTrue(row["Description"].startswith("'="))
        self.assertTrue(row["Merchant"].startswith("'@"))
        self.assertTrue(row["Notes"].startswith("'+"))


if __name__ == "__main__":
    unittest.main()
