
"""Authentication controllers (/login, /register and /forgot-password)."""

from datetime import datetime

from flask import (
    flash,
    redirect,
    render_template,
    request,
    url_for,
    session,
)
from flask.views import MethodView

from app.models.user import User


class LoginView(MethodView):
    """Render the login page and handle sign-in attempts."""

    def get(self):
        return render_template("login.html")

    def post(self):
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")

        if not identity or not password:
            flash("Please enter your email/phone and password.", "error")
            return render_template("login.html")

        try:
            user = User.find_by_identity(identity)

            if not user:
                flash("Invalid email/phone or password.", "error")
                return render_template("login.html")

            # Check whether the account is temporarily locked.
            locked_until = user.get("locked_until")

            if locked_until and locked_until > datetime.now():
                flash(
                    "Your account is temporarily locked. Please try again later.",
                    "error",
                )
                return render_template("login.html")

            # Verify password.
            if not User.verify_password(password, user["password_hash"]):
                User.record_failed_login(user["id"])
                flash("Incorrect email/phone or password.", "error")
                return render_template("login.html")

            # Only verified accounts can log in.
            if not user.get("is_verified"):
                flash("Please verify your account before logging in.", "error")
                return render_template("login.html")

            # Reset failed login attempts after successful login.
            User.reset_failed_logins(user["id"])

            # Start authenticated session.
            session.clear()
            session["user_id"] = user["id"]
            session["user_role"] = user["role"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")

            flash("Welcome back!", "success")

            # Redirect according to the role stored in the database.
            if user["role"] == "admin":
                return redirect(url_for("admin.index"))

            return redirect(url_for("dashboard.index"))

        except Exception:
            flash("Something went wrong while logging in. Please try again.", "error")
            return render_template("login.html")


class RegisterView(MethodView):
    """Render the register page and handle account creation."""

    def get(self):
        return render_template("register.html")

    def post(self):
        fullname = request.form.get("fullname", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not fullname or password != confirm:
            flash("Please check your name and matching passwords.", "error")
            return render_template("register.html")

        flash("Account created! Please sign in.", "success")
        return redirect(url_for("auth.login"))


class ForgotPasswordView(MethodView):
    """Render the forgot password page."""

    def get(self):
        return render_template("forgot_password.html")

    def post(self):
        identity = request.form.get("identity", "").strip()

        if not identity:
            flash("Please enter your email or phone number.", "error")
            return render_template("forgot_password.html")

        flash(
            "Your recovery request was received. OTP delivery is not connected yet.",
            "info",
        )

        return render_template("forgot_password.html")
