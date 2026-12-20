from flask import Blueprint, request
from app.controllers.usercontroller import (
    handle_profile_update,
    handle_settings_update,
    login_required,
    render_profile_page,
    render_settings_page,
)

user_bp = Blueprint("user", __name__, url_prefix="/account")


@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        return handle_profile_update(request.form, redirect_endpoint="user.profile")
    return render_profile_page(force_admin_layout=False)


@user_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        return handle_settings_update(request.form, redirect_endpoint="user.settings")
    return render_settings_page(force_admin_layout=False)


