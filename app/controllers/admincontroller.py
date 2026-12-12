"""Admin panel controllers (/admin/login, /admin/dashboard, /admin/logout)."""

from datetime import datetime

from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.views import MethodView

from app.models.user import User
from app.utils.auth_guards import admin_required
from app.utils.safety_data import SafetyData


class AdminLoginView(MethodView):
    """Render the separate Admin Login page and authenticate the administrator."""

    def get(self):
        if (
            session.get("user_id")
            and session.get("user_role") == "admin"
            and session.get("auth_portal") == "admin"
        ):
            return redirect(url_for("admin.dashboard"))
        return render_template("admin_login.html")

    def post(self):
        email = User.normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("admin_login.html")

        try:
            admin_email = (current_app.config.get("ADMIN_EMAIL") or "").strip().lower()

            if email != admin_email:
                user_check = User.find_by_email(email)
                if user_check and user_check.get("role") != "admin":
                    flash(
                        "You are not authorized to access the admin portal.",
                        "error",
                    )
                else:
                    flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            user = User.find_by_email(admin_email)
            if not user:
                user = User.ensure_admin_account(
                    email=admin_email,
                    password=current_app.config.get("ADMIN_PASSWORD", ""),
                    password_hash=current_app.config.get("ADMIN_PASSWORD_HASH", ""),
                )

            if not user:
                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            if user.get("role") != "admin":
                flash(
                    "You are not authorized to access the admin portal.",
                    "error",
                )
                return render_template("admin_login.html")

            locked_until = user.get("locked_until")
            if locked_until and locked_until > datetime.now():
                flash(
                    "Your account is temporarily locked. Please try again later.",
                    "error",
                )
                return render_template("admin_login.html")

            if not User.verify_password(password, user.get("password_hash")):
                User.record_failed_login(user["id"])
                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            if not user.get("is_verified"):
                flash("Your admin account is not verified or active.", "error")
                return render_template("admin_login.html")

            User.reset_failed_logins(user["id"])

            session.clear()
            session["user_id"] = user["id"]
            session["user_role"] = "admin"
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")
            session["auth_portal"] = "admin"

            flash("Admin login successful!", "success")
            return redirect(url_for("admin.dashboard"))

        except Exception:
            current_app.logger.exception("Admin login failed")
            flash(
                "Unable to log in. Please check the server error.",
                "error",
            )
            return render_template("admin_login.html")


class AdminView(MethodView):
    """Render the protected Admin Dashboard."""

    decorators = [admin_required]

    def get(self):
        safety_summary = SafetyData.get_admin_safety_summary()
        return render_template(
            "admin.html",
            active_nav="admin",
            **safety_summary,
        )


class AdminLogoutView(MethodView):
    """Log out the current administrator session."""

    def get(self):
        session.clear()
        flash("You have been logged out of the admin portal.", "success")
        return redirect(url_for("admin.login"))

    def post(self):
        session.clear()
        flash("You have been logged out of the admin portal.", "success")
        return redirect(url_for("admin.login"))
