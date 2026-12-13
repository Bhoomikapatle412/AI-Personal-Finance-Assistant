
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required, current_user

from extensions import db
from models import Category, Ledger
from models.enums import EntryType, PaymentMethod

from config import Config
from services.transaction_service import create_transaction
from services.gemini_service import GeminiService


transaction_bp = Blueprint("transaction", __name__)


# ============================================================
# HELPERS
# ============================================================

def get_user_categories():
    return (
        Category.query
        .filter(
            (Category.is_default.is_(True)) |
            (Category.user_id == current_user.id)
        )
        .order_by(Category.name)
        .all()
    )


def get_owned_transaction(transaction_id):
    return Ledger.query.filter_by(
        id=transaction_id,
        user_id=current_user.id
    ).first_or_404()


def render_manual_transaction_form(transaction=None):
    return render_template(
        "add_transaction.html",
        categories=get_user_categories(),
        entry_types=EntryType,
        payment_methods=PaymentMethod,
        transaction=transaction
    )


def capitalize_words(value):
    """Capitalize the first letter of each space-separated word."""
    text = (value or "").strip()
    text = re.sub(
        r"(^|[\s])([a-z])",
        lambda match: match.group(1) + match.group(2).upper(),
        text
    )

    # Preserve common finance abbreviations.
    for acronym in ("upi", "atm", "neft", "imps", "rtgs", "emi", "pos", "sbi", "hdfc", "icici"):
        text = re.sub(
            rf"(?i)(?<![a-z]){acronym}(?![a-z])",
            acronym.upper(),
            text
        )

    return text


def parse_amount(value):
    try:
        amount = Decimal(value)

        if not amount.is_finite() or amount <= 0:
            raise ValueError

        if amount.as_tuple().exponent < -2:
            raise ValueError

        if amount > Decimal("99999999.99"):
            raise ValueError

        return amount

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Please enter a valid amount.")


def parse_transaction_date(value):
    if not value:
        return datetime.today().date()

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Please enter a valid date.")


def get_valid_category(category_id):
    try:
        category_id = int(category_id)
    except (ValueError, TypeError):
        return None

    return Category.query.filter(
        Category.id == category_id,
        (
            Category.is_default.is_(True) |
            (Category.user_id == current_user.id)
        )
    ).first()


def get_form_enum(enum_class, value):
    try:
        return enum_class(value)
    except (ValueError, TypeError):
        return None


# ============================================================
# ADD TRANSACTION
# ============================================================

@transaction_bp.route(
    "/transactions/add",
    methods=["GET", "POST"]
)
@login_required
def add_transaction():

    if request.method == "GET":
        return render_manual_transaction_form()

    description = capitalize_words(request.form.get("description", ""))
    amount_value = request.form.get("amount", "").strip()
    category_id = request.form.get("category_id", "").strip()
    entry_type_value = request.form.get("entry_type", "").strip()
    payment_method_value = request.form.get("payment_method", "").strip()

    merchant = request.form.get("merchant", "").strip()
    payment_provider = request.form.get("payment_provider", "").strip()
    transaction_date_value = request.form.get("transaction_date", "").strip()
    notes = request.form.get("notes", "").strip()

    if not description:
        flash("Description is required.", "error")
        return render_manual_transaction_form()

    try:
        amount = parse_amount(amount_value)
        parsed_date = parse_transaction_date(transaction_date_value)
    except ValueError as exc:
        flash(str(exc), "error")
        return render_manual_transaction_form()

    category = get_valid_category(category_id)
    entry_type = get_form_enum(EntryType, entry_type_value)
    payment_method = get_form_enum(PaymentMethod, payment_method_value)

    if not category:
        flash("Please select a valid category.", "error")
        return render_manual_transaction_form()

    if not entry_type:
        flash("Please select a valid transaction type.", "error")
        return render_manual_transaction_form()

    if not payment_method:
        flash("Please select a valid payment method.", "error")
        return render_manual_transaction_form()

    try:
        create_transaction(
            user_id=current_user.id,
            category_id=category.id,
            entry_type=entry_type,
            amount=amount,
            description=description,
            payment_method=payment_method,
            merchant=merchant or None,
            payment_provider=payment_provider or None,
            transaction_date=parsed_date,
            notes=notes or None
        )
    except Exception:
        db.session.rollback()
        flash("Could not save the transaction.", "error")
        return render_manual_transaction_form()

    flash("Transaction added successfully!", "success")
    return redirect(url_for("transactions.transactions"))


# ============================================================
# EDIT TRANSACTION
# ============================================================

