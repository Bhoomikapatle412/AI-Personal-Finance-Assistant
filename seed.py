from app import app
from extensions import db
from models import Category

DEFAULT_CATEGORIES = [
    ("Food", "bi-cup-hot", "#FF6B6B"),
    ("Shopping", "bi-bag", "#4ECDC4"),
    ("Travel", "bi-car-front", "#45B7D1"),
    ("Recharge", "bi-phone", "#96CEB4"),
    ("Entertainment", "bi-film", "#F7B267"),
    ("Healthcare", "bi-heart-pulse", "#E63946"),
    ("Education", "bi-book", "#3A86FF"),
    ("Utilities", "bi-lightning", "#6A4C93"),
    ("Income", "bi-cash-stack", "#2ECC71"),
    ("Transfer", "bi-arrow-left-right", "#6C757D"),
    ("Savings", "bi-piggy-bank", "#F4A261"),
    ("Rent & Housing", "bi-house-door", "#6C8EBF"),
    ("Groceries", "bi-basket", "#71A58B"),
    ("Fuel & Transport", "bi-fuel-pump", "#D49A50"),
    ("Internet & Broadband", "bi-wifi", "#6C8EBF"),
    ("Subscriptions", "bi-play-circle", "#9B82C7"),
    ("Insurance", "bi-shield-check", "#5A9A91"),
    ("Loan & EMI", "bi-bank", "#7B8794"),
    ("Personal Care", "bi-person", "#C58A9A"),
    ("Salary", "bi-wallet2", "#2E9D73"),
    ("Freelance Income", "bi-laptop", "#4A90A4"),
    ("Business Income", "bi-briefcase", "#3F8F76"),
    ("Rental Income", "bi-house-check", "#6C8EBF"),
    ("Investment Returns", "bi-graph-up-arrow", "#3E9B84"),
    ("Other Income", "bi-cash-coin", "#2E9D73")
]

with app.app_context():

    for name, icon, color in DEFAULT_CATEGORIES:

        exists = Category.query.filter_by(
            name=name,
            is_default=True,
            user_id=None
        ).first()

        if not exists:

            category = Category(
                name=name,
                icon=icon,
                color=color,
                is_default=True
            )

            db.session.add(category)

    db.session.commit()

    print("✅ Default categories added successfully!")