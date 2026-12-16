from flask import Blueprint, render_template, request
from app.controllers.usercontroller import (
    get_profile_context,
    get_settings_context,
    login_required,
    perform_logout,
    update_profile,
    update_settings,
)

user_bp = Blueprint("user", __name__, url_prefix="/account")


@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        return update_profile(request.form)
    return render_template("account/profile.html", **get_profile_context())


@user_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        return update_settings(request.form)
    return render_template("account/settings.html", **get_settings_context())


@user_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    return perform_logout(login_endpoint="auth.login")
