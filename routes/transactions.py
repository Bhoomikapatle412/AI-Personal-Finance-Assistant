from datetime import datetime
from decimal import Decimal

from sqlalchemy import func

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from extensions import db
from models import Category, Ledger
from models.enums import EntryType
from services.transaction_service import search_transactions


transactions_bp = Blueprint("transactions", __name__)


@transactions_bp.route("/transactions/categories", methods=["GET"])
@login_required
def get_categories():
    categories = (
        Category.query
        .filter(
            (Category.is_default.is_(True)) |
            (Category.user_id == current_user.id)
        )
        .order_by(Category.name)
        .all()
    )

    return jsonify([{"id": category.id, "name": category.name} for category in categories])


@transactions_bp.route("/transactions")
@login_required
def transactions():
    search = request.args.get("search", "").strip()
    category_id = request.args.get("category_id", "").strip()
    entry_type = request.args.get("entry_type", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    category_filter = None
    if category_id:
        try:
            category_filter = int(category_id)
        except (ValueError, TypeError):
            category_filter = None

    entry_type_filter = None
    if entry_type:
        try:
            entry_type_filter = EntryType(entry_type)
        except (ValueError, TypeError):
            entry_type_filter = None

    parsed_start_date = None
    if start_date:
        try:
            parsed_start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        except ValueError:
            parsed_start_date = None

    parsed_end_date = None
    if end_date:
        try:
            parsed_end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            parsed_end_date = None

    transaction_list = search_transactions(
        user_id=current_user.id,
        search=search or None,
        category_id=category_filter,
        entry_type=entry_type_filter,
        start_date=parsed_start_date,
        end_date=parsed_end_date,
    )

    categories = (
        Category.query
        .filter(
            (Category.is_default.is_(True)) |
            (Category.user_id == current_user.id)
        )
        .order_by(Category.name)
        .all()
    )

    # Summary totals intentionally use the same filtered results as the table.
    income = sum(
        (
            Decimal(str(item.amount))
            for item in transaction_list
            if item.entry_type in (EntryType.INCOME, EntryType.REFUND)
        ),
        Decimal("0"),
    )
    expenses = sum(
        (Decimal(str(item.amount)) for item in transaction_list if item.entry_type == EntryType.EXPENSE),
        Decimal("0"),
    )
    balance_totals = (
        db.session.query(
            Ledger.entry_type,
            func.coalesce(func.sum(Ledger.amount), 0)
        )
        .filter(Ledger.user_id == current_user.id)
        .group_by(Ledger.entry_type)
        .all()
    )
    balance_by_type = {
        entry_type: Decimal(str(total))
        for entry_type, total in balance_totals
    }
    current_balance = (
        balance_by_type.get(EntryType.INCOME, Decimal("0"))
        + balance_by_type.get(EntryType.REFUND, Decimal("0"))
        - balance_by_type.get(EntryType.EXPENSE, Decimal("0"))
    )

    summary = {
        "income": income,
        "expenses": expenses,
        "net": income - expenses,
        "current_balance": current_balance,
        "count": len(transaction_list),
    }

    return render_template(
        "transactions.html",
        transactions=transaction_list,
        categories=categories,
        entry_types=EntryType,
        summary=summary,
        filters={
            "search": search,
            "category_id": category_id,
            "entry_type": entry_type,
            "start_date": start_date,
            "end_date": end_date,
        },
    )
