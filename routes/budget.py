
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from extensions import db
from models import Category
from models.budget import Budget

from services.transaction_service import (
    create_budget,
    get_user_budgets,
    get_budget_overview
)


budget_bp = Blueprint("budget", __name__, url_prefix="/budgets")


# --------------------------------------------------------
# Budget Management Page
# --------------------------------------------------------
@budget_bp.route("/page")
@login_required
def budget_page():
    from flask import render_template
    return render_template("budgets.html")


# --------------------------------------------------------
# Get Monthly Budgets
# --------------------------------------------------------
@budget_bp.route("/", methods=["GET"])
@login_required
def budgets():
    today = date.today()

    month = request.args.get("month", default=today.month, type=int)
    year = request.args.get("year", default=today.year, type=int)

    if not 1 <= month <= 12:
        return jsonify({"error": "Invalid month"}), 400

    if not 2000 <= year <= 2100:
        return jsonify({"error": "Invalid year"}), 400

    user_budgets = get_user_budgets(current_user.id, month, year)

    return jsonify([
        {
            "id": budget.id,
            "category": budget.category.name,
            "category_id": budget.category_id,
            "amount": float(budget.amount),
            "month": budget.month,
            "year": budget.year
        }
        for budget in user_budgets
    ])


# --------------------------------------------------------
# Get Monthly Budget Overview
# --------------------------------------------------------
@budget_bp.route("/overview", methods=["GET"])
@login_required
def budget_overview():
    today = date.today()

    month = request.args.get("month", default=today.month, type=int)
    year = request.args.get("year", default=today.year, type=int)

    if not 1 <= month <= 12:
        return jsonify({"error": "Invalid month"}), 400

    if not 2000 <= year <= 2100:
        return jsonify({"error": "Invalid year"}), 400

    overview = get_budget_overview(current_user.id, month, year)

    return jsonify([
        {
            "id": item["budget"].id,
            "category": item["budget"].category.name,
            "category_id": item["budget"].category_id,
            "budget": float(item["budget"].amount),
            "spent": float(item["spent"]),
            "remaining": float(item["remaining"]),
            "percentage": item["percentage"],
            "status": item["status"]
        }
        for item in overview
    ])


# --------------------------------------------------------
# Create or Update Budget
# --------------------------------------------------------
@budget_bp.route("/", methods=["POST"])
@login_required
def save_budget():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    try:
        category_id = int(data.get("category_id"))
        amount = Decimal(str(data.get("amount")))
        month = int(data.get("month"))
        year = int(data.get("year"))

    except (TypeError, ValueError, InvalidOperation):
        return jsonify({"error": "Invalid budget data"}), 400

    if not amount.is_finite() or amount <= 0:
        return jsonify({"error": "Budget amount must be greater than zero"}), 400

    if amount > Decimal("99999999.99") or amount.as_tuple().exponent < -2:
        return jsonify({"error": "Invalid budget amount"}), 400

    if not 1 <= month <= 12:
        return jsonify({"error": "Invalid month"}), 400

    if not 2000 <= year <= 2100:
        return jsonify({"error": "Invalid year"}), 400

    category = Category.query.filter(
        Category.id == category_id,
        (
            Category.is_default.is_(True) |
            (Category.user_id == current_user.id)
        )
    ).first()

    if not category:
        return jsonify({"error": "Category not found"}), 404

    try:
        budget = create_budget(
            user_id=current_user.id,
            category_id=category_id,
            amount=amount,
            month=month,
            year=year
        )

        return jsonify({
            "message": "Budget saved successfully",
            "budget_id": budget.id
        }), 201

    except Exception as e:
        db.session.rollback()
        print("Budget save error:", e)
        return jsonify({"error": "Unable to save budget"}), 500


# --------------------------------------------------------
# Delete Budget
# --------------------------------------------------------
@budget_bp.route("/<int:budget_id>", methods=["DELETE"])
@login_required
def delete_budget(budget_id):
    budget = Budget.query.filter_by(
        id=budget_id,
        user_id=current_user.id
    ).first()

    if not budget:
        return jsonify({"error": "Budget not found"}), 404

    try:
        db.session.delete(budget)
        db.session.commit()

        return jsonify({
            "message": "Budget deleted successfully"
        }), 200

    except Exception as e:
        db.session.rollback()
        print("Budget delete error:", e)
        return jsonify({"error": "Unable to delete budget"}), 500
