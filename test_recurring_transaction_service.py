
import unittest

from datetime import date, timedelta
from decimal import Decimal

from app import create_app
from extensions import db
from models import User, Category, Ledger
from models.enums import EntryType, PaymentMethod
from models.recurring_transaction import RecurringTransaction

from services.recurring_transaction_service import (
    calculate_next_due_date,
    create_recurring_transaction,
    get_user_recurring_transactions,
    get_recurring_transaction,
    update_recurring_transaction,
    toggle_recurring_transaction,
    delete_recurring_transaction,
    process_due_recurring_transactions,
    get_recurring_payment_reminders,
)


class TestRecurringTransactionService(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        })

        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()

        self.user = User(
            full_name="Test User",
            email="recurring-test@example.com",
            password_hash="test-password-hash",
        )

        self.other_user = User(
            full_name="Other User",
            email="recurring-other@example.com",
            password_hash="test-password-hash",
        )

        db.session.add_all([self.user, self.other_user])
        db.session.commit()

        self.category = Category(
            name="Utilities",
            icon="wallet",
            color="#16866A",
            is_default=True,
            user_id=None,
        )

        db.session.add(self.category)
        db.session.commit()

        self.user_id = self.user.id
        self.other_user_id = self.other_user.id
        self.category_id = self.category.id

        self.start_date = date(2026, 1, 1)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # --------------------------------------------------------
    # HELPER
    # --------------------------------------------------------

    def create_schedule(
        self,
        user_id=None,
        start_date=None,
        frequency="monthly",
        end_date=None,
        description="Test recurring expense",
        amount="500.00",
    ):
        return create_recurring_transaction(
            user_id=user_id or self.user_id,
            category_id=self.category_id,
            description=description,
            amount=amount,
            entry_type=EntryType.EXPENSE,
            payment_method=PaymentMethod.UPI,
            frequency=frequency,
            start_date=start_date or self.start_date,
            merchant="Test Merchant",
            end_date=end_date,
        )

    # --------------------------------------------------------
    # DATE CALCULATION
    # --------------------------------------------------------

    def test_daily_frequency(self):
        result = calculate_next_due_date(
            date(2026, 1, 1),
            "daily",
        )

        self.assertEqual(result, date(2026, 1, 2))

    def test_weekly_frequency(self):
        result = calculate_next_due_date(
            date(2026, 1, 1),
            "weekly",
        )

        self.assertEqual(result, date(2026, 1, 8))

    def test_monthly_frequency(self):
        result = calculate_next_due_date(
            date(2026, 1, 15),
            "monthly",
        )

        self.assertEqual(result, date(2026, 2, 15))

    def test_monthly_frequency_handles_month_end(self):
        result = calculate_next_due_date(
            date(2026, 1, 31),
            "monthly",
        )

        self.assertEqual(result, date(2026, 2, 28))

    def test_monthly_frequency_handles_year_transition(self):
        result = calculate_next_due_date(
            date(2026, 12, 15),
            "monthly",
        )

        self.assertEqual(result, date(2027, 1, 15))

    def test_yearly_frequency(self):
        result = calculate_next_due_date(
            date(2026, 5, 10),
            "yearly",
        )

        self.assertEqual(result, date(2027, 5, 10))

    def test_yearly_frequency_handles_leap_day(self):
        result = calculate_next_due_date(
            date(2024, 2, 29),
            "yearly",
        )

        self.assertEqual(result, date(2025, 2, 28))

    def test_unsupported_frequency_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "Unsupported frequency",
        ):
            calculate_next_due_date(
                date(2026, 1, 1),
                "quarterly",
            )

    # --------------------------------------------------------
    # CREATE RECURRING TRANSACTION
    # --------------------------------------------------------

    def test_create_recurring_transaction(self):
        schedule = self.create_schedule()

        self.assertIsNotNone(schedule.id)
        self.assertEqual(schedule.user_id, self.user_id)
        self.assertEqual(schedule.description, "Test recurring expense")
        self.assertEqual(schedule.amount, Decimal("500.00"))
        self.assertEqual(schedule.frequency, "monthly")
        self.assertEqual(schedule.start_date, self.start_date)
        self.assertEqual(schedule.next_due_date, self.start_date)
        self.assertTrue(schedule.is_active)

    def test_create_schedule_with_optional_end_date(self):
        end_date = date(2026, 12, 31)

        schedule = self.create_schedule(
            end_date=end_date,
        )

        self.assertEqual(schedule.end_date, end_date)

    def test_create_schedule_rejects_invalid_frequency(self):
        with self.assertRaisesRegex(
            ValueError,
            "Invalid recurring frequency",
        ):
            self.create_schedule(
                frequency="quarterly",
            )

    def test_create_schedule_rejects_invalid_amount(self):
        with self.assertRaisesRegex(
            ValueError,
            "Invalid amount",
        ):
            self.create_schedule(
                amount="invalid",
            )

    def test_create_schedule_rejects_non_finite_amount(self):
        with self.assertRaisesRegex(
            ValueError,
            "greater than zero",
        ):
            self.create_schedule(
                amount="NaN",
            )

    def test_create_schedule_rejects_zero_amount(self):
        with self.assertRaisesRegex(
            ValueError,
            "greater than zero",
        ):
            self.create_schedule(
                amount="0",
            )

    def test_create_schedule_rejects_negative_amount(self):
        with self.assertRaisesRegex(
            ValueError,
            "greater than zero",
        ):
            self.create_schedule(
                amount="-100",
            )

    def test_create_schedule_rejects_empty_description(self):
        with self.assertRaisesRegex(
            ValueError,
            "Description is required",
        ):
            self.create_schedule(
                description="   ",
            )

    def test_create_schedule_rejects_invalid_start_date(self):
        with self.assertRaisesRegex(
            ValueError,
            "Invalid start date",
        ):
            self.create_schedule(
                start_date="2026-01-01",
            )

    def test_create_schedule_rejects_end_date_before_start_date(self):
        with self.assertRaisesRegex(
            ValueError,
            "End date cannot be before start date",
        ):
            self.create_schedule(
                start_date=date(2026, 5, 1),
                end_date=date(2026, 4, 30),
            )

    # --------------------------------------------------------
    # RETRIEVE RECURRING TRANSACTIONS
    # --------------------------------------------------------

    def test_get_user_recurring_transactions(self):
        first = self.create_schedule(
            description="First schedule",
        )

        second = self.create_schedule(
            description="Second schedule",
            start_date=date(2026, 2, 1),
        )

        schedules = get_user_recurring_transactions(
            self.user_id,
        )

        self.assertEqual(len(schedules), 2)
        self.assertEqual(schedules[0].id, first.id)
        self.assertEqual(schedules[1].id, second.id)

    def test_get_user_recurring_transactions_is_user_scoped(self):
        self.create_schedule()

        self.create_schedule(
            user_id=self.other_user_id,
        )

        schedules = get_user_recurring_transactions(
            self.user_id,
        )

        self.assertEqual(len(schedules), 1)
        self.assertEqual(schedules[0].user_id, self.user_id)

    def test_get_active_schedules_only(self):
        active_schedule = self.create_schedule()

        paused_schedule = self.create_schedule(
            description="Paused schedule",
            start_date=date(2026, 2, 1),
        )

        toggle_recurring_transaction(
            self.user_id,
            paused_schedule.id,
            False,
        )

        schedules = get_user_recurring_transactions(
            self.user_id,
            active_only=True,
        )

        self.assertEqual(len(schedules), 1)
        self.assertEqual(schedules[0].id, active_schedule.id)

    def test_get_single_recurring_transaction(self):
        schedule = self.create_schedule()

        result = get_recurring_transaction(
            self.user_id,
            schedule.id,
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.id, schedule.id)

    def test_user_cannot_retrieve_another_users_schedule(self):
        schedule = self.create_schedule(
            user_id=self.other_user_id,
        )

        result = get_recurring_transaction(
            self.user_id,
            schedule.id,
        )

        self.assertIsNone(result)

    # --------------------------------------------------------
    # UPDATE RECURRING TRANSACTION
    # --------------------------------------------------------

    def test_update_recurring_transaction(self):
        schedule = self.create_schedule()

        updated = update_recurring_transaction(
            self.user_id,
            schedule.id,
            description="Updated Internet Bill",
            amount="750.50",
            frequency="weekly",
            merchant="Updated Merchant",
        )

        self.assertEqual(
            updated.description,
            "Updated Internet Bill",
        )

        self.assertEqual(
            updated.amount,
            Decimal("750.50"),
        )

        self.assertEqual(updated.frequency, "weekly")
        self.assertEqual(updated.merchant, "Updated Merchant")

    def test_update_start_date_resets_next_due_date_before_first_generation(self):
        schedule = self.create_schedule(
            start_date=date(2026, 1, 1),
        )
        new_start_date = date(2026, 2, 15)

        updated = update_recurring_transaction(
            self.user_id,
            schedule.id,
            start_date=new_start_date,
        )

        self.assertEqual(updated.start_date, new_start_date)
        self.assertEqual(updated.next_due_date, new_start_date)

    def test_update_rejects_start_date_after_transaction_generated(self):
        schedule = self.create_schedule()
        schedule.last_generated_date = self.start_date
        db.session.commit()

        with self.assertRaisesRegex(
            ValueError,
            "Start date cannot be changed after a transaction has been generated",
        ):
            update_recurring_transaction(
                self.user_id,
                schedule.id,
                start_date=date(2026, 2, 1),
            )

    def test_unchanged_start_date_does_not_reset_processed_schedule(self):
        schedule = self.create_schedule()
        schedule.last_generated_date = self.start_date
        schedule.next_due_date = date(2026, 2, 1)
        db.session.commit()

        updated = update_recurring_transaction(
            self.user_id,
            schedule.id,
            start_date=self.start_date,
            description="Updated schedule details",
        )

        self.assertEqual(updated.description, "Updated schedule details")
        self.assertEqual(updated.start_date, self.start_date)
        self.assertEqual(updated.next_due_date, date(2026, 2, 1))

    def test_update_rejects_invalid_amount(self):
        schedule = self.create_schedule()

        with self.assertRaisesRegex(ValueError, "Invalid amount"):
            update_recurring_transaction(
                self.user_id,
                schedule.id,
                amount="invalid",
            )

    def test_update_rejects_invalid_frequency(self):
        schedule = self.create_schedule()

        with self.assertRaisesRegex(
            ValueError,
            "Invalid recurring frequency",
        ):
            update_recurring_transaction(
                self.user_id,
                schedule.id,
                frequency="quarterly",
            )

    def test_update_rejects_empty_description(self):
        schedule = self.create_schedule()

        with self.assertRaisesRegex(
            ValueError,
            "Description cannot be empty",
        ):
            update_recurring_transaction(
                self.user_id,
                schedule.id,
                description="   ",
            )

    def test_update_rejects_end_date_before_start_date(self):
        schedule = self.create_schedule(
            start_date=date(2026, 5, 1),
        )

        with self.assertRaisesRegex(
            ValueError,
            "End date cannot be before start date",
        ):
            update_recurring_transaction(
                self.user_id,
                schedule.id,
                end_date=date(2026, 4, 30),
            )

    def test_update_returns_none_for_another_users_schedule(self):
        schedule = self.create_schedule(
            user_id=self.other_user_id,
        )

        result = update_recurring_transaction(
            self.user_id,
            schedule.id,
            description="Unauthorized update",
        )

        self.assertIsNone(result)

    # --------------------------------------------------------
    # PAUSE / RESUME
    # --------------------------------------------------------

    def test_pause_recurring_transaction(self):
        schedule = self.create_schedule()

        updated = toggle_recurring_transaction(
            self.user_id,
            schedule.id,
            False,
        )

        self.assertFalse(updated.is_active)

    def test_resume_recurring_transaction(self):
        schedule = self.create_schedule()

        toggle_recurring_transaction(
            self.user_id,
            schedule.id,
            False,
        )

        updated = toggle_recurring_transaction(
            self.user_id,
            schedule.id,
            True,
        )

        self.assertTrue(updated.is_active)

    def test_toggle_returns_none_for_another_users_schedule(self):
        schedule = self.create_schedule(
            user_id=self.other_user_id,
        )

        result = toggle_recurring_transaction(
            self.user_id,
            schedule.id,
            False,
        )

        self.assertIsNone(result)

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    def test_delete_recurring_transaction(self):
        schedule = self.create_schedule()

        result = delete_recurring_transaction(
            self.user_id,
            schedule.id,
        )

        self.assertTrue(result)

        self.assertIsNone(
            db.session.get(RecurringTransaction, schedule.id)
        )

    def test_delete_returns_false_for_another_users_schedule(self):
        schedule = self.create_schedule(
            user_id=self.other_user_id,
        )

        result = delete_recurring_transaction(
            self.user_id,
            schedule.id,
        )

        self.assertFalse(result)

        self.assertIsNotNone(
            db.session.get(RecurringTransaction, schedule.id)
        )

    # --------------------------------------------------------
    # RECURRING PAYMENT REMINDERS
    # --------------------------------------------------------

    def test_reminders_include_overdue_today_and_next_three_days(self):
        today = date(2026, 12, 13)

        overdue = self.create_schedule(
            start_date=today - timedelta(days=2),
            description="Overdue rent",
        )
        due_today = self.create_schedule(
            start_date=today,
            description="Due today bill",
        )
        upcoming = self.create_schedule(
            start_date=today + timedelta(days=3),
            description="Upcoming internet",
        )
        outside_window = self.create_schedule(
            start_date=today + timedelta(days=4),
            description="Later bill",
        )
        paused = self.create_schedule(
            start_date=today + timedelta(days=1),
            description="Paused bill",
        )
        toggle_recurring_transaction(
            self.user_id,
            paused.id,
            False,
        )

        reminders = get_recurring_payment_reminders(
            self.user_id,
            today=today,
        )

        reminder_by_id = {item["id"]: item for item in reminders}

        self.assertEqual(
            set(reminder_by_id),
            {overdue.id, due_today.id, upcoming.id},
        )
        self.assertEqual(reminder_by_id[overdue.id]["status"], "overdue")
        self.assertEqual(
            reminder_by_id[overdue.id]["timing_label"],
            "Overdue by 2 days",
        )
        self.assertEqual(
            reminder_by_id[due_today.id]["status"],
            "due_today",
        )
        self.assertEqual(
            reminder_by_id[upcoming.id]["status"],
            "upcoming",
        )
        self.assertEqual(
            reminder_by_id[upcoming.id]["timing_label"],
            "Due in 3 days",
        )
        self.assertNotIn(outside_window.id, reminder_by_id)
        self.assertNotIn(paused.id, reminder_by_id)

    def test_reminders_are_scoped_to_the_current_user(self):
        today = date(2026, 12, 13)

        own_schedule = self.create_schedule(
            start_date=today + timedelta(days=1),
            description="My upcoming bill",
        )
        self.create_schedule(
            user_id=self.other_user_id,
            start_date=today + timedelta(days=1),
            description="Other user's upcoming bill",
        )

        reminders = get_recurring_payment_reminders(
            self.user_id,
            today=today,
        )

        self.assertEqual(
            [item["id"] for item in reminders],
            [own_schedule.id],
        )

    # --------------------------------------------------------
    # PROCESS DUE TRANSACTIONS
    # --------------------------------------------------------

    def test_process_due_generates_ledger_entries(self):
        schedule = self.create_schedule(
            start_date=date(2026, 1, 1),
            frequency="daily",
        )

        generated_count = process_due_recurring_transactions(
            user_id=self.user_id,
            today=date(2026, 1, 3),
        )

        self.assertEqual(generated_count, 3)
        self.assertEqual(Ledger.query.count(), 3)

        updated = db.session.get(
            RecurringTransaction,
            schedule.id,
        )

        self.assertEqual(
            updated.next_due_date,
            date(2026, 1, 4),
        )

        self.assertEqual(
            updated.last_generated_date,
            date(2026, 1, 3),
        )

    def test_process_due_does_not_generate_future_schedules(self):
        self.create_schedule(
            start_date=date(2026, 1, 10),
            frequency="daily",
        )

        generated_count = process_due_recurring_transactions(
            user_id=self.user_id,
            today=date(2026, 1, 5),
        )

        self.assertEqual(generated_count, 0)
        self.assertEqual(Ledger.query.count(), 0)

    def test_process_due_is_user_scoped(self):
        self.create_schedule(
            start_date=date(2026, 1, 1),
            frequency="daily",
        )

        other_schedule = self.create_schedule(
            user_id=self.other_user_id,
            start_date=date(2026, 1, 1),
            frequency="daily",
        )

        generated_count = process_due_recurring_transactions(
            user_id=self.user_id,
            today=date(2026, 1, 1),
        )

        self.assertEqual(generated_count, 1)
        self.assertEqual(Ledger.query.count(), 1)

        unchanged_schedule = db.session.get(
            RecurringTransaction,
            other_schedule.id,
        )

        self.assertEqual(
            unchanged_schedule.next_due_date,
            date(2026, 1, 1),
        )

    def test_process_due_deactivates_schedule_after_end_date(self):
        schedule = self.create_schedule(
            start_date=date(2026, 1, 1),
            frequency="daily",
            end_date=date(2026, 1, 2),
        )

        generated_count = process_due_recurring_transactions(
            user_id=self.user_id,
            today=date(2026, 1, 5),
        )

        self.assertEqual(generated_count, 2)
        self.assertEqual(Ledger.query.count(), 2)

        updated = db.session.get(
            RecurringTransaction,
            schedule.id,
        )

        self.assertFalse(updated.is_active)
        self.assertEqual(
            updated.next_due_date,
            date(2026, 1, 3),
        )


if __name__ == "__main__":
    unittest.main()
