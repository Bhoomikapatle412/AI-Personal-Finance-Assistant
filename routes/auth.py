import re

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)
from flask_login import login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db, limiter
from models import User


auth_bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _validate_registration_details(full_name, email, password):
    if not full_name or len(full_name) > 100:
        return "Full name is required and must be 100 characters or fewer."

    if len(email) > 120 or not EMAIL_PATTERN.fullmatch(email):
        return "Enter a valid email address (maximum 120 characters)."

    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must contain at least {MIN_PASSWORD_LENGTH} characters."

    if len(password) > MAX_PASSWORD_LENGTH:
        return f"Password must contain no more than {MAX_PASSWORD_LENGTH} characters."

    return None


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        validation_error = _validate_registration_details(
            full_name,
            email,
            password
        )
        if validation_error:
            flash(validation_error, "error")
            return render_template("register.html"), 400

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("An account with this email already exists.", "error")
            return render_template("register.html"), 409

        user = User(
            full_name=full_name,
            email=email,
            password_hash=generate_password_hash(password)
        )

        try:
            db.session.add(user)
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash("Could not create your account. Please try again.", "error")
            return render_template("register.html"), 500

        # Start authentication with a fresh session after registration.
        session.clear()
        login_user(user)
        session.permanent = True

        flash(
            "Account created successfully! Welcome to Money Journal.",
            "success"
        )
        return redirect(url_for("dashboard.dashboard"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if (
            not email
            or len(email) > 120
            or not password
            or len(password) > MAX_PASSWORD_LENGTH
        ):
            flash("Invalid email or password.", "error")
            return render_template("login.html"), 400

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            # Clear pre-authentication session values before login.
            session.clear()
            login_user(user)
            session.permanent = True
            return redirect(url_for("dashboard.dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    session.clear()

    flash("You have been logged out.", "success")
    return redirect(url_for("home.home"))
