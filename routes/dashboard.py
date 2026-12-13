from datetime import date, timedelta

from flask import Blueprint, render_template
from flask_login import login_required, current_user

from services.transaction_service import (
    get_dashboard_summary,
    get_category_expenses,
    get_monthly_income_expenses,
    get_current_month_metrics,
    get_month_over_month_comparison,
    get_financial_insights
)

from services.anomaly_detection_service import get_user_anomalies
from services.recurring_transaction_service import get_recurring_payment_reminders


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    today = date.today()

    summary = get_dashboard_summary(current_user.id)
    category_expenses = get_category_expenses(current_user.id)
    monthly_data = get_monthly_income_expenses(current_user.id)
    current_month_metrics = get_current_month_metrics(current_user.id)
    month_comparison = get_month_over_month_comparison(current_user.id)
    financial_insights = get_financial_insights(current_user.id)

    spending_anomalies = get_user_anomalies(current_user.id)
    recurring_payment_reminders = get_recurring_payment_reminders(
        current_user.id,
        today=today
    )

    previous_month_date = today.replace(day=1) - timedelta(days=1)
    previous_month_label = previous_month_date.strftime("%b %Y")
    current_month_label = today.strftime("%b %Y")

    return render_template(
        "dashboard.html",
        user=current_user,
        summary=summary,
        category_expenses=category_expenses,
        monthly_data=monthly_data,
        current_month_metrics=current_month_metrics,
        month_comparison=month_comparison,
        financial_insights=financial_insights,
        spending_anomalies=spending_anomalies,
        recurring_payment_reminders=recurring_payment_reminders,
        previous_month_label=previous_month_label,
        current_month_label=current_month_label
    )