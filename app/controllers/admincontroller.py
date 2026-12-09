
"""Admin panel controllers (/admin)."""

from datetime import datetime

from flask import (
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from flask.views import MethodView

from app.models.user import User
from app.utils.safety_data import SafetyData


class AdminLoginView(MethodView):

    def get(self):
        return render_template("admin_login.html")

    def post(self):

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Check empty fields
        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("admin_login.html")

        try:

            # Find admin account
            user = User.find_by_identity(email)

            if not user:
                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            # Only admin accounts can use this login
            if user.get("role") != "admin":
                flash("You are not authorized to access the admin portal.", "error")
                return render_template("admin_login.html")

            # Check account lock
            locked_until = user.get("locked_until")

            if locked_until and locked_until > datetime.now():
                flash(
                    "Your account is temporarily locked. Please try again later.",
                    "error"
                )
                return render_template("admin_login.html")

            # Verify password
            if not User.verify_password(
                password,
                user["password_hash"]
            ):

                User.record_failed_login(user["id"])

                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            # Check account verification
            if not user.get("is_verified"):
                flash("Your admin account is not verified.", "error")
                return render_template("admin_login.html")

            # Reset failed attempts
            User.reset_failed_logins(user["id"])

            # Create admin session
            session.clear()

            session["user_id"] = user["id"]
            session["user_role"] = "admin"
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")

            flash("Admin login successful!", "success")

            return redirect(url_for("admin.index"))

        except Exception as e:

            # Print actual error in VS Code terminal
            print("ADMIN LOGIN ERROR:", repr(e))

            flash(
                "Unable to log in. Please check the server error.",
                "error"
            )

            return render_template("admin_login.html")


class AdminView(MethodView):

    def get(self):

        # Check whether a user is logged in
        user_id = session.get("user_id")

        if not user_id:
            return redirect(url_for("admin.login"))

        try:

            # Get current account from database
            user = User.find_by_id(user_id)

            if not user:
                session.clear()
                flash("Please log in again.", "error")
                return redirect(url_for("admin.login"))

            # Check admin permission
            if user.get("role") != "admin":
                session.clear()
                flash("You are not authorized to access this page.", "error")
                return redirect(url_for("auth.login"))

            # Refresh session information
            session["user_role"] = "admin"
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")

            # Load admin dashboard data
            safety_summary = SafetyData.get_admin_safety_summary()

            return render_template(
                "admin.html",
                active_nav="admin",
                **safety_summary
            )

        except Exception as e:

            print("ADMIN DASHBOARD ERROR:", repr(e))

            flash("Unable to load the admin dashboard.", "error")
            return redirect(url_for("admin.login"))