@transaction_bp.route(
    "/transactions/<int:transaction_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_transaction(transaction_id):

    transaction = get_owned_transaction(transaction_id)

    if request.method == "GET":
        return render_manual_transaction_form(transaction)

    description = capitalize_words(request.form.get("description", ""))
    amount_value = request.form.get("amount", "").strip()
    category_id = request.form.get("category_id", "").strip()
    entry_type_value = request.form.get("entry_type", "").strip()
    payment_method_value = request.form.get("payment_method", "").strip()

    merchant = request.form.get("merchant", "").strip()
    payment_provider = request.form.get("payment_provider", "").strip()
    transaction_date_value = request.form.get("transaction_date", "").strip()
    notes = request.form.get("notes", "").strip()

    if not description:
        flash("Description is required.", "error")
        return render_manual_transaction_form(transaction)

    try:
        amount = parse_amount(amount_value)
        parsed_date = parse_transaction_date(transaction_date_value)
    except ValueError as exc:
        flash(str(exc), "error")
        return render_manual_transaction_form(transaction)

    category = get_valid_category(category_id)
    entry_type = get_form_enum(EntryType, entry_type_value)
    payment_method = get_form_enum(PaymentMethod, payment_method_value)

    if not category or not entry_type or not payment_method:
        flash("Please check the selected category, type and payment method.", "error")
        return render_manual_transaction_form(transaction)

    try:
        transaction.description = description
        transaction.amount = amount
        transaction.category_id = category.id
        transaction.entry_type = entry_type
        transaction.payment_method = payment_method
        transaction.merchant = merchant or None
        transaction.payment_provider = payment_provider or None
        transaction.transaction_date = parsed_date
        transaction.notes = notes or None

        db.session.commit()

    except Exception:
        db.session.rollback()
        flash("Could not update the transaction.", "error")
        return render_manual_transaction_form(transaction)

    flash("Transaction updated successfully!", "success")
    return redirect(url_for("transactions.transactions"))


# ============================================================
# DELETE TRANSACTION
# ============================================================

@transaction_bp.route(
    "/transactions/<int:transaction_id>/delete",
    methods=["POST"]
)
@login_required
def delete_transaction(transaction_id):

    transaction = get_owned_transaction(transaction_id)

    try:
        db.session.delete(transaction)
        db.session.commit()

    except Exception:
        db.session.rollback()
        flash("Could not delete the transaction.", "error")
        return redirect(url_for("transactions.transactions"))

    flash("Transaction deleted successfully!", "success")
    return redirect(url_for("transactions.transactions"))


# ============================================================
# AI ADD TRANSACTION
# ============================================================

@transaction_bp.route(
    "/transactions/ai-add",
    methods=["GET", "POST"]
)
@login_required
def ai_add_transaction():

    if request.method == "GET":
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    user_input = capitalize_words(request.form.get("transaction_text", ""))
    payment_method_value = request.form.get("payment_method", "").strip()
    transaction_date_value = request.form.get("transaction_date", "").strip()

    if not user_input:
        flash("Please describe your transaction.", "error")
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    if not payment_method_value:
        payment_method_value = PaymentMethod.OTHER.value

    payment_method = get_form_enum(PaymentMethod, payment_method_value)

    if not payment_method:
        flash("Please select a valid payment method.", "error")
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    try:
        parsed_date = (
            parse_transaction_date(transaction_date_value)
            if transaction_date_value else None
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    if not Config.GEMINI_API_KEY:
        flash(
            "AI Entry is not configured yet. Add GEMINI_API_KEY in the "
            "hosting service's Variables to enable AI transaction understanding.",
            "error"
        )
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    categories = get_user_categories()
    category_names = [category.name for category in categories]

    if not category_names:
        flash("No transaction categories are available.", "error")
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    try:
        gemini = GeminiService()

        result = gemini.classify_transaction(
            user_input=user_input,
            categories=category_names
        )

        result = gemini.validate_transaction_result(
            result=result,
            categories=category_names
        )

        result["description"] = capitalize_words(result["description"])

    except Exception:
        flash(
            "AI could not process the transaction. Please try again.",
            "error"
        )
        return render_template(
            "ai_transaction.html",
            payment_methods=PaymentMethod
        )

    return render_template(
        "ai_transaction_preview.html",
        result=result,
        payment_method=payment_method.value,
        transaction_date=(
            parsed_date.strftime("%Y-%m-%d")
            if parsed_date else ""
        )
    )


# ============================================================
# AI CONFIRM TRANSACTION
# ============================================================

@transaction_bp.route(
    "/transactions/ai-confirm",
    methods=["POST"]
)
@login_required
def ai_confirm_transaction():

    description = capitalize_words(request.form.get("description", ""))
    amount_value = request.form.get("amount", "").strip()
    category_name = request.form.get("category", "").strip()
    entry_type_value = request.form.get("entry_type", "").strip()

    payment_method_value = request.form.get(
        "payment_method",
        PaymentMethod.OTHER.value
    ).strip()

    transaction_date_value = request.form.get("transaction_date", "").strip()

    merchant = request.form.get("merchant", "").strip()
    payment_provider = request.form.get("payment_provider", "").strip()
    notes = request.form.get("notes", "").strip()

    if not description or not amount_value or not category_name:
        flash("Transaction information is incomplete.", "error")
        return redirect(url_for("transaction.ai_add_transaction"))

    try:
        amount = parse_amount(amount_value)
        parsed_date = (
            parse_transaction_date(transaction_date_value)
            if transaction_date_value else None
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("transaction.ai_add_transaction"))

    category = Category.query.filter(
        Category.name.ilike(category_name),
        (
            Category.is_default.is_(True) |
            (Category.user_id == current_user.id)
        )
    ).order_by(Category.is_default.desc()).first()

    if not category:
        flash("The selected category was not found.", "error")
        return redirect(url_for("transaction.ai_add_transaction"))

    entry_type = get_form_enum(EntryType, entry_type_value)
    payment_method = get_form_enum(PaymentMethod, payment_method_value)

    if not entry_type or not payment_method:
        flash("Invalid transaction type or payment method.", "error")
        return redirect(url_for("transaction.ai_add_transaction"))

    try:
        create_transaction(
            user_id=current_user.id,
            category_id=category.id,
            entry_type=entry_type,
            amount=amount,
            description=description,
            payment_method=payment_method,
            merchant=merchant or None,
            payment_provider=payment_provider or None,
            transaction_date=parsed_date,
            notes=notes or None
        )

    except Exception:
        db.session.rollback()
        flash("Could not save the transaction.", "error")
        return redirect(url_for("transaction.ai_add_transaction"))

    flash("AI transaction added successfully!", "success")
    return redirect(url_for("transactions.transactions"))
