
"""Authentication routes (/login and /register) from Unisha's module."""
"""Route paths for authentication (/login and /register)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.controllers.authcontroller import LoginView, RegisterView
from app.routes.base import RouteGroup

auth_bp = Blueprint("auth", __name__)

class AuthRoutes(RouteGroup):
    name = "auth"
    routes = (
        ("/login", LoginView, "login"),
        ("/register", RegisterView, "register"),
    )

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        if not identity:
            flash("Please enter your email or phone number.", "error")
            return render_template("login.html")
        flash(f"Signed in as {identity}.", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not fullname or password != confirm:
            flash("Please check your name and matching passwords.", "error")
            return render_template("register.html")
        flash("Account created! Please sign in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html")
auth_bp = AuthRoutes(__name__).blueprint