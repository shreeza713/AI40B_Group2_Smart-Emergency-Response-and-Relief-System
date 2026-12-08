
"""Authentication controllers (/login, /register and /forgot-password)."""

from flask import flash, redirect, render_template, request, url_for
from flask.views import MethodView


class LoginView(MethodView):
    """Render the login page and handle sign-in attempts."""

    def get(self):
        return render_template("login.html")

    def post(self):
        identity = request.form.get("identity", "").strip()

        if not identity:
            flash("Please enter your email or phone number.", "error")
            return render_template("login.html")

        flash(f"Signed in as {identity}.", "success")
        return redirect(url_for("dashboard.index"))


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
            "info"
        )

        return render_template("forgot_password.html")
